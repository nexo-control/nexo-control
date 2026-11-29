"""La pantalla del PC como vídeo en directo (HLS) para que el móvil la mande a una tele con Chromecast, como YouTube:
el móvil elige la tele con el botón de Cast y la tele reproduce https://<nexo>/directo/<clave>/directo.m3u8.

ffmpeg captura el escritorio (gdigrab) solo mientras alguien lo mira: si en SIN_MIRAR segundos nadie pide el vídeo,
se para solo. Cada vez una clave nueva en la dirección (la tele la pide sin galleta). Retraso: unos 3-6 s.
"""
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path

SIN_MIRAR = 45
_NOMBRE = re.compile(r"^(directo\.m3u8|seg\d{5}\.ts)$")


def tipo(nombre: str) -> str:
    return "application/vnd.apple.mpegurl" if nombre.endswith(".m3u8") else "video/mp2t"


class Directo:
    def __init__(self, ffmpeg: str, carpeta: Path, lanzar=None, reloj=time.monotonic):
        self.ffmpeg, self.carpeta = ffmpeg, Path(carpeta)
        self.lanzar = lanzar or (lambda orden, **kw: subprocess.Popen(orden, **kw))
        self.reloj = reloj
        self.proceso = None
        self.clave: str | None = None
        self.ultimo = 0.0
        self._candado = threading.Lock()

    def orden(self) -> list:
        return [self.ffmpeg, "-loglevel", "error", "-f", "gdigrab", "-framerate", "15", "-draw_mouse", "1",
                "-i", "desktop", "-vf", "scale=1280:-2", "-c:v", "libx264", "-preset", "veryfast", "-tune",
                "zerolatency", "-g", "15", "-pix_fmt", "yuv420p", "-b:v", "2000k", "-maxrate", "2500k", "-bufsize",
                "2500k", "-an", "-f", "hls", "-hls_time", "1", "-hls_list_size", "6",
                "-hls_flags", "delete_segments+omit_endlist+independent_segments",
                "-hls_segment_filename", str(self.carpeta / "seg%05d.ts"), str(self.carpeta / "directo.m3u8")]

    def iniciar(self) -> str:
        with self._candado:
            self._parar()
            if self.carpeta.exists():
                shutil.rmtree(self.carpeta, ignore_errors=True)
            self.carpeta.mkdir(parents=True, exist_ok=True)
            self.clave = secrets.token_urlsafe(24)
            self.ultimo = self.reloj()
            self.proceso = self.lanzar(self.orden(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return self.clave

    def activo(self) -> bool:
        return bool(self.proceso and self.proceso.poll() is None)

    def archivo(self, clave: str | None, nombre: str) -> Path | None:
        if not (self.clave and clave and secrets.compare_digest(self.clave, clave)) or not _NOMBRE.match(nombre or ""):
            return None
        self.ultimo = self.reloj()
        return self.carpeta / nombre

    def vigilar(self) -> None:
        """Llamar de vez en cuando: si nadie mira, se para."""
        if self.activo() and self.reloj() - self.ultimo > SIN_MIRAR:
            self.parar()

    def _parar(self) -> None:
        if self.proceso and self.proceso.poll() is None:
            self.proceso.terminate()
            try:
                self.proceso.wait(timeout=5)
            except Exception:  # noqa: BLE001
                pass
        self.proceso = None
        self.clave = None

    def parar(self) -> None:
        with self._candado:
            self._parar()
