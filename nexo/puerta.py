"""Que el puerto de Nexo no se quede cerrado.

En Windows, cuando el túnel del móvil cierra conexiones viejas, a veces el puerto que escucha muere con
«WinError 64: El nombre de red especificado ya no está disponible» y desde entonces nadie puede entrar
(el móvil se queda sin Nexo hasta reiniciar). Aquí se abre el puerto y se mira cada pocos segundos que siga
aceptando conexiones; si no, se vuelve a abrir solo.
"""
import asyncio
import logging

from aiohttp import web

CADA = 5  # segundos entre comprobaciones


async def abierto(host: str, puerto: int, espera: float = 2) -> bool:
    try:
        _, w = await asyncio.wait_for(asyncio.open_connection(host, puerto), espera)
    except (OSError, asyncio.TimeoutError):
        return False
    w.close()
    return True


async def abrir_vigilado(runner: web.AppRunner, host: str, puerto: int, cada: float = CADA) -> asyncio.Task:
    """Abre el puerto y deja una tarea que lo reabre si deja de aceptar conexiones."""
    estado = {"sitio": web.TCPSite(runner, host, puerto)}
    await estado["sitio"].start()

    async def bucle():
        while True:
            await asyncio.sleep(cada)
            if await abierto(host, puerto):
                continue
            logging.warning("Puerto %s cerrado de golpe: lo vuelvo a abrir", puerto)
            try:
                await estado["sitio"].stop()
            except Exception:  # noqa: BLE001 - ya estaba roto
                pass
            estado["sitio"] = web.TCPSite(runner, host, puerto)
            try:
                await estado["sitio"].start()
                logging.info("Puerto %s abierto otra vez", puerto)
            except OSError:
                logging.exception("No se pudo reabrir el puerto %s; lo intento en %s s", puerto, cada)

    tarea = asyncio.ensure_future(bucle())
    tarea.estado = estado  # para las pruebas
    return tarea
