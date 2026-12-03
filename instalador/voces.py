"""Graba los audios del instalador con la voz de Cartesia (plan Scale regalado; Kokoro de reserva si falla) a partir de
pagina/textos.json:
cada pantalla con «voz» → pagina/voz/<idioma>/<pantalla>.mp3. Solo graba lo que ha cambiado.

    instalador\\.venv\\Scripts\\python instalador\\voces.py      (necesita kokoro-onnx y ffmpeg)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from herramientas import voz_cartesia  # noqa: E402
from nexo import voz_kokoro  # noqa: E402

TEXTOS = AQUI / "pagina" / "textos.json"
SALIDA = AQUI / "pagina" / "voz"


def grabar(texto: str, idioma: str) -> tuple[bytes | None, str]:
    """(wav, motor): Cartesia primero; si no se puede, Kokoro."""
    wav = voz_cartesia.sintetizar(texto, idioma)
    if wav:
        return wav, "cartesia"
    return voz_kokoro.sintetizar(texto, idioma), "kokoro"


def firma_de(texto: str, idioma: str) -> str:
    """Cambia si cambia el texto o la voz de Cartesia: entonces se vuelve a grabar."""
    return hashlib.sha256(f"cartesia:{voz_cartesia.MODELO}:{voz_cartesia.VOZ.get(idioma)}:{texto}".encode()).hexdigest()


def main() -> int:
    textos = json.loads(TEXTOS.read_text(encoding="utf-8"))
    hechos = 0
    for idioma, t in textos.items():
        carpeta = SALIDA / idioma
        carpeta.mkdir(parents=True, exist_ok=True)
        for pantalla, d in t.items():
            if not isinstance(d, dict) or not d.get("voz"):
                continue
            mp3, huella = carpeta / f"{pantalla}.mp3", carpeta / f"{pantalla}.huella"
            firma = firma_de(d["voz"], idioma)
            if mp3.exists() and huella.exists() and huella.read_text() == firma:
                continue
            wav, motor = grabar(d["voz"], idioma)
            if not wav:
                print(f"NO se pudo grabar {idioma}/{pantalla}")
                return 1
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "-", "-ac", "1", "-b:a", "64k", str(mp3)],
                           input=wav, check=True)
            huella.write_text(firma if motor == "cartesia" else "kokoro")  # con Kokoro se reintenta la próxima vez
            hechos += 1
            print(f"grabado {idioma}/{pantalla}.mp3 con {motor} ({mp3.stat().st_size // 1024} KB)")
    print(f"{hechos} audios nuevos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
