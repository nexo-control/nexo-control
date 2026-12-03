"""Arranca Nexo: python -m nexo

Dos puertas:
- 127.0.0.1:47400 la pantalla del PC (solo local, sin llave);
- 127.0.0.1:47401 el móvil (con llave), que es lo único que llega desde internet por el túnel al VPS.
"""
import asyncio
import logging
import json
from pathlib import Path
import threading

from aiohttp import web

from . import config, correo, movil, pantalla, puerta, push, tunel, voz
from . import cerebro as cerebro_mod, cuenta as cuenta_mod
from .cerebro import Cerebro
from .oido import Oido, hay_microfono
from .servidor import crear_app
from .vscode import Puente, instalar_atajo


async def principal() -> None:
    cfg = config.cargar()
    from . import ubicacion  # el tiempo de donde esté el ordenador, no de una ciudad fija
    ubicacion.Ubicacion(cfg, config.DATOS).arrancar()
    from . import visor as visor_mod
    visor_mod.IDIOMA = cfg.get("idioma", "es")  # títulos de lo que llega solo al Visualizador
    cerebro = Cerebro(cfg, config.CARPETA / "sesion.json")
    app = None
    oido = Oido(cfg, al_oir=lambda t: app["desde_oido"](t), al_estado=lambda e: app["estado_desde_oido"](e))
    micro = hay_microfono()
    if micro:
        oido.modo_escucha(bool(cfg.get("escucha_al_arrancar", True)))

    # El servidor del móvil escucha solo en este ordenador (127.0.0.1) y sirve también la pantalla del PC, así que va
    # siempre; lo que sale a internet (el túnel) solo se abre cuando el cliente vincula el móvil.
    llave = movil.cargar_llave(config.Path(cfg["movil"]["llave_fichero"]))
    vinculacion = movil.Vinculacion()
    try:
        if instalar_atajo():
            logging.info("Añadido a VS Code el atajo para escribir en el chat de Claude")
    except OSError:
        logging.exception("No se pudo añadir el atajo de VS Code")
    clave_push = config.Path(cfg["push_llave"]).expanduser()
    suscripciones = push.Suscripciones(config.DATOS / "suscripciones_push.json")
    app = crear_app(cfg, cerebro, correos_sin_leer=lambda: correo.resumen_no_leidos(idioma=cfg.get("idioma", "en")), notificar=lambda t, x: push.avisar(suscripciones, clave_push, t, x), oido=oido if micro else None,
                    enlace_movil=tunel.enlace(cfg, llave) if llave else None, vinculacion=vinculacion,
                    puente=Puente(idioma=cfg.get("idioma", "en"),
                                  refrescar=lambda: cuenta_mod.refrescar(cerebro_mod.ejecutable(cfg), cerebro_mod.entorno()), marca_lector=config.Path(cfg["lector_silencio"]) if cfg.get("lector_silencio") else None,
                                  excluir=lambda: {cerebro.sesion} if cerebro.sesion else set()))

    def preparar_oido():
        try:
            oido.cargar_modelos()  # también hace falta sin micrófono: el móvil manda audio
            if micro:
                oido.arrancar()
                import keyboard
                keyboard.add_hotkey(cfg["tecla_hablar"], oido.pulsar)
                logging.info("Oído listo (escucha=%s)", oido.escucha)
            else:
                logging.info("Sin micrófono en el PC: solo texto y móvil")
        except Exception:  # noqa: BLE001
            logging.exception("No se pudo preparar el oído")
    threading.Thread(target=preparar_oido, daemon=True).start()

    corredores = []
    r = web.AppRunner(app, access_log=None)
    await r.setup()
    vigias = [await puerta.abrir_vigilado(r, "127.0.0.1", cfg["puerto"])]  # se reabre solo si Windows lo cierra
    corredores.append(r)

    # La pantalla en la Android TV: página solo en la red de casa, con clave nueva cada vez que se comparte
    from . import tele as tele_mod
    cfg_tele = dict(cfg["tele"])
    try:
        cfg_tele["ip_pc"] = cfg_tele.get("ip_pc") or tele_mod.ip_del_pc()
    except OSError:
        cfg_tele["ip_pc"] = None
    cfg_tele["idioma"] = cfg.get("idioma", "en")
    la_tele = tele_mod.Tele(cfg_tele, recuerdo=config.DATOS / "tele.json")
    if cfg_tele["ip_pc"]:
        app_tele = tele_mod.crear_app_tele(la_tele, pantalla, config.CARPETA / "web",
                                           viendo=lambda activo: app["viendo_pantalla"](activo, "tele"))
        rt = web.AppRunner(app_tele, access_log=None)
        await rt.setup()
        try:
            await web.TCPSite(rt, cfg_tele["ip_pc"], cfg_tele["puerto_pagina"]).start()
            corredores.append(rt)
            logging.info("Pantalla para la tele en http://%s:%s", cfg_tele["ip_pc"], cfg_tele["puerto_pagina"])
        except OSError as e:  # puerto ocupado por otro programa: sin tele, pero Nexo arranca igual
            logging.warning("La pantalla para la tele no arranca (puerto %s: %s)", cfg_tele["puerto_pagina"], e)
            await rt.cleanup()

    # soporte: latido cada 5 minutos (licencia, versión, uso), errores al dueño y chat
    from . import soporte as soporte_mod
    el_soporte = soporte_mod.Soporte(cfg, config.DATOS)
    app["pc"]["soporte"] = el_soporte
    logging.getLogger().addHandler(soporte_mod.ManejadorErrores(el_soporte))

    def latir():
        while True:
            el_soporte.latido()
            __import__("time").sleep(soporte_mod.CADA)
    threading.Thread(target=latir, daemon=True, name="soporte-latido").start()
    from . import asistente as asistente_mod  # contesta solo en el «Servicio técnico» con el Claude del cliente
    el_asistente = asistente_mod.Asistente(cfg, el_soporte)
    from . import altas as altas_mod  # altas en las IA gratis que el cliente pidió en el instalador (las hace Nexo solo)
    altas_mod.Altas(cfg, config.CARPETA).arrancar()

    if llave:
        from . import oficina as oficina_mod  # otros ordenadores Linux por SSH (~/.jarvis/oficina.json; sin él, ninguno)
        vigilante = oficina_mod.Vigilante(oficina_mod.cargar(), idioma=cfg.get("idioma", "en"))
        vigilante.arrancar()
        from . import gastos as gastos_mod  # saldos de las APIs (~/.jarvis/apis.env) para la pestaña Gastos
        los_gastos = gastos_mod.Gastos(config.DATOS / "gastos.json")
        los_gastos.arrancar()
        from . import whatsapp as whatsapp_pc, whatsapp_nexo  # lo que se pide «por WhatsApp»: por el número de NexoControl
        wa_nexo = whatsapp_nexo.WhatsappNexo(cfg, config.DATOS)
        mensajero = whatsapp_nexo.Mensajero(wa_nexo, whatsapp_pc)
        app_movil = movil.crear_app_movil(
            llave, app["preguntar_externo"], transcribir=oido.transcribir, idioma=cfg.get("idioma", "en"),
            carpeta_web=config.CARPETA / "web", ffmpeg=cfg["ffmpeg"],
            sonados=app["sonados"], estado_pc=app["estado_pc"], vinculacion=vinculacion,
            sintetizar=lambda texto: voz.sintetizar(texto, cfg["voz_movil"], cfg.get("idioma", "en")), carpeta_diagnostico=config.DATOS,
            vscode=app["vscode_externo"], vscode_respuestas=app["vscode_respuestas"],
            push_clave=lambda: push.clave_publica(clave_push), push_suscripciones=suscripciones,
            pantalla=pantalla, viendo_pantalla=app["viendo_pantalla"], tele=la_tele,
            presente=app["movil_presente"],
            equipos=lambda: __import__("nexo.equipos", fromlist=["cargar"]).cargar(),
            equipos_ruta=__import__("nexo.equipos", fromlist=["FICHERO"]).FICHERO, oficina=vigilante, gastos=los_gastos,
            utilidades=__import__("nexo.utilidades", fromlist=["Utilidades"]).Utilidades(cfg, config.DATOS),
            visor=__import__("nexo.visor", fromlist=["Visor"]).Visor(config.DATOS / "visor", idioma=cfg.get("idioma", "en")),
            colocacion=config.DATOS / "pc_colocacion.json", soporte=el_soporte, asistente=el_asistente,
            whatsapp=mensajero, whatsapp_nexo=wa_nexo,
            enlace=lambda: tunel.enlace(cfg, llave) if llave else None,  # «Vincular móvil» en la pantalla del PC
            licencia=lambda: licencia_estado(cfg), activar_licencia=lambda clave: licencia_activar(cfg, clave, el_soporte),
            actualizador=__import__("nexo.actualizar", fromlist=["Actualizador"]).Actualizador(
                cfg, carpeta=config.CARPETA, datos=config.DATOS),
            privacidad=lambda valor: datos_anonimos(cfg, valor),
            copias=__import__("nexo.copia_seguridad", fromlist=["carpeta_copias"]).carpeta_copias(),
            ia=__import__("nexo.ia", fromlist=["Asistente"]).Asistente(
                pantalla, __import__("nexo.abrir", fromlist=["abrir"]), config.DATOS / "ia", rapida=app["rapida"],
                whatsapp=mensajero, ffmpeg=cfg["ffmpeg"],
                idioma=cfg.get("idioma", "en")),
            manos=__import__("nexo.manos", fromlist=["Manos"]).Manos(
                pantalla, __import__("nexo.abrir", fromlist=["abrir"]), rapida=app["rapida"],
                idioma=cfg.get("idioma", "en")).atender,
            directo=__import__("nexo.directo", fromlist=["Directo"]).Directo(
                cfg["ffmpeg"], config.Path(__import__("tempfile").gettempdir()) / "nexo-directo"))
        app["pc"]["entrada"] = lambda: f"http://127.0.0.1:{cfg['movil']['puerto']}/entrar?llave={llave}&ir=pc"
        rm = web.AppRunner(app_movil, access_log=None)
        await rm.setup()
        vigias.append(await puerta.abrir_vigilado(rm, "127.0.0.1", cfg["movil"]["puerto"]))
        corredores.append(rm)
        if cfg["movil"]["activo"] and cfg["movil"].get("vps"):
            tunel.mantener(cfg)
        logging.info("Móvil listo en el puerto %s", cfg["movil"]["puerto"])

    from . import bandeja
    if cfg.get("bandeja", True):
        bandeja.poner_icono(cfg["puerto"], config.CARPETA / "web" / "nexo-192.png", cfg.get("idioma", "en"))
    if cfg.get("vscode_escondido", True):
        threading.Thread(target=bandeja.vscode_escondido, daemon=True, name="vscode-escondido").start()

    try:
        await asyncio.Event().wait()
    finally:
        for c in corredores:
            await c.cleanup()


def datos_anonimos(cfg: dict, valor: bool | None = None, ruta=None) -> bool:
    """Lee o cambia si van los datos anónimos al servidor de NexoControl (se guarda en config.json y vale al momento)."""
    if valor is not None:
        ruta = Path(ruta or config.CARPETA / "config.json")
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
        except ValueError:
            datos = {}
        datos["datos_anonimos"] = bool(valor)
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        cfg["datos_anonimos"] = bool(valor)
    return cfg.get("datos_anonimos", True) is not False


def licencia_estado(cfg: dict) -> dict:
    """Lo que enseña la pantalla de licencia: si Pro está activo, su dirección, el precio y dónde suscribirse."""
    m = cfg.get("movil") or {}
    activo = bool(m.get("pro") and m.get("activo"))
    idioma = cfg.get("idioma", "en")
    web = cfg.get("pro_web", "").rstrip("/")
    return {"activo": activo, "dominio": m.get("dominio", "") if activo else "", "precio": cfg.get("pro_precio") or {},
            "suscribirse": f"{web}/{idioma + '/' if idioma in ('es', 'pt') else ''}pro.html" if web else ""}


def licencia_activar(cfg: dict, clave: str, el_soporte=None) -> dict:
    """Activa Pro con la clave de PayPal. Deja la memoria igual que el fichero para que la pantalla lo vea al momento."""
    from . import pro
    try:
        r = pro.activar(clave, cfg.get("pro_servidor", ""), config.CARPETA / "config.json")
    except pro.ErrorPro as e:
        return {"error": str(e)}
    datos = config.cargar(config.CARPETA / "config.json")
    cfg["movil"] = datos.get("movil", cfg.get("movil"))
    cfg["licencia"] = clave  # el latido la manda desde ya
    if el_soporte:
        try:
            el_soporte.latido()
        except Exception:  # el latido no puede tumbar la activación
            logging.exception("latido tras activar Pro")
    return {**r, "reiniciar": True}


def main() -> None:
    logging.basicConfig(filename=config.CARPETA / "nexo.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(principal())


if __name__ == "__main__":
    main()
