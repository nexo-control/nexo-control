"""Servidor de Nexo: sirve la pantalla (web/) y un WebSocket con datos, conversación y estado."""
import asyncio
import json
import logging
from datetime import datetime
import time
from pathlib import Path

from aiohttp import WSMsgType, web

from . import agenda, analisis, config, limpieza, rapidas, sistema, tiempo, voz, vscode
from .cerebro import FRASES

from . import frases  # noqa: E402  textos en el idioma del cliente
MAX_HISTORIAL = 50


HOSTS_LOCALES = ("127.0.0.1", "localhost")
# El móvil cuenta como abierto hasta VENTANA_MOVIL segundos después de su último aviso. Con esa MISMA cuenta se marca
# cada respuesta de VS Code («movil») y se escribe la marca que respeta el Lector del PC: así nunca hablan los dos.
VENTANA_MOVIL = 12


def marcar_respuestas(eventos: list, movil: bool, ahora: float) -> list:
    """Los mensajes de Claude nuevos, con quién los lee: el móvil (movil=True) o el ordenador (movil=False)."""
    return [{"momento": ahora, "texto": e["texto"], "movil": movil} for e in eventos if e["tipo"] == "claude"]


def es_local(request: web.Request) -> bool:
    """La petición viene de la propia pantalla de Nexo: Host local y Origin igual a ese Host."""
    host = request.host or ""
    if host.rsplit(":", 1)[0] not in HOSTS_LOCALES:
        return False
    return request.headers.get("Origin") == f"http://{host}"


@web.middleware
async def solo_nombres_locales(request: web.Request, handler):
    """DNS rebinding: una web de fuera puede apuntar su nombre a 127.0.0.1 y leer lo que devuelva cualquier ruta
    (configuración, correos, ciudad…). Solo se contesta cuando el nombre pedido es 127.0.0.1 o localhost."""
    if (request.host or "").rsplit(":", 1)[0] not in HOSTS_LOCALES:
        raise web.HTTPForbidden(text="Solo desde este ordenador.")
    return await handler(request)



def crear_app(cfg: dict, cerebro, oido=None, decir=voz.decir, carpeta_web: Path | None = None,
              segundos_datos: float = 2, segundos_analisis: float = 60,
              enlace_movil: str | None = None, vinculacion=None, puente=None,
              segundos_vscode: float = 1, segundos_uso: float = 60, notificar=None,
              correos_sin_leer=None, segundos_presencia: float = 4, ruta_config: Path | None = None,
              buscar_ciudad=None) -> web.Application:
    carpeta_web = Path(carpeta_web or config.CARPETA / "web")
    app = web.Application(middlewares=[solo_nombres_locales])
    app["pc"] = {}  # «entrada»: dirección para abrir la app en modo PC (la pone __main__)
    app["cerebro"] = cerebro
    estado = {"clientes": set(), "historial": [], "estado": "reposo", "datos": None, "avisos": None,
              "microfono": bool(oido), "escucha": bool(oido and oido.escucha),
              "tiempo": None, "sonados": [], "vista": "nexo", "trabajando": False,
              "cuenta": None, "uso": None, "vscode_respuestas": [], "orden_movil": False}
    MAX_SONADOS = 20

    def la_agenda() -> agenda.Agenda:
        config.DATOS.mkdir(parents=True, exist_ok=True)
        return agenda.Agenda(config.DATOS / "agenda.json")

    async def enviar(msg: dict) -> None:
        for ws in list(estado["clientes"]):
            try:
                await ws.send_json(msg)
            except (ConnectionError, RuntimeError):
                estado["clientes"].discard(ws)

    async def poner_estado(valor: str) -> None:
        estado["estado"] = valor
        if oido and hasattr(oido, "callar"):
            oido.callar(valor == "hablando")
        await enviar({"tipo": "estado", "valor": valor})

    async def mensaje(quien: str, texto: str, origen: str = "pc") -> None:
        m = {"tipo": "mensaje", "quien": quien, "texto": texto, "hora": time.strftime("%H:%M"), "origen": origen}
        estado["historial"] = (estado["historial"] + [m])[-MAX_HISTORIAL:]
        await enviar(m)

    async def responder(texto: str, origen: str = "pc") -> None:
        """Nexo escribe y habla. El estado «hablando» dura lo que tarda en decirse (aprox. 14 letras/s).
        Lo que viene del móvil no suena en el PC: lo dice el propio móvil."""
        await mensaje("nexo", texto, origen)
        if origen != "pc":
            await poner_estado("reposo")
            return
        await poner_estado("hablando")
        await decir(texto, cfg)
        if cfg.get("lector_url"):  # con un lector externo no se sabe cuándo acaba: se calcula (~14 letras/s)
            await asyncio.sleep(min(len(voz.limpiar_para_voz(texto)) / 14, 20))
        if estado["estado"] == "hablando":
            await poner_estado("reposo")

    async def a_vscode(texto: str, origen: str = "pc") -> str:
        """Escribe en el chat de Claude de VS Code. Devuelve lo que se le dice a la persona."""
        if not puente:
            return frases.f(cfg, "vscode_no")
        bucle = asyncio.get_running_loop()
        if origen == "movil" and hasattr(puente, "callar_lector"):  # la respuesta la lee el móvil, no el PC
            await bucle.run_in_executor(None, puente.callar_lector, texto)
        error = await bucle.run_in_executor(None, puente.enviar, texto)
        if error:
            await mensaje("nexo", error, origen)
            if origen == "pc":
                await decir(error, cfg)
            return error
        return frases.f(cfg, "vscode_hecho")

    async def entrada(texto: str, origen: str = "pc") -> None:
        """Lo que se escribe o se dice: a VS Code si está abierta su pestaña, si no a Nexo."""
        if estado["vista"] == "vscode":
            estado["orden_movil"] = False
            await a_vscode(texto, origen)
        else:
            await preguntar(texto, origen)

    async def preguntar(texto: str, origen: str = "pc") -> str:
        await mensaje("tu", texto, origen)
        ahora = datetime.now()
        extra = {"ahora": ahora, "tiempo": estado["tiempo"], "hoy": la_agenda().de_hoy(ahora)}
        if correos_sin_leer and rapidas.es_correos_nuevos(texto, cfg.get("idioma", "en")):  # mira Gmail directamente: 2-3 s en vez de 20
            try:
                frase = await asyncio.get_running_loop().run_in_executor(None, correos_sin_leer)
            except Exception:  # noqa: BLE001 - si Gmail falla, lo intenta el cerebro
                logging.exception("Correo: no se pudo mirar")
                frase = None
            if frase:
                tarea(responder(frase, origen))
                return frase
        rapida = rapidas.responder(texto, estado["datos"], estado["avisos"], extra, idioma=cfg.get("idioma", "en"))
        if rapida:
            tarea(responder(rapida, origen))
            return rapida
        await poner_estado("pensando")
        try:
            respuesta = await cerebro.preguntar(texto)
        except Exception:  # noqa: BLE001 - que Nexo nunca se quede colgado en «Pensando»
            logging.exception("Fallo del cerebro")
            respuesta = FRASES["otro"]
        tarea(responder(respuesta, origen))
        return respuesta

    async def preguntar_externo(texto: str) -> str:
        """Para el móvil: devuelve la respuesta (la dice el móvil) y la conversación se ve también en el PC."""
        return await preguntar(texto, origen="movil")

    async def arreglar(arreglo: str, confirmado: bool) -> None:
        if arreglo not in limpieza.TIPOS:
            await responder(frases.f(cfg, "arreglo_no"))
            return
        bucle = asyncio.get_running_loop()
        ofrecido = estado.setdefault("ofrecido", {})
        if confirmado and time.time() - ofrecido.pop(arreglo, 0) > 600:
            confirmado = False  # solo se borra lo que Nexo acaba de ofrecer (hace menos de 10 min)
        if not confirmado:
            s = await bucle.run_in_executor(None, limpieza.simular, arreglo, cfg)
            if not s["ficheros"]:
                await responder(frases.f(cfg, "limpiar_nada", que=frases.f(cfg, f"que_{arreglo}")))
                return
            texto = frases.f(cfg, "limpiar_ofrecer", tam=frases.mb(s["bytes"], cfg), que=frases.f(cfg, f"que_{arreglo}"),
                             n=s["ficheros"])
            await mensaje("nexo", texto)
            ofrecido[arreglo] = time.time()
            await enviar({"tipo": "confirmar", "arreglo": arreglo, "texto": texto})
            await decir(texto, cfg)
            return
        r = await bucle.run_in_executor(None, limpieza.ejecutar, arreglo, cfg)
        extra = frases.f(cfg, "limpiar_en_uso", n=r["errores"]) if r["errores"] else ""
        await responder(frases.f(cfg, "limpiar_hecho", tam=frases.mb(r["bytes_liberados"], cfg),
                                 que=frases.f(cfg, f"que_{arreglo}"), extra=extra))
        await refrescar_analisis()

    async def refrescar_analisis() -> None:
        bucle = asyncio.get_running_loop()

        def calcular():
            datos = sistema.tomar_datos(cfg)
            extra = {"temporales_gb": limpieza.simular("temporales", cfg)["bytes"] / 1e9,
                     "papelera_gb": limpieza.simular("papelera", cfg)["bytes"] / 1e9}
            return analisis.analizar(datos, extra, cfg["umbrales"], cfg.get("idioma", "en"))

        estado["avisos"] = await bucle.run_in_executor(None, calcular)
        await enviar({"tipo": "analisis", "avisos": estado["avisos"]})

    async def bucle_datos() -> None:
        bucle = asyncio.get_running_loop()
        while True:
            try:
                estado["datos"] = await bucle.run_in_executor(None, sistema.tomar_datos, cfg)
                await enviar({"tipo": "datos", "datos": estado["datos"]})
            except Exception:  # noqa: BLE001 - un fallo leyendo datos no debe parar el bucle
                pass
            await asyncio.sleep(segundos_datos)

    async def bucle_agenda() -> None:
        """Cada segundo: lo que toca sonar suena en la tele, se ve en la pantalla y lo recoge el móvil."""
        while True:
            try:
                for v in la_agenda().vencidos(datetime.now()):
                    frase = agenda.frase(v, cfg.get("idioma", "en"))
                    estado["sonados"] = (estado["sonados"] + [{"momento": time.time(), "texto": frase}])[-MAX_SONADOS:]
                    tarea(responder(frase))
            except Exception:  # noqa: BLE001
                logging.exception("Fallo en la agenda")
            await asyncio.sleep(1)

    async def bucle_tiempo() -> None:
        c = cfg.get("ciudad") or {}
        if c.get("lat") is None:
            return
        bucle = asyncio.get_running_loop()
        while True:
            d = await bucle.run_in_executor(None, tiempo.consultar, c["lat"], c["lon"])
            if d:
                estado["tiempo"] = tiempo.frase(d, c["nombre"], cfg.get("idioma", "en"))
            await asyncio.sleep(900 if d else 120)

    async def bucle_vscode() -> None:
        """Sigue el chat de VS Code: lo nuevo va a la pantalla y cada mensaje de Claude, al móvil para que lo lea."""
        if not puente:
            return
        bucle = asyncio.get_running_loop()
        while True:
            try:
                r = await bucle.run_in_executor(None, puente.leer)
                if r["eventos"] or r.get("nueva"):
                    todo = await bucle.run_in_executor(None, puente.todo)
                    antes, estado["trabajando"] = estado["trabajando"], vscode.trabajando(todo)
                    await enviar({"tipo": "vscode", "eventos": r["eventos"], "nueva": bool(r.get("nueva")),
                                  "trabajando": estado["trabajando"]})
                    if not r.get("nueva"):  # cada mensaje de Claude, no solo el final, para que el móvil lo lea
                        ahora = time.time()
                        nuevos = marcar_respuestas(r["eventos"], movil_presente(), ahora)
                        estado["vscode_respuestas"] = (estado["vscode_respuestas"] + nuevos)[-30:]
                    if antes and not estado["trabajando"]:
                        final = next((e["texto"] for e in reversed(todo) if e["tipo"] == "claude"), None)
                        if final and estado["orden_movil"] and notificar:  # aviso aunque el móvil esté en otra app
                            await bucle.run_in_executor(None, notificar, frases.f(cfg, "vscode_termino"), final)
                        estado["orden_movil"] = False
            except Exception:  # noqa: BLE001
                logging.exception("Fallo leyendo VS Code")
            await asyncio.sleep(segundos_vscode)

    async def refrescar_cuenta() -> None:
        bucle = asyncio.get_running_loop()
        estado["cuenta"] = await bucle.run_in_executor(None, puente.cuenta)
        estado["uso"] = await bucle.run_in_executor(None, puente.uso)
        await enviar({"tipo": "cuenta", "cuenta": estado["cuenta"], "uso": estado["uso"],
                      "hora": time.strftime("%H:%M")})

    async def bucle_uso() -> None:
        if not puente:
            return
        while True:
            try:
                await refrescar_cuenta()
            except Exception:  # noqa: BLE001
                logging.exception("Fallo leyendo el uso de Claude")
            await asyncio.sleep(segundos_uso)

    async def vista_vscode(ws) -> None:
        bucle = asyncio.get_running_loop()
        todo = await bucle.run_in_executor(None, puente.todo)
        titulo = next((e["texto"] for e in reversed(todo) if e["tipo"] == "titulo"), "")
        await ws.send_json({"tipo": "vscode_inicio", "eventos": [e for e in todo if e["tipo"] != "titulo"][-80:],
                            "titulo": titulo, "trabajando": estado["trabajando"],
                            "modelo": await bucle.run_in_executor(None, puente.modelo)})
        if estado["cuenta"] is None:
            await refrescar_cuenta()
        else:
            await ws.send_json({"tipo": "cuenta", "cuenta": estado["cuenta"], "uso": estado["uso"],
                                "hora": time.strftime("%H:%M")})

    def movil_presente() -> bool:
        return time.time() - estado.get("movil_visto", 0) < VENTANA_MOVIL

    async def bucle_presencia() -> None:
        """Mientras Nexo está abierto en el móvil (a la vista), las respuestas de VS Code las lee el móvil:
        se renueva una marca corta que el Lector respeta. Si el móvil se cierra, deja de renovarse y caduca sola."""
        ruta = Path(cfg.get("lector_silencio_movil") or "")
        if not str(ruta) or str(ruta) == ".":
            return
        while True:
            try:
                if movil_presente():  # la misma cuenta con la que se marca cada respuesta
                    ruta.write_text(json.dumps({"hasta": estado["movil_visto"] + VENTANA_MOVIL}), encoding="utf-8")
                elif ruta.exists():
                    ruta.unlink(missing_ok=True)
            except OSError:
                logging.exception("No se pudo avisar al Lector de que el móvil está abierto")
            await asyncio.sleep(segundos_presencia)

    async def bucle_analisis() -> None:
        while True:
            try:
                await refrescar_analisis()
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(segundos_analisis)

    def tarea(coro) -> None:
        t = asyncio.ensure_future(coro)
        app["tareas"].add(t)
        t.add_done_callback(app["tareas"].discard)

    async def ws_handler(request: web.Request) -> web.WebSocketResponse:
        # Solo la pantalla de Nexo puede mandar órdenes: cualquier otra página abierta en el navegador
        # podría abrir este WebSocket y manejar el ordenador (el cerebro tiene permisos completos).
        if not es_local(request):
            raise web.HTTPForbidden(text="Solo desde la pantalla de Nexo.")
        ws = web.WebSocketResponse(heartbeat=30)
        await ws.prepare(request)
        estado["clientes"].add(ws)
        await ws.send_json({"tipo": "inicio", "historial": estado["historial"], "estado": estado["estado"],
                            "microfono": estado["microfono"], "escucha": estado["escucha"],
                            "palabra": cfg["palabra"], "tecla": cfg["tecla_hablar"], "idioma": cfg.get("idioma", "en"),
                            "viendo": estado.get("viendo", False)})
        if estado["datos"]:
            await ws.send_json({"tipo": "datos", "datos": estado["datos"]})
        if estado["avisos"]:
            await ws.send_json({"tipo": "analisis", "avisos": estado["avisos"]})
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                d = json.loads(msg.data)
            except ValueError:
                continue
            tipo = d.get("tipo")
            if tipo == "texto" and str(d.get("texto", "")).strip():
                tarea(entrada(str(d["texto"]).strip()))
            elif tipo in ("arreglar", "confirmar"):
                tarea(arreglar(str(d.get("arreglo")), confirmado=tipo == "confirmar"))
            elif tipo == "hablar":
                if oido:
                    oido.pulsar()
                else:
                    tarea(responder(frases.f(cfg, "sin_micro")))
            elif tipo == "escucha" and oido:
                oido.modo_escucha(bool(d.get("activo")))
                estado["escucha"] = oido.escucha
                await enviar({"tipo": "escucha", "activo": oido.escucha})
            elif tipo == "vincular":
                if not enlace_movil:
                    tarea(responder(frases.f(cfg, "movil_sin_config")))
                else:
                    import qrcode
                    import qrcode.image.svg
                    svg = qrcode.make(enlace_movil, image_factory=qrcode.image.svg.SvgPathImage, border=2).to_string()
                    await ws.send_json({"tipo": "qr", "svg": svg.decode("utf-8"),
                                        "direccion": enlace_movil.split("/entrar")[0],
                                        "codigo": vinculacion.nuevo_codigo() if vinculacion else ""})
            elif tipo == "vista" and d.get("valor") in ("nexo", "vscode"):
                estado["vista"] = d["valor"]
                if d["valor"] == "vscode":
                    if puente:
                        await vista_vscode(ws)
                    else:
                        tarea(responder(frases.f(cfg, "vscode_no")))
            elif tipo == "olvidar":
                await cerebro.olvidar()
                estado["historial"] = []
                await enviar({"tipo": "olvidado"})
        estado["clientes"].discard(ws)
        return ws

    ruta_cfg = Path(ruta_config) if ruta_config else config.CARPETA / "config.json"

    def solo_local(request: web.Request) -> None:
        # DNS rebinding: una web de fuera puede apuntar su nombre a 127.0.0.1; solo se contesta a los nombres locales
        if (request.host or "").rsplit(":", 1)[0] not in HOSTS_LOCALES:
            raise web.HTTPForbidden(text="Solo desde este ordenador.")

    async def index(request: web.Request):
        solo_local(request)
        if not ruta_cfg.exists():  # primera vez: el asistente de configuración
            raise web.HTTPFound("/configurar")
        # La pantalla del PC es la app del móvil en modo PC (puerto del móvil); la de antes sigue en /clasico
        if app["pc"].get("entrada"):
            raise web.HTTPSeeOther(app["pc"]["entrada"]())
        return web.FileResponse(carpeta_web / "index.html")

    async def clasico(request: web.Request):
        solo_local(request)
        return web.FileResponse(carpeta_web / "index.html")

    # ----- asistente de primera configuración -----
    CAMPOS = ("idioma", "nombre", "palabra", "ciudad", "carpetas")

    async def configurar(_):
        return web.FileResponse(carpeta_web / "configurar.html", headers={"Cache-Control": "no-store"})

    async def leer_configuracion(_):
        from . import correo
        d = {k: cfg.get(k) for k in CAMPOS}
        d["navegador"] = cfg.get("navegador")
        d["correos"] = list(correo.cargar_cuentas())  # solo las direcciones, nunca las claves
        d["configurado"] = ruta_cfg.exists()
        return web.json_response(d)

    async def ciudades(request: web.Request):
        q = request.query.get("q", "").strip()[:80]
        if not q:
            return web.json_response([])
        from . import equipo
        f = buscar_ciudad or equipo.buscar_ciudad
        return web.json_response(await asyncio.get_running_loop().run_in_executor(None, f, q, cfg.get("idioma", "en")))

    async def guardar_configuracion(request: web.Request):
        if not es_local(request):
            raise web.HTTPForbidden(text="Solo desde la pantalla de Nexo.")
        try:
            d = await request.json()
        except ValueError:
            raise web.HTTPBadRequest()
        try:
            actual = json.loads(ruta_cfg.read_text(encoding="utf-8")) if ruta_cfg.exists() else {}
        except ValueError:
            actual = {}
        for k in CAMPOS:
            if k in d:
                actual[k] = d[k]
                cfg[k] = d[k]
        ruta_cfg.write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")
        correo_nuevo = d.get("correo") or {}
        if correo_nuevo.get("direccion") and correo_nuevo.get("clave"):
            from . import correo
            try:
                correo.anadir_cuenta(str(correo_nuevo["direccion"]), str(correo_nuevo["clave"]))
            except ValueError:
                raise web.HTTPBadRequest() from None
        cfg["voz_movil"] = None
        config.completar(cfg)
        if hasattr(cerebro, "olvidar"):  # las instrucciones cambian: conversación nueva con los datos nuevos
            tarea(cerebro.olvidar())
        return web.json_response({"ok": True})

    async def leer_pro(_):
        m = cfg.get("movil") or {}
        return web.json_response({"activo": bool(m.get("pro") and m.get("activo")), "dominio": m.get("dominio", "") if m.get("pro") else ""})

    async def activar_pro(request: web.Request):
        """NexoControl Pro: la clave (número de suscripción de PayPal, I-…) conecta el móvil desde fuera sin servidor propio."""
        if not es_local(request):
            raise web.HTTPForbidden(text="Solo desde la pantalla de Nexo.")
        try:
            clave = str((await request.json()).get("clave", "")).strip()
        except (ValueError, AttributeError):
            raise web.HTTPBadRequest()
        from . import pro
        try:
            r = await asyncio.get_running_loop().run_in_executor(
                None, lambda: pro.activar(clave, cfg.get("pro_servidor", ""), ruta_cfg))
        except pro.ErrorPro as e:
            return web.json_response({"error": str(e)}, status=400)
        cfg["licencia"] = clave  # el latido la manda desde ya, sin reiniciar
        s = request.app["pc"].get("soporte")
        if s:
            await asyncio.get_running_loop().run_in_executor(None, s.latido)
        return web.json_response(r)

    async def al_arrancar(a: web.Application) -> None:
        a["tareas"] = set()
        a["bucle"] = asyncio.get_running_loop()
        tarea(bucle_datos())
        tarea(bucle_analisis())
        tarea(bucle_agenda())
        tarea(bucle_tiempo())
        tarea(bucle_vscode())
        tarea(bucle_presencia())
        tarea(bucle_uso())
        if hasattr(cerebro, "calentar"):
            tarea(cerebro.calentar())  # que la primera pregunta no espere al arranque de Claude

    async def al_parar(a: web.Application) -> None:
        for t in list(a["tareas"]):
            t.cancel()
        if hasattr(cerebro, "cerrar"):
            await cerebro.cerrar()

    # Para el oído (otro hilo): llevar lo oído al bucle del servidor
    def desde_oido(texto: str) -> None:
        app["bucle"].call_soon_threadsafe(tarea, entrada(texto))

    def estado_desde_oido(valor: str) -> None:
        app["bucle"].call_soon_threadsafe(tarea, poner_estado(valor))

    app["desde_oido"] = desde_oido
    app["preguntar_externo"] = preguntar_externo
    app["rapida"] = lambda texto: rapidas.responder(  # hora, fecha, el tiempo, estado del PC: sin ninguna IA
        texto, estado["datos"], estado["avisos"],
        {"ahora": datetime.now(), "tiempo": estado["tiempo"], "hoy": la_agenda().de_hoy(datetime.now())},
        idioma=cfg.get("idioma", "en"))

    async def vscode_externo(texto: str) -> str:
        estado["orden_movil"] = True
        await mensaje("tu", texto, "movil")
        return await a_vscode(texto, "movil")

    def vscode_movil() -> dict | None:
        if not puente:
            return None
        todo = puente.todo()
        return {"cuenta": estado["cuenta"], "uso": estado["uso"], "trabajando": estado["trabajando"],
                "titulo": next((e["texto"] for e in reversed(todo) if e["tipo"] == "titulo"), ""),
                "eventos": [e for e in todo if e["tipo"] in ("tu", "claude")][-12:],
                "actividad": [e for e in todo if e["tipo"] in ("herramienta", "codigo")][-6:],
                "fase": fase_vscode(todo), "ajustes": ajustes_claude()}

    def ajustes_claude() -> dict:
        from . import claude_ajustes
        try:
            modelo = puente.modelo()
        except Exception:  # noqa: BLE001 - sin conversación abierta
            modelo = None
        return {**claude_ajustes.actuales(modelo_sesion=modelo), **claude_ajustes.opciones(cfg.get("idioma", "en"))}

    def fase_vscode(todo: list) -> str:
        """pensando: acaba de recibir la orden y aún no ha hecho nada; trabajando: usando herramientas; reposo."""
        if not estado["trabajando"]:
            return "reposo"
        utiles = [e for e in todo if e["tipo"] != "titulo"]
        return "pensando" if utiles and utiles[-1]["tipo"] in ("tu", "claude") else "trabajando"

    app["vscode_externo"] = vscode_externo
    app["movil_presente"] = lambda: estado.__setitem__("movil_visto", time.time())

    def viendo_pantalla(activo: bool, donde: str = "móvil") -> None:
        estado["viendo"] = activo
        estado["viendo_donde"] = donde
        app["bucle"].call_soon_threadsafe(tarea, enviar({"tipo": "pantalla", "activo": activo, "donde": donde}))

    app["viendo_pantalla"] = viendo_pantalla
    app["vscode_respuestas"] = lambda: list(estado["vscode_respuestas"])
    app["sonados"] = lambda: list(estado["sonados"])
    app["estado_pc"] = lambda: {"datos": estado["datos"], "avisos": estado["avisos"] or [],
                                "historial": estado["historial"][-12:], "tiempo": estado["tiempo"],
                                "vscode": vscode_movil(), "idioma": cfg.get("idioma", "en")}
    app["estado_desde_oido"] = estado_desde_oido
    app.router.add_get("/", index)
    app.router.add_get("/clasico", clasico)
    app.router.add_get("/configurar", configurar)
    app.router.add_get("/api/configuracion", leer_configuracion)
    app.router.add_get("/api/ciudades", ciudades)
    app.router.add_post("/api/configuracion", guardar_configuracion)
    app.router.add_get("/api/pro", leer_pro)
    app.router.add_post("/api/pro/activar", activar_pro)
    app.router.add_get("/ws", ws_handler)
    app.router.add_static("/", carpeta_web)
    app.on_startup.append(al_arrancar)
    app.on_cleanup.append(al_parar)
    return app
