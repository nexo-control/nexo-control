"""Voz de Nexo con licencia para vender: Kokoro-82M (Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M), en el
propio PC y sin internet. El modelo (~350 MB) lo baja `herramientas/descargar_modelos.py` a modelos/kokoro/.
Si no está, Nexo usa la voz de reserva (edge-tts)."""
import io
import threading
import wave
from pathlib import Path

from . import config

CARPETA = config.CARPETA / "modelos" / "kokoro"
MODELO, VOCES = "kokoro-v1.0.onnx", "voices-v1.0.bin"
_VOZ = {"en": ("af_heart", "en-us"), "es": ("ef_dora", "es"), "pt": ("pf_dora", "pt-br")}
_cargado = {"motor": None, "carpeta": None}
_candado = threading.Lock()


def voz_de(idioma: str) -> tuple[str, str] | None:
    return _VOZ.get(idioma)


def disponible(carpeta: Path | None = None) -> bool:
    carpeta = Path(carpeta or CARPETA)
    if not ((carpeta / MODELO).exists() and (carpeta / VOCES).exists()):
        return False
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    return True


def a_wav(muestras, sr: int) -> bytes:
    import numpy as np
    pcm = (np.clip(np.asarray(muestras, dtype=np.float32), -1, 1) * 32767).astype("<i2")
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return b.getvalue()


def _motor(carpeta: Path):
    with _candado:  # se carga una vez (1-2 s) y se reutiliza
        if _cargado["motor"] is None or _cargado["carpeta"] != carpeta:
            from kokoro_onnx import Kokoro
            _cargado["motor"] = Kokoro(str(carpeta / MODELO), str(carpeta / VOCES))
            _cargado["carpeta"] = carpeta
        return _cargado["motor"]


def sintetizar(texto: str, idioma: str, carpeta: Path | None = None) -> bytes | None:
    """WAV con la voz del idioma, o None si no hay voz de Kokoro para ese idioma."""
    v = voz_de(idioma)
    if not v or not texto.strip():
        return None
    carpeta = Path(carpeta or CARPETA)
    muestras, sr = _motor(carpeta).create(texto, voice=v[0], speed=1.0, lang=v[1])
    return a_wav(muestras, sr)
