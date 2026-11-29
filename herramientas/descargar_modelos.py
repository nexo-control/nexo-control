"""Descarga los modelos de voz que necesita Nexo (gratis, de https://alphacephei.com/vosk/models).

    python herramientas/descargar_modelos.py            el del idioma de config.json (o español si no hay)
    python herramientas/descargar_modelos.py en es      los de esos idiomas

El modelo de Whisper lo descarga solo la primera vez faster-whisper. Además baja la voz de Nexo, Kokoro-82M (Apache 2.0,
~350 MB, modelos/kokoro/), salvo con --sin-voz.
"""
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent
MODELOS = CARPETA / "modelos"
VOSK = {  # el pequeño de cada idioma: basta para oír la palabra de activación
    "es": "vosk-model-small-es-0.42",
    "en": "vosk-model-small-en-us-0.15",
    "pt": "vosk-model-small-pt-0.3",
}


def nombre_vosk(idioma: str) -> str:
    return VOSK.get(idioma, VOSK["en"])


def descargar(idioma: str) -> Path:
    nombre = nombre_vosk(idioma)
    destino = MODELOS / nombre
    if (destino / "am").exists() or (destino / "conf").exists():
        print(f"{nombre}: ya está")
        return destino
    url = f"https://alphacephei.com/vosk/models/{nombre}.zip"
    print(f"Descargando {nombre}…")
    with urllib.request.urlopen(url, timeout=120) as r:
        datos = r.read()
    MODELOS.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        for n in z.namelist():  # nada fuera de la carpeta de modelos
            if n.startswith("/") or ".." in Path(n).parts:
                raise ValueError(f"ruta sospechosa en el zip: {n}")
        z.extractall(MODELOS)
    print(f"{nombre}: listo ({len(datos) // 1_000_000} MB)")
    return destino


KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def descargar_voz() -> Path:
    destino = MODELOS / "kokoro"
    destino.mkdir(parents=True, exist_ok=True)
    for nombre in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        f = destino / nombre
        if f.exists() and f.stat().st_size > 1_000_000:
            print(f"{nombre}: ya está")
            continue
        print(f"Descargando la voz de Nexo ({nombre})…")
        parcial = f.with_suffix(f.suffix + ".parcial")
        with urllib.request.urlopen(KOKORO + nombre, timeout=300) as r, open(parcial, "wb") as salida:
            while trozo := r.read(1 << 20):
                salida.write(trozo)
        parcial.replace(f)
        print(f"{nombre}: listo ({f.stat().st_size // 1_000_000} MB)")
    return destino


def main(args: list) -> None:
    sin_voz = "--sin-voz" in args
    idiomas = [a for a in args if not a.startswith("--")]
    if not idiomas:
        try:
            idiomas = [json.loads((CARPETA / "config.json").read_text(encoding="utf-8")).get("idioma", "es")]
        except (OSError, ValueError):
            idiomas = ["es"]
    for i in idiomas:
        descargar(i)
    if not sin_voz:
        descargar_voz()


if __name__ == "__main__":
    main(sys.argv[1:])
