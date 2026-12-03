import asyncio
import socket

from aiohttp import web

from nexo import puerta


def libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def test_si_el_puerto_muere_se_vuelve_a_abrir_solo():
    app = web.Application()
    app.router.add_get("/", lambda r: web.Response(text="hola"))
    runner = web.AppRunner(app)
    await runner.setup()
    p = libre()
    tarea = await puerta.abrir_vigilado(runner, "127.0.0.1", p, cada=0.2)
    try:
        assert await puerta.abierto("127.0.0.1", p)
        tarea.estado["sitio"]._server.close()  # como el WinError 64: el puerto deja de escuchar
        await asyncio.sleep(0.1)
        assert not await puerta.abierto("127.0.0.1", p)
        for _ in range(30):
            await asyncio.sleep(0.1)
            if await puerta.abierto("127.0.0.1", p):
                break
        assert await puerta.abierto("127.0.0.1", p)
    finally:
        tarea.cancel()
        await runner.cleanup()
