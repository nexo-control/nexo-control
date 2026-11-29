"""Voz de Nexo: Kokoro en el propio PC (licencia Apache 2.0, se puede vender); de reserva, edge-tts. Si hay un lector de
pantalla configurado (lector_url), se le manda el texto a él."""
import re

import aiohttp

_EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


def limpiar_para_voz(texto: str) -> str:
    t = re.sub(r"```.*?```", " ", texto, flags=re.S)          # bloques de código
    t = re.sub(r"`[^`]*`", " ", t)                             # código en línea
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)             # enlaces markdown: queda el texto
    t = re.sub(r"https?://\S+", " ", t)                        # direcciones web
    t = re.sub(r"[A-Za-z]:\\(?:[^\\\n]*\\)*[^\\\s]*", " ", t)  # rutas de Windows (con espacios en carpetas)
    t = _EMOJI.sub(" ", t)
    t = re.sub(r"[*_#>|]+", " ", t)                            # formato markdown
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    return t


def tipo_audio(datos: bytes) -> str:
    return "audio/wav" if datos[:4] == b"RIFF" else "audio/mpeg"


def reproducir_mp3(datos: bytes) -> None:
    """Suena por los altavoces con el reproductor que trae Windows (MCI), sin programas de fuera. Espera a que acabe."""
    import ctypes
    import os
    import tempfile
    wav = tipo_audio(datos) == "audio/wav"
    fd, ruta = tempfile.mkstemp(suffix=".wav" if wav else ".mp3", prefix="nexo-voz-")
    with os.fdopen(fd, "wb") as f:
        f.write(datos)
    mci = ctypes.windll.winmm.mciSendStringW
    alias = "nexovoz" + str(os.getpid())
    try:
        if mci(f'open "{ruta}" type {"waveaudio" if wav else "mpegvideo"} alias {alias}', None, 0, None) == 0:
            mci(f"play {alias} wait", None, 0, None)
            mci(f"close {alias}", None, 0, None)
    finally:
        try:
            os.remove(ruta)
        except OSError:
            pass


async def decir(texto: str, cfg: dict) -> bool:
    """Por el lector de pantalla si hay uno configurado; si no, con la voz propia de Nexo por los altavoces."""
    limpio = limpiar_para_voz(texto)
    if not limpio:
        return False
    if not cfg.get("lector_url"):
        mp3 = await sintetizar(limpio, cfg.get("voz_movil") or "en-US-AvaNeural", cfg.get("idioma", "en"))
        if not mp3:
            return False
        import asyncio
        await asyncio.get_running_loop().run_in_executor(None, reproducir_mp3, mp3)
        return True
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3)) as s:
            async with s.post(cfg["lector_url"], json={"textos": [limpio]}) as r:
                return r.status < 300
    except (aiohttp.ClientError, OSError, TimeoutError):
        return False


async def sintetizar(texto: str, voz_nombre: str = "en-US-AvaNeural", idioma: str | None = None) -> bytes | None:
    """Audio (WAV de Kokoro o, de reserva, MP3 de edge-tts) para los altavoces o el móvil."""
    limpio = limpiar_para_voz(texto)
    if not limpio:
        return None
    from . import voz_kokoro
    if idioma and voz_kokoro.voz_de(idioma) and voz_kokoro.disponible():
        import asyncio
        try:
            return await asyncio.get_running_loop().run_in_executor(None, voz_kokoro.sintetizar, limpio, idioma)
        except Exception:  # noqa: BLE001 - si Kokoro falla, la voz de reserva
            pass
    return await _edge(limpio, voz_nombre)


async def _edge(limpio: str, voz_nombre: str) -> bytes | None:
    import edge_tts
    try:
        trozos = []
        async for t in edge_tts.Communicate(limpio, voz_nombre).stream():
            if t["type"] == "audio":
                trozos.append(t["data"])
        return b"".join(trozos) or None
    except Exception:  # noqa: BLE001 - sin internet o servicio caído: el móvil usará su propia voz
        return None
