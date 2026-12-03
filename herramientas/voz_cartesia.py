"""Voz de Cartesia (Sonic) para anuncios, reels, vídeos y los audios pregrabados del instalador. Plan Scale regalado por el programa de startups de Cartesia
(12 meses desde el 03-dic-2026, 8 M caracteres al mes). Solo para NUESTROS vídeos: la clave es nuestra y no va dentro
del producto que se vende (el programa sigue con Kokoro en el PC del cliente).

    python herramientas/voz_cartesia.py decir es "Texto" salida.wav [--voz ID] [--velocidad 1.05] [--emocion content]
    python herramientas/voz_cartesia.py voces es        (lista las voces de un idioma)
    python herramientas/voz_cartesia.py muestras es     (una frase con varias voces, para elegir)

La clave sale de ~/.jarvis/apis.env (cifrado) con el nombre CARTESIA_API_KEY; nunca se escribe ni se enseña.
"""
import json
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://api.cartesia.ai"
VERSION = "2026-08-14"
MODELO = "sonic-3.6"
# Voces de chica por defecto (los anuncios van con la chica hablando)
VOZ = {"es": "538a8872-3799-4df5-b373-b78493b766c6",   # Blanca, española, cálida
       "en": "a33f7a4c-100f-41cf-a1fd-5822e8fc253f",   # Lauren, narradora expresiva
       "pt": "c9611be8-aae9-4a93-bb1c-98dd6b7d52a4"}   # Isabella, brasileña, narración
DECIR = {"es": [("NexoControl", "Nexo Control"), ("VS Code", "Vi Es Code"), ("WhatsApp", "guasap")],
         "en": [("NexoControl", "Nexo Control")],
         "pt": [("NexoControl", "Nexo Control"), ("VS Code", "Vi És Code")]}
MUESTRAS = {"es": ["538a8872-3799-4df5-b373-b78493b766c6", "de38f545-c574-44e8-9b54-a7d6fec1c6b1",
                   "c0c374aa-09be-42d9-9828-4d2d7df86962", "d4db5fb9-f44b-4bd1-85fa-192e0f0d75f9",
                   "58e531e3-b212-49df-adee-c335a19c2429", "13ff5deb-2591-42ad-a356-63a04e524411"],
            "en": ["a33f7a4c-100f-41cf-a1fd-5822e8fc253f", "62ae83ad-4f6a-430b-af41-a9bede9286ca",
                   "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4", "47c38ca4-5f35-497b-b1a3-415245fb35e1"],
            "pt": ["c9611be8-aae9-4a93-bb1c-98dd6b7d52a4", "8d826d43-20ad-4c56-8d37-1048eccca1bf",
                   "d4b44b9a-82bc-4b65-b456-763fce4c52f9", "07b6f895-78b9-4921-8e10-8a21c99c2e8a"]}
FRASE = {"es": "Controla tu ordenador desde el móvil, estés donde estés. Así de fácil.",
         "en": "Control your computer from your phone, wherever you are. It's that easy.",
         "pt": "Controle seu computador pelo celular, onde você estiver. Simples assim."}


def texto_hablado(t: str, idioma: str) -> str:
    for a, b in DECIR.get(idioma, []):
        t = t.replace(a, b)
    return t


def peticion(texto: str, idioma: str, voz: str | None = None, velocidad: float | None = None,
             emocion: str | None = None) -> dict:
    p = {"model_id": MODELO, "transcript": texto, "voice": {"id": voz or VOZ[idioma]}, "language": idioma,
         "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 44100}}
    ajustes = {}
    if velocidad is not None:
        ajustes["speed"] = round(min(1.5, max(0.6, velocidad)), 2)
    if emocion:
        ajustes["emotion"] = emocion
    if ajustes:
        p["generation_config"] = ajustes
    return p


def cabeceras(clave: str) -> dict:
    return {"Authorization": f"Bearer {clave}", "Cartesia-Version": VERSION, "Content-Type": "application/json"}


def clave() -> str:
    sys.path.insert(0, str(RAIZ))
    from nexo import secreto
    for linea in secreto.leer_texto(Path.home() / ".jarvis" / "apis.env").splitlines():
        nombre, _, valor = linea.partition("=")
        if nombre.strip() == "CARTESIA_API_KEY":
            return valor.strip()
    raise SystemExit("Falta CARTESIA_API_KEY en ~/.jarvis/apis.env")


def _pedir(texto: str, idioma: str, **ajustes) -> bytes:
    datos = json.dumps(peticion(texto_hablado(texto, idioma), idioma, **ajustes)).encode()
    pet = urllib.request.Request(f"{URL}/tts/bytes", data=datos, headers=cabeceras(clave()), method="POST")
    with urllib.request.urlopen(pet, timeout=120) as r:
        return r.read()


def sintetizar(texto: str, idioma: str, **ajustes) -> bytes | None:
    """WAV 44,1 kHz con la voz del idioma, o None si no se puede (idioma sin voz, sin clave, sin red...)."""
    if idioma not in VOZ or not texto.strip():
        return None
    try:
        return _pedir(texto, idioma, **ajustes)
    except (SystemExit, OSError, ValueError):
        return None


def decir(texto: str, idioma: str, salida: Path, **ajustes) -> Path:
    audio = _pedir(texto, idioma, **ajustes)
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_bytes(audio)
    return salida


def voces(idioma: str) -> list:
    pet = urllib.request.Request(f"{URL}/voices?limit=100&language={idioma}", headers=cabeceras(clave()))
    with urllib.request.urlopen(pet, timeout=30) as r:
        return [(v["id"], v["name"], v.get("description") or "") for v in json.load(r)["data"]]


def _opcion(args, nombre, tipo=str):
    return tipo(args[args.index(nombre) + 1]) if nombre in args else None


def main(args: list) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if args[:1] == ["decir"] and len(args) >= 4:
        f = decir(args[2], args[1], Path(args[3]), voz=_opcion(args, "--voz"),
                  velocidad=_opcion(args, "--velocidad", float), emocion=_opcion(args, "--emocion"))
        print("hecho:", f)
    elif args[:1] == ["voces"] and len(args) == 2:
        for i, n, d in voces(args[1]):
            print(i, n, "|", d[:80])
    elif args[:1] == ["muestras"] and len(args) == 2:
        nombres = {i: n for i, n, _ in voces(args[1])}
        carpeta = RAIZ / "demo" / "audio" / "muestras_cartesia"
        for i in MUESTRAS[args[1]]:
            f = decir(FRASE[args[1]], args[1], carpeta / f"{args[1]}_{nombres.get(i, i[:8])}.wav", voz=i)
            print("hecho:", f)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
