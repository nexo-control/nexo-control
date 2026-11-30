"""Servidor del plan Pro (en el VPS de NexoControl, solo en 127.0.0.1; Caddy le pasa lo que toca).

    POST /activar   {clave, nombre, llave}  → {dominio, puerto, servidor, usuario}   (público, por Caddy)
    GET  /tls?domain=…                      → 200 si es una dirección nuestra al día  (Caddy, on_demand_tls)
    GET  /auth  (X-Forwarded-Host)          → 200 + X-Nexo-Puerto, o 402              (Caddy, forward_auth)

Cada hora pregunta a la plataforma de cobros por cada ordenador y reescribe el fichero de llaves SSH
(lo lee sshd con AuthorizedKeysCommand para el usuario del túnel).

    python -m pro.servidor      (variables: PRO_DATOS, PRO_BASE, PRO_SSH_HOST, PRO_USUARIO, PRO_PUERTO, PRO_COBROS=creem|paypal
                                 y las de la plataforma: CREEM_API_KEY o PAYPAL_CLIENT_ID/PAYPAL_SECRET/PAYPAL_PLAN)
"""
import asyncio
import logging
import os
import tempfile
from pathlib import Path

from aiohttp import web

from .licencias import Almacen, ClaveNoValida

CADA = 3600
LIMITE_ACTIVAR = 10  # intentos por minuto y dirección IP

ALMACEN = web.AppKey("almacen", Almacen)
COBROS = web.AppKey("cobros", object)
LLAVES = web.AppKey("llaves", Path)
DATOS = web.AppKey("datos", dict)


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
    ip = request.headers.get("X-Forwarded-For", request.remote or "").split(",")[0].strip()
    ahora = asyncio.get_running_loop().time()
    intentos = [t for t in app[DATOS]["intentos"].get(ip, []) if ahora - t < 60]
    if len(intentos) >= LIMITE_ACTIVAR:
        return web.json_response({"error": "Demasiados intentos: espera un minuto"}, status=429)
    app[DATOS]["intentos"][ip] = intentos + [ahora]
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


def crear_app(almacen: Almacen, cobros, llaves: Path, ssh_host: str, usuario: str, revisar: bool = False):
    app = web.Application(client_max_size=16 * 1024)
    app[ALMACEN], app[COBROS], app[LLAVES] = almacen, cobros, Path(llaves)
    app[DATOS] = {"ssh_host": ssh_host, "usuario": usuario, "intentos": {}}
    app.router.add_post("/activar", activar)
    app.router.add_get("/tls", tls)
    app.router.add_get("/auth", auth)
    if revisar:
        app.cleanup_ctx.append(_arrancar)
    return app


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
    app = crear_app(alm, cobros, datos / "llaves", ssh_host=os.environ["PRO_SSH_HOST"],
                    usuario=os.environ.get("PRO_USUARIO", "nexopro"), revisar=True)
    web.run_app(app, host="127.0.0.1", port=int(os.environ.get("PRO_PUERTO", "47300")), print=None)


if __name__ == "__main__":
    main()
