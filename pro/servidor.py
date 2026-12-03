"""Servidor del plan Pro (en el VPS de NexoControl, solo en 127.0.0.1; Caddy le pasa lo que toca).

    POST /activar   {clave, nombre, llave}  → {dominio, puerto, servidor, usuario}   (público, por Caddy)
    GET  /tls?domain=…                      → 200 si es una dirección nuestra al día  (Caddy, on_demand_tls)
    GET  /auth  (X-Forwarded-Host)          → 200 + X-Nexo-Puerto, o 402              (Caddy, forward_auth)

Cada hora pregunta a la plataforma de cobros por cada ordenador y reescribe el fichero de llaves SSH
(lo lee sshd con AuthorizedKeysCommand para el usuario del túnel).

Panel del dueño (pro/instalaciones.py):
    POST /latido   {instalacion, clave, version, so, idioma, usos} → {licencia}   (cada programa, cada 5 min)
    POST /error    {instalacion, version, texto}                   (el programa manda solo sus fallos)
    POST /reporte {instalacion, caso, tema, tipo, resuelto, resumen, version, idioma}  (caso del servicio técnico)
    GET  /panel                                                    (la página; los datos piden la llave del dueño)
    GET  /panel/datos · /panel/errores · /panel/reportes?dias=30
    POST /panel/error_visto {id}                                    (Authorization: Bearer <PANEL_TOKEN>)

WhatsApp de NexoControl (pro/whatsapp.py): lo que el cliente pide «por WhatsApp» le llega desde nuestro número.
    POST /whatsapp/estado · /whatsapp/codigo · /whatsapp/enviar · /whatsapp/soltar   {instalacion, secreto, …}
    POST /whatsapp/aviso/<WA_LLAVE_AVISO>    (Evolution API, desde el propio VPS; Caddy no la deja pasar)

    python -m pro.servidor      (variables: PRO_DATOS, PRO_BASE, PRO_SSH_HOST, PRO_USUARIO, PRO_PUERTO, PRO_COBROS=creem|paypal
                                 las de la plataforma: CREEM_API_KEY o PAYPAL_CLIENT_ID/PAYPAL_SECRET/PAYPAL_PLAN,
                                 las del panel: PANEL_TOKEN, PRECIO_ALTA, PRECIO_MES
                                 y las de WhatsApp: WA_NUMERO, WA_EVOLUTION_URL, WA_EVOLUTION_CLAVE, WA_INSTANCIA, WA_LLAVE_AVISO)
"""
import asyncio
import hmac
import logging
import os
import tempfile
from pathlib import Path

from aiohttp import web

from .instalaciones import Instalaciones
from .licencias import Almacen, ClaveNoValida
from .paises import Paises
from . import whatsapp as wa

CADA = 3600
LIMITE_ACTIVAR = 10  # intentos por minuto y dirección IP
LIMITE_PROGRAMA = 30  # latidos, errores y reportes por minuto y dirección IP
LIMITE_NUEVAS = 5  # instalaciones nuevas por hora y dirección IP (que nadie llene el panel de instalaciones falsas)
PANEL_HTML = Path(__file__).with_name("panel.html")

ALMACEN = web.AppKey("almacen", Almacen)
COBROS = web.AppKey("cobros", object)
LLAVES = web.AppKey("llaves", Path)
DATOS = web.AppKey("datos", dict)
INSTALACIONES = web.AppKey("instalaciones", object)
PAISES = web.AppKey("paises", object)
WHATSAPP = web.AppKey("whatsapp", object)


def _ip(request) -> str:
    """La última de X-Forwarded-For es la que pone Caddy; la primera la puede inventar cualquiera."""
    xff = request.headers.get("X-Forwarded-For", "")
    return (xff.split(",")[-1].strip() if xff else "") or (request.remote or "")


def _demasiadas(app, cubo: str, ip: str, limite: int, ventana: float = 60) -> bool:
    ahora = asyncio.get_running_loop().time()
    clave = f"{cubo}:{ip}"
    intentos = [t for t in app[DATOS]["intentos"].get(clave, []) if ahora - t < ventana]
    app[DATOS]["intentos"][clave] = intentos + [ahora]
    if len(app[DATOS]["intentos"]) > 20000:  # que no crezca sin fin
        app[DATOS]["intentos"].clear()
    return len(intentos) >= limite


def escribir_llaves(app: web.Application) -> None:
    """De una vez (fichero temporal y cambio de nombre): sshd nunca lee un fichero a medias."""
    ruta = app[LLAVES]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=ruta.parent, prefix=".llaves-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(app[ALMACEN].llaves())
    os.chmod(tmp, 0o644)
    os.replace(tmp, ruta)


def revisar_ahora(app: web.Application) -> list:
    cambios = app[ALMACEN].revisar(app[COBROS])
    escribir_llaves(app)
    for id_, estado in cambios:
        logging.info("Licencia de %s: %s", id_, estado)
    return cambios


async def activar(request: web.Request) -> web.Response:
    app = request.app
    if _demasiadas(app, "activar", _ip(request), LIMITE_ACTIVAR):
        return web.json_response({"error": "Demasiados intentos: espera un minuto"}, status=429)
    try:
        d = await request.json()
        if not isinstance(d, dict):
            raise ValueError
    except ValueError:
        return web.json_response({"error": "Petición no válida"}, status=400)
    try:
        r = await asyncio.to_thread(app[ALMACEN].activar, str(d.get("clave", "")), str(d.get("nombre", "")),
                                    str(d.get("llave", "")), app[COBROS])
    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    except ClaveNoValida as e:
        return web.json_response({"error": str(e)}, status=402)
    except OSError:
        return web.json_response({"error": "La plataforma de cobros no contesta: prueba en unos minutos"}, status=503)
    escribir_llaves(app)
    return web.json_response({**r, "servidor": app[DATOS]["ssh_host"], "usuario": app[DATOS]["usuario"]})


async def tls(request: web.Request) -> web.Response:
    return web.Response(status=200 if request.app[ALMACEN].permitido(request.query.get("domain", "")) else 404)


async def auth(request: web.Request) -> web.Response:
    host = request.headers.get("X-Forwarded-Host") or request.host
    puerto = request.app[ALMACEN].puerto_de(host)
    if puerto is None:
        return web.Response(status=402, text="NexoControl Pro: esta licencia no está activa.")
    return web.Response(status=200, headers={"X-Nexo-Puerto": str(puerto)})


# --- lo que mandan los programas -----------------------------------------------------------------------------------
async def _json(request) -> dict:
    try:
        d = await request.json()
    except ValueError:
        raise ValueError("Petición no válida") from None
    if not isinstance(d, dict):
        raise ValueError("Petición no válida")
    return d


class Demasiadas(Exception):
    pass


def _del_programa(funcion):
    async def ruta(request: web.Request) -> web.Response:
        if _demasiadas(request.app, "programa", _ip(request), LIMITE_PROGRAMA):
            return web.json_response({"error": "Demasiadas peticiones: espera un minuto"}, status=429)
        try:
            return web.json_response(await funcion(request))
        except Demasiadas:
            return web.json_response({"error": "Demasiadas instalaciones nuevas: espera un rato"}, status=429)
        except ValueError as e:
            return web.json_response({"error": str(e)}, status=400)
    return ruta


@_del_programa
async def latido(request):
    d = await _json(request)
    nueva = not await asyncio.to_thread(request.app[INSTALACIONES].existe, str(d.get("instalacion") or ""))
    if nueva and _demasiadas(request.app, "nueva", _ip(request), LIMITE_NUEVAS, ventana=3600):
        raise Demasiadas()
    # el país sale de la IP (base de DB-IP en el propio VPS); lo que mande el programa o una cabecera no cuenta
    d["pais"] = request.app[PAISES].de(_ip(request)) if request.app.get(PAISES) else ""
    return await asyncio.to_thread(request.app[INSTALACIONES].latido, d, request.app[COBROS])


@_del_programa
async def error_programa(request):
    await asyncio.to_thread(request.app[INSTALACIONES].error, await _json(request))
    return {"ok": True}


@_del_programa
async def reporte_programa(request):
    d = await _json(request)
    await asyncio.to_thread(request.app[INSTALACIONES].reporte, d)
    return {"ok": True}


# --- WhatsApp de NexoControl ---------------------------------------------------------------------------------------
def _del_whatsapp(funcion):
    async def ruta(request: web.Request) -> web.Response:
        if _demasiadas(request.config_dict, "whatsapp", _ip(request), LIMITE_PROGRAMA):
            return web.json_response({"error": "Demasiadas peticiones: espera un minuto"}, status=429)
        central = request.config_dict[WHATSAPP]
        try:
            return web.json_response(await funcion(request, central, await _json(request)))
        except wa.NoEsTuyo:
            return web.json_response({"error": "Esta instalación no es tuya"}, status=403)
        except wa.SinUnir:
            return web.json_response({"error": "Primero conecta tu WhatsApp"}, status=409)
        except wa.Demasiados:
            return web.json_response({"error": "Demasiados mensajes: espera un rato"}, status=429)
        except ValueError as e:
            return web.json_response({"error": str(e)}, status=400)
        except OSError:
            return web.json_response({"error": "WhatsApp no contesta ahora: prueba en un rato"}, status=502)
    return ruta


@_del_whatsapp
async def wa_estado(request, central, d):
    return central.estado(d.get("instalacion"), d.get("secreto"))


@_del_whatsapp
async def wa_codigo(request, central, d):
    if not central.disponible:
        raise wa.SinUnir()
    return await asyncio.to_thread(central.codigo, d.get("instalacion"), d.get("secreto"), str(d.get("idioma") or "es"))


@_del_whatsapp
async def wa_enviar(request, central, d):
    await asyncio.to_thread(central.enviar, d)
    return {"ok": True}


@_del_whatsapp
async def wa_soltar(request, central, d):
    await asyncio.to_thread(central.enlaces.soltar, d.get("instalacion"), d.get("secreto"))
    return {"ok": True}


async def wa_aviso(request: web.Request) -> web.Response:
    central = request.config_dict[WHATSAPP]
    if not central.disponible or not central.aviso_valido(request.match_info["llave"]):
        raise web.HTTPNotFound()
    try:
        evento = await request.json()
    except ValueError:
        return web.json_response({"ok": False}, status=400)
    try:
        await asyncio.to_thread(central.aviso, evento)
    except OSError:
        logging.warning("WhatsApp: no se pudo confirmar la unión")
    return web.json_response({"ok": True})


def _app_whatsapp() -> web.Application:
    sub = web.Application(client_max_size=wa.MAX_ARCHIVO * 4 // 3 + 64 * 1024)  # solo aquí caben archivos
    sub.router.add_post("/estado", wa_estado)
    sub.router.add_post("/codigo", wa_codigo)
    sub.router.add_post("/enviar", wa_enviar)
    sub.router.add_post("/soltar", wa_soltar)
    sub.router.add_post("/aviso/{llave}", wa_aviso)
    return sub


# --- el panel del dueño --------------------------------------------------------------------------------------------
def _del_dueno(funcion):
    async def ruta(request: web.Request) -> web.Response:
        token = request.app[DATOS]["panel_token"]
        if not token:
            raise web.HTTPNotFound()
        dado = request.headers.get("Authorization", "")
        if not hmac.compare_digest(dado.encode(), f"Bearer {token}".encode()):
            if _demasiadas(request.app, "panel", _ip(request), LIMITE_ACTIVAR):
                return web.json_response({"error": "Demasiados intentos"}, status=429)
            return web.json_response({"error": "Llave del panel no válida"}, status=401)
        try:
            r = web.json_response(await funcion(request))
        except ValueError as e:
            r = web.json_response({"error": str(e)}, status=400)
        r.headers["Cache-Control"] = "no-store"
        return r
    return ruta


@_del_dueno
async def panel_datos(request):
    alm, d = request.app[INSTALACIONES], request.app[DATOS]
    return {"estadisticas": await asyncio.to_thread(alm.estadisticas, d["precio_alta"], d["precio_mes"]),
            "instalaciones": await asyncio.to_thread(alm.lista)}


@_del_dueno
async def panel_errores(request):
    return {"errores": await asyncio.to_thread(request.app[INSTALACIONES].errores)}


@_del_dueno
async def panel_error_visto(request):
    d = await _json(request)
    try:
        n = int(d.get("id"))
    except (TypeError, ValueError):
        raise ValueError("Número de error no válido") from None
    await asyncio.to_thread(request.app[INSTALACIONES].error_visto, n)
    return {"ok": True}


@_del_dueno
async def panel_reportes(request):
    try:
        dias = min(max(int(request.query.get("dias", "30")), 1), 365)
    except ValueError:
        dias = 30
    return await asyncio.to_thread(request.app[INSTALACIONES].reportes, dias)


async def panel_pagina(request: web.Request) -> web.Response:
    r = web.Response(text=PANEL_HTML.read_text(encoding="utf-8"), content_type="text/html")
    r.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff",
                      "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex, nofollow",
                      "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline';"
                                                 " img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
    return r


async def _bucle(app: web.Application) -> None:
    while True:
        try:
            await asyncio.to_thread(revisar_ahora, app)
        except Exception:  # noqa: BLE001
            logging.exception("No se pudieron revisar las licencias")
        await asyncio.sleep(CADA)


async def _arrancar(app: web.Application):
    tarea = asyncio.create_task(_bucle(app))
    yield
    tarea.cancel()


def crear_app(almacen: Almacen, cobros, llaves: Path, ssh_host: str, usuario: str, revisar: bool = False,
              instalaciones: Instalaciones | None = None, panel_token: str = "", precio_alta: float = 20, precio_mes: float = 5, paises=None,
              whatsapp=None):
    app = web.Application(client_max_size=16 * 1024)
    app[ALMACEN], app[COBROS], app[LLAVES] = almacen, cobros, Path(llaves)
    app[PAISES] = paises
    app[DATOS] = {"ssh_host": ssh_host, "usuario": usuario, "intentos": {}, "panel_token": panel_token or "",
                  "precio_alta": precio_alta, "precio_mes": precio_mes}
    app.router.add_post("/activar", activar)
    app.router.add_get("/tls", tls)
    app.router.add_get("/auth", auth)
    if instalaciones is not None:
        app[INSTALACIONES] = instalaciones
        app.router.add_post("/latido", latido)
        app.router.add_post("/error", error_programa)
        app.router.add_post("/reporte", reporte_programa)
        app.router.add_get("/panel", panel_pagina)
        app.router.add_get("/panel/datos", panel_datos)
        app.router.add_get("/panel/errores", panel_errores)
        app.router.add_post("/panel/error_visto", panel_error_visto)
        app.router.add_get("/panel/reportes", panel_reportes)
    if whatsapp is not None:
        app[WHATSAPP] = whatsapp
        app.add_subapp("/whatsapp/", _app_whatsapp())
    if revisar:
        app.cleanup_ctx.append(_arrancar)
    return app


def _whatsapp(datos: Path):
    """Sin WA_NUMERO, el WhatsApp de NexoControl está apagado y cada programa usa el WhatsApp de su ordenador."""
    numero = os.environ.get("WA_NUMERO", "")
    llave = os.environ.get("WA_LLAVE_AVISO", "")
    puente = None
    if numero:
        if len(llave) < 32:
            raise SystemExit("WA_LLAVE_AVISO tiene que tener al menos 32 caracteres")
        puente = wa.Evolution(os.environ.get("WA_EVOLUTION_URL", "http://127.0.0.1:8080"), os.environ["WA_EVOLUTION_CLAVE"],
                              os.environ.get("WA_INSTANCIA", "nexocontrol"))
    return wa.Central(wa.Enlaces(datos / "whatsapp.sqlite"), puente, numero=numero, llave_aviso=llave)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    datos = Path(os.environ.get("PRO_DATOS", "/var/lib/nexo-pro"))
    if os.environ.get("PRO_COBROS", "creem") == "paypal":
        from .paypal import PayPal
        cobros, limite = PayPal(), 3
    else:
        from .creem import Creem
        cobros, limite = Creem(), None  # Creem ya cuenta los ordenadores de cada licencia
    alm = Almacen(datos / "pro.sqlite", base=os.environ["PRO_BASE"], limite_por_clave=limite)
    token = os.environ.get("PANEL_TOKEN", "")
    if token and len(token) < 32:
        raise SystemExit("PANEL_TOKEN tiene que tener al menos 32 caracteres")
    app = crear_app(alm, cobros, datos / "llaves", ssh_host=os.environ["PRO_SSH_HOST"],
                    usuario=os.environ.get("PRO_USUARIO", "nexopro"), revisar=True,
                    instalaciones=Instalaciones(datos / "instalaciones.sqlite"), panel_token=token,
                    paises=Paises(datos / "paises.mmdb"), whatsapp=_whatsapp(datos),
                    precio_alta=float(os.environ.get("PRECIO_ALTA", "20")), precio_mes=float(os.environ.get("PRECIO_MES", "5")))
    web.run_app(app, host="127.0.0.1", port=int(os.environ.get("PRO_PUERTO", "47300")), print=None)


if __name__ == "__main__":
    main()
