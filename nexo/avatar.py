"""«Tu avatar»: un vídeo tuyo hablando, hecho con una foto tuya y tu voz (o un texto que dice la voz de Nexo).

Usa InfiniteTalk en kie.ai (docs.kie.ai/market/infinitalk/from-audio) con la cuenta del propio usuario (KIE_API_KEY):
lo cobra kie, no NexoControl, unos 0,06 $ por segundo en 720p y 0,015 $ en 480p. Nunca se gasta sin que el usuario
diga que sí (eso lo controla la pestaña IA). InfiniteTalk hace como mucho 15 s por vídeo: lo más largo se parte en
trozos de 15 s con la misma foto y luego se unen con ffmpeg. La foto y el audio se suben a kie solo para hacer el
vídeo; kie los borra a las 24 horas.
"""
import base64
import math
import re
import subprocess
import tempfile
from pathlib import Path

import requests

from . import generadores

PRECIO_S = {"720p": 0.06, "480p": 0.015}   # dólares por segundo (kie.ai/infinitalk, 1 crédito = 0,005 $)
TROZO = 15                                  # segundos como mucho por vídeo de InfiniteTalk
MAX_SEGUNDOS = 60
SUBIR = "https://kieai.redpandaai.co/api/file-base64-upload"
INDICACION = ("A person talking naturally to the camera, friendly expression, subtle head movements, natural blinking, "
              "steady camera.")
_SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW: que ffmpeg no abra consola


def coste(segundos: float, resolucion: str = "720p") -> float:
    return math.ceil(round(math.ceil(min(segundos, MAX_SEGUNDOS)) * PRECIO_S[resolucion] * 100, 6)) / 100


def trozos(segundos: float) -> list:
    """[(inicio, largo)] de 15 s como mucho."""
    total, salida, inicio = math.ceil(segundos), [], 0
    while inicio < total:
        salida.append((inicio, min(TROZO, total - inicio)))
        inicio += TROZO
    return salida


def es_audio(d: bytes) -> bool:
    return (d[:3] == b"ID3" or d[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")       # mp3
            or (d[:4] == b"RIFF" and d[8:12] == b"WAVE") or d[:4] in (b"OggS", b"fLaC")
            or d[:4] == b"\x1aE\xdf\xa3"                                              # webm (Chrome)
            or d[4:8] == b"ftyp")                                                     # m4a / mp4 (iPhone)


def _ffmpeg(args: list, ffmpeg: str = "ffmpeg") -> subprocess.CompletedProcess:
    return subprocess.run([ffmpeg, "-hide_banner", "-y", *args], capture_output=True, timeout=300,
                          creationflags=_SIN_VENTANA if hasattr(subprocess, "STARTUPINFO") else 0)


def a_mp3(datos: bytes, destino: Path, ffmpeg: str = "ffmpeg") -> None:
    """Cualquier audio (o vídeo con sonido) del móvil a mp3 mono. Pasa por un fichero: el mp4 del iPhone no va por tubería."""
    with tempfile.TemporaryDirectory() as t:
        origen = Path(t) / "entrada"
        origen.write_bytes(datos)
        r = _ffmpeg(["-i", str(origen), "-vn", "-ac", "1", "-ar", "44100", "-b:a", "128k", str(destino)], ffmpeg)
    if r.returncode or not Path(destino).exists() or Path(destino).stat().st_size < 200:
        Path(destino).unlink(missing_ok=True)
        raise ValueError("no es un audio que se pueda leer")


def duracion(ruta: Path, ffmpeg: str = "ffmpeg") -> float:
    r = _ffmpeg(["-i", str(ruta)], ffmpeg)
    m = re.search(rb"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    if not m:
        raise ValueError("no se sabe cuánto dura")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def cortar(origen: Path, inicio: float, largo: float, destino: Path, ffmpeg: str = "ffmpeg") -> None:
    r = _ffmpeg(["-ss", str(inicio), "-t", str(largo), "-i", str(origen), "-ac", "1", "-b:a", "128k", str(destino)], ffmpeg)
    if r.returncode:
        raise RuntimeError("no se pudo cortar el audio")


def unir(piezas: list, destino: Path, ffmpeg: str = "ffmpeg") -> None:
    if len(piezas) == 1:
        Path(destino).write_bytes(Path(piezas[0]).read_bytes())
        return
    lista = Path(piezas[0]).parent / "lista.txt"
    lista.write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in piezas), encoding="utf-8")
    r = _ffmpeg(["-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(destino)], ffmpeg)
    if r.returncode:  # si no casan los formatos, se vuelve a codificar
        r = _ffmpeg(["-f", "concat", "-safe", "0", "-i", str(lista), "-c:v", "libx264", "-preset", "veryfast",
                     "-c:a", "aac", str(destino)], ffmpeg)
    if r.returncode:
        raise RuntimeError("no se pudieron unir los trozos")


class Generador:
    """Hace el vídeo con kie. subir/tarea/bajar se pueden cambiar (pruebas)."""
    MAX = MAX_SEGUNDOS

    def __init__(self, claves: dict | None = None, ffmpeg: str = "ffmpeg", subir=None, tarea=None, bajar=None):
        self.claves, self.ffmpeg = claves or {}, ffmpeg
        self._subir = subir or self._subir_kie
        self._tarea = tarea or self._tarea_kie
        self._bajar = bajar or self._bajar_http

    def __repr__(self):  # nunca la clave
        return "Generador(avatar)"

    def configurado(self) -> bool:
        return bool(self.claves.get("KIE_API_KEY"))

    def duracion(self, ruta: Path) -> float:
        return duracion(ruta, self.ffmpeg)

    def a_mp3(self, datos: bytes, destino: Path) -> None:
        a_mp3(datos, destino, self.ffmpeg)

    # ----- kie -----
    def _subir_kie(self, ruta: Path, tipo: str) -> str:
        datos = base64.b64encode(Path(ruta).read_bytes()).decode()
        r = requests.post(SUBIR, json={"base64Data": f"data:{tipo};base64,{datos}", "uploadPath": "nexocontrol/avatar"},
                          headers={"Authorization": f"Bearer {self.claves['KIE_API_KEY']}"}, timeout=120)
        d = r.json() if r.content else {}
        url = (d.get("data") or {}).get("downloadUrl")
        if r.status_code >= 400 or not url:
            raise generadores.FalloServicio(f"kie no aceptó el archivo ({r.status_code})")
        return url

    def _tarea_kie(self, cuerpo: dict) -> str:
        return generadores.Kie(self.claves)._tarea(cuerpo, 10)

    @staticmethod
    def _bajar_http(url: str, destino: Path) -> None:
        with requests.get(url, stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(destino, "wb") as f:
                for trozo in r.iter_content(1 << 16):
                    f.write(trozo)

    def crear(self, foto: Path, audio: Path, destino: Path, resolucion: str = "720p") -> None:
        segundos = duracion(audio, self.ffmpeg)
        if segundos > MAX_SEGUNDOS + 0.5:
            raise ValueError(f"dura {segundos:.0f} s y el máximo es {MAX_SEGUNDOS}")
        foto_url = self._subir(foto, "image/jpeg")
        with tempfile.TemporaryDirectory() as t:
            piezas = []
            for i, (inicio, largo) in enumerate(trozos(segundos)):
                pedazo = Path(t) / f"voz{i}.mp3"
                cortar(audio, inicio, largo, pedazo, self.ffmpeg)
                video_url = self._tarea({"model": "infinitalk/from-audio",
                                         "input": {"image_url": foto_url, "audio_url": self._subir(pedazo, "audio/mpeg"),
                                                   "prompt": INDICACION, "resolution": resolucion}})
                video = Path(t) / f"video{i}.mp4"
                self._bajar(video_url, video)
                piezas.append(video)
            unir(piezas, Path(destino), self.ffmpeg)
