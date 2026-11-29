"""Arranca Nexo: python -m nexo

Dos puertas:
- 127.0.0.1:47400 la pantalla del PC (solo local, sin llave);
- 127.0.0.1:47401 el móvil (con llave), que es lo único que llega desde internet por el túnel al VPS.
"""
import asyncio
import logging
import threading

from aiohttp import web

from . import config, correo, movil, pantalla, push, tunel, voz
from . import cerebro as cerebro_mod, cuenta as cuenta_mod
from .cerebro import Cerebro
from .oido import Oido, hay_microfono
from .servidor import crear_app
from .vscode import Puente, instalar_atajo


async def principal() -> None:
    cfg = config.cargar()
    cerebro = Cerebro(cfg, config.CARPETA / "sesion.json")
    app = None
    oido = Oido(cfg, al_oir=lambda t: app["desde_oido"](t), al_estado=lambda e: app["estado_desde_oido"](e))
    micro = hay_microfono()
    if micro:
        oido.modo_escucha(bool(cfg.get("escucha_al_arrancar", True)))

    llave = movil.cargar_llave(config.Path(cfg["movil"]["llave_fichero"])) if cfg["movil"]["activo"] else None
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
    await web.TCPSite(r, "127.0.0.1", cfg["puerto"]).start()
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
        await web.TCPSite(rt, cfg_tele["ip_pc"], cfg_tele["puerto_pagina"]).start()
        corredores.append(rt)
        logging.info("Pantalla para la tele en http://%s:%s", cfg_tele["ip_pc"], cfg_tele["puerto_pagina"])

    if llave:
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
            equipos_ruta=__import__("nexo.equipos", fromlist=["FICHERO"]).FICHERO,
            directo=__import__("nexo.directo", fromlist=["Directo"]).Directo(
                cfg["ffmpeg"], config.Path(__import__("tempfile").gettempdir()) / "nexo-directo"))
        rm = web.AppRunner(app_movil, access_log=None)
        await rm.setup()
        await web.TCPSite(rm, "127.0.0.1", cfg["movil"]["puerto"]).start()
        corredores.append(rm)
        tunel.mantener(cfg)
        logging.info("Móvil listo en el puerto %s", cfg["movil"]["puerto"])

    try:
        await asyncio.Event().wait()
    finally:
        for c in corredores:
            await c.cleanup()


def main() -> None:
    logging.basicConfig(filename=config.CARPETA / "nexo.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(principal())


if __name__ == "__main__":
    main()
