"""El móvil como micrófono a distancia.

Es una aplicación aparte, en otro puerto (47401), que es lo único que llega desde internet (por el túnel al VPS).
Quien entre aquí maneja el ordenador entero, así que:
- hace falta la llave secreta: se abre una vez el enlace con la llave (código QR en la pantalla de Nexo) y el móvil
  queda recordado con una cookie (HttpOnly, SameSite=Strict, un año);
- las peticiones que mandan órdenes tienen que venir de esta misma página (Origin igual al Host);
- tras MAX_FALLOS llaves equivocadas desde la misma dirección, se bloquea una hora.
"""
import asyncio
import collections
import logging
import hashlib
import re
import unicodedata
import hmac
import json
import secrets
import time
from pathlib import Path
from typing import Awaitable, Callable

import aiohttp
from aiohttp import WSMsgType, web

from . import audio, equipos as equipos_
from .oido import es_orden

COOKIE = "nexo_movil"
MAX_FALLOS = 10
SEGUNDOS_BLOQUEO = 3600
MAX_AUDIO = 15 * 1024 * 1024
from . import frases  # noqa: E402  textos en el idioma del cliente

NO_ENTENDIDO = frases.f("es", "no_entendido")  # en español; la app usa el idioma que se le pase
MUY_CORTO = frases.f("es", "muy_corto")
MIN_SEGUNDOS = 1.0  # con menos, Whisper se inventa frases («¡Suscríbete!», «Abajo.»)
PUBLICOS = ("/entrar", "/vincular", "/manifest.webmanifest", "/nexo-192.png", "/nexo-512.png", "/movil.css", "/textos.js",
            "/sw.js",
            # la tele por internet: su página no tiene llave; ve la pantalla solo con la clave que da el código del móvil
            "/tv", "/tv/nuevo", "/tv/espera", "/tv/ws")  # el código del aviso no tiene nada privado y el navegador a veces lo pide sin galleta
SEGUNDOS_CODIGO = 600
MAX_AUDIOS = 10
_REPETIR = re.compile(r"^\W*(repite|repitelo|repitemelo|otra vez|que has dicho|que dijiste|no te he oido|"
                      r"no te oi|perdona\W+que)\b")


def es_repetir(texto: str) -> bool:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return bool(_REPETIR.search(t))
MAX_FALLOS_CODIGO = 20


class Vinculacion:
    """Código de 6 cifras que se ve en la tele: sirve una vez, caduca a los 10 minutos y se anula tras 20 fallos."""

    def __init__(self):
        self._codigo = None
        self._hasta = 0.0
        self._fallos = 0

    def nuevo_codigo(self) -> str:
        self._codigo = f"{secrets.randbelow(1_000_000):06d}"
        self._hasta = time.monotonic() + SEGUNDOS_CODIGO
        self._fallos = 0
        return self._codigo

    def comprobar(self, codigo: str) -> bool:
        if not self._codigo or time.monotonic() > self._hasta:
            self._codigo = None
            return False
        if hmac.compare_digest(str(codigo).strip(), self._codigo):
            self._codigo = None
            return True
        self._fallos += 1
        if self._fallos >= MAX_FALLOS_CODIGO:
            self._codigo = None
        return False


def cargar_llave(ruta: Path) -> str:
    """Lee la llave del móvil; si no existe, la crea (y no se vuelve a cambiar sola)."""
    ruta = Path(ruta)
    try:
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if linea.startswith("NEXO_MOVIL_LLAVE="):
                valor = linea.split("=", 1)[1].strip()
                if valor:
                    return valor
    except OSError:
        pass
    llave = secrets.token_urlsafe(32)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("# Llave del móvil de Nexo. Si la cambias, hay que volver a escanear el código QR.\n"
                    f"NEXO_MOVIL_LLAVE={llave}\n", encoding="utf-8")
    return llave


def _firma(llave: str) -> str:
    return hmac.new(llave.encode(), b"nexo-movil", hashlib.sha256).hexdigest()


def _ip(request: web.Request) -> str:
    return (request.headers.get("X-Forwarded-For") or request.remote or "?").split(",")[0].strip()


def crear_app_movil(llave: str, preguntar: Callable[[str], Awaitable[str]], transcribir: Callable,
                    carpeta_web: Path, ffmpeg: str = "ffmpeg", sonados: Callable[[], list] | None = None,
                    estado_pc: Callable[[], dict] | None = None,
                    vinculacion: Vinculacion | None = None,
                    sintetizar: Callable[[str], Awaitable[bytes | None]] | None = None,
                    carpeta_diagnostico: Path | None = None,
                    vscode: Callable[[str], Awaitable[str]] | None = None,
                    vscode_respuestas: Callable[[], list] | None = None,
                    push_clave: Callable[[], str] | None = None, push_suscripciones=None,
                    pantalla=None, viendo_pantalla: Callable[[bool], None] | None = None,
                    tele=None, presente: Callable[[], None] | None = None, directo=None,
                    idioma: str = "es", equipos: Callable[[], list] | None = None,
                    equipos_ruta: Path | None = None) -> web.Application:
    carpeta_web = Path(carpeta_web)
    firma = _firma(llave)
    fallos: dict = {}
    audios: collections.OrderedDict = collections.OrderedDict()
    ultima = {"respuesta": ""}

    respuestas = collections.deque(maxlen=20)  # lo que Nexo ha contestado al móvil, por si el móvil ya no esperaba
    en_curso = {"n": 0}
    trabajos = set()

    async def contestar(oido: str, destino: str = "nexo", peticion: str = "") -> web.Response:
        """La respuesta va con su audio (voz Elvira). «Repite» devuelve la última sin volver a pensar.
        Con destino «vscode» la orden se escribe en el chat de VS Code (su respuesta llega luego por /avisos).
        El trabajo sigue aunque el móvil salga de la aplicación o recargue: la respuesta se guarda y el móvil la
        recoge al volver (/avisos → «respuestas», con el id de su petición para no repetirla)."""
        async def trabajar() -> dict:
            en_curso["n"] += 1
            try:
                if es_repetir(oido) and ultima["respuesta"]:
                    respuesta = ultima["respuesta"]
                elif destino == "vscode":
                    respuesta = await vscode(oido) if vscode else frases.f(idioma, "vscode_no")
                else:
                    respuesta = await preguntar(oido)
                    ultima["respuesta"] = respuesta
                d = {"oido": oido, "respuesta": respuesta, "audio": None}
                if sintetizar:
                    mp3 = await sintetizar(respuesta)
                    if mp3:
                        i = secrets.token_urlsafe(8)
                        audios[i] = mp3
                        while len(audios) > MAX_AUDIOS:
                            audios.popitem(last=False)
                        d["audio"] = f"audio/{i}"
                d["momento"] = time.time()
                respuestas.append({"momento": d["momento"], "id": peticion, "texto": respuesta, "pregunta": oido,
                                   "audio": d["audio"]})
                return d
            finally:
                en_curso["n"] -= 1

        t = asyncio.ensure_future(trabajar())
        trabajos.add(t)
        t.add_done_callback(trabajos.discard)
        return web.json_response(await asyncio.shield(t))  # si el móvil se va, el trabajo no se corta

    def bloqueada(ip: str) -> bool:
        n, desde = fallos.get(ip, (0, 0.0))
        if time.monotonic() - desde > SEGUNDOS_BLOQUEO:
            fallos.pop(ip, None)
            return False
        return n >= MAX_FALLOS

    def autorizado(request: web.Request) -> bool:
        return hmac.compare_digest(request.cookies.get(COOKIE, ""), firma)

    def mismo_origen(request: web.Request) -> bool:
        origen = request.headers.get("Origin", "")
        return origen.split("://", 1)[-1] == request.host

    @web.middleware
    async def sin_cache(request: web.Request, handler):
        """El móvil siempre carga la última versión de la página (si no, se queda con la vieja)."""
        r = await handler(request)
        if isinstance(r, web.StreamResponse) and "Cache-Control" not in r.headers:
            r.headers["Cache-Control"] = "no-cache"
        return r

    @web.middleware
    async def guardian(request: web.Request, handler):
        if request.path in PUBLICOS or request.path.startswith("/directo/"):  # el directo lleva su clave en la dirección
            return await handler(request)
        if not autorizado(request):
            if request.method == "GET" and request.path in ("/", "/escritorio"):
                raise web.HTTPSeeOther("/entrar")  # a la página del código
            raise web.HTTPForbidden(text=frases.f(idioma, "sin_permiso"))
        if request.method == "POST" and not mismo_origen(request):
            raise web.HTTPForbidden(text=frases.f(idioma, "solo_nexo"))
        return await handler(request)

    def con_cookie(r, request):
        r.set_cookie(COOKIE, firma, max_age=365 * 86400, httponly=True, samesite="Strict",
                     secure=request.headers.get("X-Forwarded-Proto") == "https")
        return r

    async def entrar(request: web.Request) -> web.Response:
        ip = _ip(request)
        if "llave" not in request.query:  # sin llave: página para escribir el código que sale en la tele
            return web.FileResponse(carpeta_web / "vincular.html", headers={"Cache-Control": "no-store"})
        if bloqueada(ip):
            raise web.HTTPTooManyRequests(text="Demasiados intentos. Prueba dentro de una hora.")
        if not hmac.compare_digest(request.query.get("llave", ""), llave):
            n, desde = fallos.get(ip, (0, time.monotonic()))
            fallos[ip] = (n + 1, desde)
            raise web.HTTPForbidden(text="Llave equivocada.")
        raise con_cookie(web.HTTPSeeOther("/"), request)

    async def vincular(request: web.Request) -> web.Response:
        ip = _ip(request)
        if bloqueada(ip):
            raise web.HTTPTooManyRequests(text="Demasiados intentos. Prueba dentro de una hora.")
        if not mismo_origen(request):
            raise web.HTTPForbidden(text=frases.f(idioma, "solo_nexo"))
        try:
            codigo = str((await request.json()).get("codigo", ""))
        except ValueError:
            codigo = ""
        if not vinculacion or not vinculacion.comprobar(codigo):
            n, desde = fallos.get(ip, (0, time.monotonic()))
            fallos[ip] = (n + 1, desde)
            raise web.HTTPForbidden(text=frases.f(idioma, "codigo_mal"))
        return con_cookie(web.json_response({"ok": True}), request)

    async def pagina(request: web.Request):
        # En la dirección «nexocontrol.…» la portada es el escritorio remoto; en las demás, la página del móvil
        fichero = "escritorio.html" if request.host.split(".")[0].lower() == "nexocontrol" else "movil.html"
        return web.FileResponse(carpeta_web / fichero, headers={"Cache-Control": "no-store"})

    async def texto(request: web.Request) -> web.Response:
        try:
            t = str((await request.json()).get("texto", "")).strip()
        except ValueError:
            t = ""
        if not t:
            return web.json_response({"oido": "", "respuesta": frases.f(idioma, "no_entendido"), "audio": None})
        return await contestar(t, request.query.get("destino", "nexo"), request.headers.get("X-Peticion", "")[:64])

    async def voz(request: web.Request) -> web.Response:
        datos = await request.read()
        bucle = asyncio.get_running_loop()
        if carpeta_diagnostico:  # solo el último audio, para ver qué manda el móvil si algo falla
            try:
                carpeta_diagnostico.mkdir(parents=True, exist_ok=True)
                (carpeta_diagnostico / "ultimo_audio_movil.bin").write_bytes(datos)
            except OSError:
                pass
        pcm = await bucle.run_in_executor(None, audio.decodificar, datos, ffmpeg)
        if len(pcm) < MIN_SEGUNDOS * 16000:
            logging.info("Móvil: audio %s, %d bytes, %.1f s -> demasiado corto", request.content_type, len(datos),
                         len(pcm) / 16000)
            return web.json_response({"oido": "", "respuesta": frases.f(idioma, "muy_corto"), "audio": None})
        t = (await bucle.run_in_executor(None, transcribir, pcm)).strip()
        logging.info("Móvil: audio %s, %d bytes, %.1f s -> «%s»", request.content_type, len(datos), len(pcm) / 16000, t)
        if not es_orden(t) and not es_repetir(t):
            return web.json_response({"oido": t, "respuesta": frases.f(idioma, "no_entendido"), "audio": None})
        return await contestar(t, request.query.get("destino", "nexo"), request.headers.get("X-Peticion", "")[:64])

    async def audio_(request: web.Request) -> web.Response:
        mp3 = audios.get(request.match_info["id"])
        if mp3 is None:
            raise web.HTTPNotFound()
        from .voz import tipo_audio
        return web.Response(body=mp3, content_type=tipo_audio(mp3), headers={"Cache-Control": "no-store"})

    async def avisos(request: web.Request) -> web.Response:
        """Alarmas, temporizadores y recordatorios que han sonado (el móvil pregunta cada pocos segundos)."""
        try:
            desde = float(request.query.get("desde", "0"))
        except ValueError:
            desde = 0.0
        lista = [x for x in (sonados() if sonados else []) if x["momento"] > desde]
        vs = [x for x in (vscode_respuestas() if vscode_respuestas else []) if x["momento"] > desde]
        rs = [x for x in respuestas if x["momento"] > desde]
        return web.json_response({"avisos": lista, "vscode": vs, "respuestas": rs, "ahora": time.time()})

    async def estado(request: web.Request):
        if presente and request.query.get("visible") == "1":
            presente()  # el móvil está abierto y a la vista
        """Lo mismo que ve la pantalla del PC: datos, revisión y conversación."""
        d = dict(estado_pc()) if estado_pc else {"datos": None, "avisos": [], "historial": []}
        d["en_curso"] = en_curso["n"]  # al volver a la aplicación se sabe si Nexo sigue trabajando
        return web.json_response(d)

    async def push_clave_(_):
        if not push_clave:
            raise web.HTTPNotFound()
        return web.json_response({"clave": push_clave()})

    async def push_alta(request: web.Request) -> web.Response:
        if not push_suscripciones:
            raise web.HTTPNotFound()
        try:
            sub = await request.json()
        except ValueError:
            raise web.HTTPBadRequest()
        if not push_suscripciones.anadir(sub):
            raise web.HTTPBadRequest()
        return web.json_response({"ok": True})

    viendo = {"n": 0}

    async def pantalla_ws(request: web.Request) -> web.WebSocketResponse:
        """La pantalla del ordenador en directo: manda una imagen, espera a que el móvil la pinte («listo») y
        manda la siguiente (así nunca se acumulan si la conexión es lenta). Los toques llegan por el mismo canal."""
        if not pantalla:
            raise web.HTTPNotFound()
        if not mismo_origen(request):
            raise web.HTTPForbidden(text=frases.f(idioma, "solo_nexo"))
        ws = web.WebSocketResponse(heartbeat=20, max_msg_size=64 * 1024)
        await ws.prepare(request)
        bucle = asyncio.get_running_loop()
        listo = asyncio.Event()
        listo.set()
        ajustes = {"ancho": 1280, "calidad": 60, "trackpad": False}
        viendo["n"] += 1
        desde_otro_pc = request.query.get("desde") == "escritorio"
        if viendo_pantalla:
            if desde_otro_pc:
                try:
                    viendo_pantalla(True, "ordenador")
                except TypeError:  # avisos sencillos (pruebas)
                    viendo_pantalla(True)
            else:
                viendo_pantalla(True)
        logging.info("Móvil: viendo la pantalla")

        async def mandar():
            while not ws.closed:
                await listo.wait()
                if ajustes["trackpad"]:  # la imagen se ve en la tele: al móvil no se le manda nada
                    await asyncio.sleep(0.3)
                    continue
                listo.clear()
                inicio = time.monotonic()
                jpeg, _, _ = await bucle.run_in_executor(None, pantalla.capturar, ajustes["ancho"], ajustes["calidad"])
                if ws.closed:
                    break
                await ws.send_bytes(jpeg)
                await asyncio.sleep(max(0.0, 0.2 - (time.monotonic() - inicio)))  # como mucho 5 por segundo

        envio = asyncio.ensure_future(mandar())
        try:
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    continue
                try:
                    d = json.loads(msg.data)
                except ValueError:
                    continue
                t = d.get("tipo")
                if t == "listo":
                    listo.set()
                elif t == "clic":
                    boton = d.get("boton") if d.get("boton") in ("izquierdo", "derecho", "doble") else "izquierdo"
                    await bucle.run_in_executor(None, pantalla.clic, float(d.get("x", 0)), float(d.get("y", 0)), boton)
                elif t == "rueda":
                    await bucle.run_in_executor(None, pantalla.rueda, int(d.get("pasos", 0)))
                elif t == "tecla":
                    await bucle.run_in_executor(None, pantalla.tecla, str(d.get("tecla", "")))
                elif t == "escribir":
                    await bucle.run_in_executor(None, pantalla.escribir, str(d.get("texto", "")))
                elif t == "raton":  # escritorio remoto: el puntero va donde esté el ratón del otro ordenador
                    await bucle.run_in_executor(None, pantalla.mover_a, float(d.get("x", 0)), float(d.get("y", 0)))
                elif t == "boton":
                    if d.get("boton") in ("izquierdo", "derecho", "medio"):
                        await bucle.run_in_executor(None, pantalla.boton, d["boton"], bool(d.get("apretado")))
                elif t == "tecla_libre":
                    await bucle.run_in_executor(None, pantalla.tecla_libre, str(d.get("tecla", ""))[:40])
                elif t == "modo":
                    ajustes["trackpad"] = bool(d.get("trackpad"))
                    listo.set()
                elif t == "mover":
                    dx = max(-400.0, min(400.0, float(d.get("dx", 0))))
                    dy = max(-400.0, min(400.0, float(d.get("dy", 0))))
                    await bucle.run_in_executor(None, pantalla.mover, dx, dy)
                elif t == "clic_aqui":
                    boton = d.get("boton") if d.get("boton") in ("izquierdo", "derecho", "doble") else "izquierdo"
                    await bucle.run_in_executor(None, pantalla.clic_aqui, boton)
                elif t == "arrastre":
                    await bucle.run_in_executor(None, pantalla.boton_izquierdo, bool(d.get("apretado")))
                elif t == "calidad":
                    ajustes["ancho"] = 1920 if d.get("alta") else 1280
                    ajustes["calidad"] = 70 if d.get("alta") else 60
        finally:
            envio.cancel()
            viendo["n"] -= 1
            if viendo_pantalla and viendo["n"] == 0:
                viendo_pantalla(False)
            logging.info("Móvil: deja de ver la pantalla")
        return ws

    async def tele_aparatos(_):
        if not tele:
            raise web.HTTPNotFound()
        lista = await asyncio.get_running_loop().run_in_executor(None, tele.aparatos)
        return web.json_response({"aparatos": lista, "actual": tele.cfg.get("ip")})

    async def tele_compartir(request: web.Request) -> web.Response:
        if not tele:
            raise web.HTTPNotFound()
        try:
            ip = str((await request.json()).get("ip") or "") or None
        except ValueError:
            ip = None
        if ip and not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", ip):
            raise web.HTTPBadRequest()
        return web.json_response(await asyncio.get_running_loop().run_in_executor(None, tele.compartir, ip))

    async def tele_parar(_):
        if not tele:
            raise web.HTTPNotFound()
        return web.json_response(await asyncio.get_running_loop().run_in_executor(None, tele.parar))

    # ----- tele por internet: la página de la tele pide un código; el móvil lo escribe; la tele ve la pantalla -----
    codigos_tele = None
    if tele is not None:
        from .tele import CodigosTele
        codigos_tele = CodigosTele(tele)

    async def tv_pagina(_):
        if not codigos_tele:
            raise web.HTTPNotFound()
        return web.FileResponse(carpeta_web / "tv.html", headers={"Cache-Control": "no-store"})

    async def tv_nuevo(_):
        if not codigos_tele:
            raise web.HTTPNotFound()
        espera, codigo = codigos_tele.nuevo()
        return web.json_response({"id": espera, "codigo": codigo})

    async def tv_espera(request: web.Request):
        if not codigos_tele:
            raise web.HTTPNotFound()
        clave = codigos_tele.estado(request.query.get("id", ""))
        return web.json_response({"t": clave} if clave else {})

    async def tv_ws(request: web.Request):
        clave = request.query.get("t")
        if not tele or not tele.clave_valida(clave):
            raise web.HTTPForbidden()
        from .tele import emitir
        ws = web.WebSocketResponse(heartbeat=20)
        await ws.prepare(request)
        if viendo_pantalla:
            viendo_pantalla(True, "tele")
        try:
            # por internet: 6 imágenes en camino, más pequeñas y ligeras, hasta ~8 por segundo si la conexión da
            await emitir(ws, tele, clave, pantalla, calidad=50, pausa=0.1, en_vuelo=6, ancho=1024)
        finally:
            if viendo_pantalla:
                viendo_pantalla(False, "tele")
        return ws

    async def tele_codigo(request: web.Request):
        if not codigos_tele:
            raise web.HTTPNotFound()
        try:
            codigo = str((await request.json()).get("codigo", ""))
        except ValueError:
            raise web.HTTPBadRequest()
        return web.json_response({"ok": codigos_tele.vincular(codigo)})

    # ----- Cast (como YouTube): el móvil elige la tele con Chromecast y la tele reproduce este directo -----
    async def tele_cast(request: web.Request):
        if not directo:
            raise web.HTTPNotFound()
        clave = await asyncio.get_running_loop().run_in_executor(None, directo.iniciar)
        esquema = request.headers.get("X-Forwarded-Proto", request.scheme)
        return web.json_response({"url": f"{esquema}://{request.host}/directo/{clave}/directo.m3u8"})

    async def vscode_ajuste(request: web.Request) -> web.Response:
        """Cambiar el modelo o la potencia de Claude en VS Code: solo las opciones de la lista (claude_ajustes)."""
        from . import claude_ajustes
        try:
            d = await request.json()
            orden = claude_ajustes.orden(str(d.get("tipo", "")), str(d.get("valor", "")))
        except (ValueError, AttributeError):
            return web.json_response({"error": "opcion"}, status=400)
        if not vscode:
            return web.json_response({"error": "vscode"}, status=503)
        return web.json_response({"orden": orden, "respuesta": await vscode(orden)})

    async def tele_cast_parar(_):
        if directo:
            await asyncio.get_running_loop().run_in_executor(None, directo.parar)
        return web.json_response({"ok": True})

    async def directo_archivo(request: web.Request):
        if not directo:
            raise web.HTTPNotFound()
        nombre = request.match_info["nombre"]
        ruta = directo.archivo(request.match_info["clave"], nombre)
        if not ruta:
            raise web.HTTPNotFound()
        for _ in range(40):  # al arrancar, ffmpeg tarda unos segundos en escribir la lista
            if ruta.exists():
                break
            await asyncio.sleep(0.25)
        if not ruta.exists():
            raise web.HTTPNotFound()
        from .directo import tipo
        cab = {"Access-Control-Allow-Origin": "*", "Cache-Control": "no-cache" if nombre.endswith(".m3u8") else "max-age=60"}
        return web.Response(body=ruta.read_bytes(), content_type=tipo(nombre), headers=cab)

    async def vigilar_directo(app_):
        async def bucle():
            while True:
                await asyncio.sleep(10)
                if directo:
                    await asyncio.get_running_loop().run_in_executor(None, directo.vigilar)
        app_["vigilante_directo"] = asyncio.ensure_future(bucle())

    async def parar_vigilante(app_):
        t = app_.get("vigilante_directo")
        if t:
            t.cancel()
        if directo:
            directo.parar()

    async def escritorio(_):
        return web.FileResponse(carpeta_web / "escritorio.html", headers={"Cache-Control": "no-store"})

    async def sw(_):
        return web.FileResponse(carpeta_web / "sw.js", headers={"Service-Worker-Allowed": "/",
                                                                "Content-Type": "text/javascript"})

    # --- Otros ordenadores: este PC hace de puente (el móvil nunca ve sus llaves) ---
    async def equipos_lista(_):
        return web.json_response(equipos_.publico(equipos() if equipos else []))

    async def equipo_puente(request: web.Request) -> web.Response:
        ruta = request.match_info["ruta"]
        if not equipos_.permitida(request.method, ruta):
            raise web.HTTPNotFound()
        e = next((x for x in (equipos() if equipos else []) if x["id"] == request.match_info["id"]), None)
        if not e:
            raise web.HTTPNotFound()
        cabeceras = {"Origin": e["url"], "Cookie": f"{COOKIE}={equipos_.credencial(e, _firma)}"}
        for h in ("Content-Type", "X-Peticion"):
            if h in request.headers:
                cabeceras[h] = request.headers[h]
        cuerpo = await request.read() if request.method == "POST" else None
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=180, connect=6)) as s:
                async with s.request(request.method, f"{e['url']}/{ruta}", params=request.query, data=cuerpo,
                                     headers=cabeceras, allow_redirects=False) as r:
                    datos = await r.read()
                    return web.Response(status=r.status, body=datos,
                                        content_type=r.content_type or "application/json")
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
            return web.json_response({"error": f"{e['nombre']} está desconectado o apagado."}, status=502)

    async def equipos_anadir(request: web.Request) -> web.Response:
        """Añadir otro ordenador desde el móvil: nombre y el enlace de vincular que enseña su pantalla.
        Antes de guardarlo se comprueba que contesta y que la llave vale."""
        if not equipos_ruta:
            raise web.HTTPNotFound()
        try:
            d = await request.json()
        except ValueError:
            d = {}
        nombre = str(d.get("nombre", "")).strip()[:40]
        if not nombre:
            return web.json_response({"error": "Ponle un nombre al ordenador."}, status=400)
        from urllib.parse import parse_qs, urlsplit
        texto = str(d.get("direccion") or d.get("enlace") or "").strip()
        if texto and "://" not in texto:
            texto = "https://" + texto  # la pantalla del PC enseña la dirección sin «https://»
        p = urlsplit(texto)
        if p.scheme not in ("http", "https") or not p.netloc:
            return web.json_response({"error": "Escribe la dirección que sale en el otro ordenador al pulsar «Vincular móvil»."}, status=400)
        url = f"{p.scheme}://{p.netloc}"
        llave_otro = (parse_qs(p.query).get("llave") or [""])[0]
        codigo = str(d.get("codigo", "")).strip().replace(" ", "")
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
                if llave_otro:
                    cookie = _firma(llave_otro)
                else:  # con el código de 6 cifras, como el móvil: el otro PC da su cookie
                    async with s.post(f"{url}/vincular", json={"codigo": codigo}, headers={"Origin": url}) as r:
                        if r.status != 200 or COOKIE not in r.cookies:
                            return web.json_response({"error": "El código no vale o ha caducado: pulsa otra vez «Vincular móvil» en el otro ordenador y usa el nuevo."}, status=400)
                        cookie = r.cookies[COOKIE].value
                async with s.get(f"{url}/estado", headers={"Cookie": f"{COOKIE}={cookie}"}, allow_redirects=False) as r:
                    codigo_estado = r.status
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
            return web.json_response({"error": "El otro ordenador no contesta: comprueba que está encendido y con Nexo abierto."}, status=400)
        if codigo_estado != 200:
            return web.json_response({"error": "La llave de ese enlace no vale: vuelve a copiarlo del otro ordenador."}, status=400)
        e = equipos_.anadir_vinculado(nombre, url, cookie, equipos_ruta)
        return web.json_response({"id": e["id"], "nombre": e["nombre"]})

    async def equipos_quitar(request: web.Request) -> web.Response:
        if not equipos_ruta:
            raise web.HTTPNotFound()
        try:
            id_ = str((await request.json()).get("id", ""))
        except ValueError:
            id_ = ""
        return web.json_response({"quitado": equipos_.quitar(id_, equipos_ruta)})

    app = web.Application(middlewares=[sin_cache, guardian], client_max_size=MAX_AUDIO)
    app.router.add_post("/equipos/anadir", equipos_anadir)
    app.router.add_post("/equipos/quitar", equipos_quitar)
    app.router.add_get("/equipos", equipos_lista)
    app.router.add_route("*", "/equipo/{id}/{ruta:.+}", equipo_puente)
    app.router.add_get("/sw.js", sw)
    app.router.add_get("/pantalla/ws", pantalla_ws)
    app.router.add_get("/escritorio", escritorio)
    app.router.add_get("/tele/aparatos", tele_aparatos)
    app.router.add_post("/tele/compartir", tele_compartir)
    app.router.add_post("/tele/parar", tele_parar)
    app.router.add_post("/tele/codigo", tele_codigo)
    app.router.add_post("/tele/cast", tele_cast)
    app.router.add_post("/tele/cast/parar", tele_cast_parar)
    app.router.add_post("/vscode/ajuste", vscode_ajuste)
    app.router.add_get("/directo/{clave}/{nombre}", directo_archivo)
    app.on_startup.append(vigilar_directo)
    app.on_cleanup.append(parar_vigilante)
    app.router.add_get("/tv", tv_pagina)
    app.router.add_post("/tv/nuevo", tv_nuevo)
    app.router.add_get("/tv/espera", tv_espera)
    app.router.add_get("/tv/ws", tv_ws)
    app.router.add_get("/push/clave", push_clave_)
    app.router.add_post("/push/alta", push_alta)
    app.router.add_get("/avisos", avisos)
    app.router.add_get("/estado", estado)
    app.router.add_get("/entrar", entrar)
    app.router.add_post("/vincular", vincular)
    app.router.add_get("/", pagina)
    app.router.add_post("/texto", texto)
    app.router.add_post("/voz", voz)
    app.router.add_get("/audio/{id}", audio_)
    app.router.add_static("/", carpeta_web)
    return app
