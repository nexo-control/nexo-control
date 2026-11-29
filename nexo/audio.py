"""Convierte el audio que manda el móvil (webm/opus, mp4/aac, wav…) a 16 kHz mono float32 con ffmpeg."""
import logging
import shutil
import subprocess

import numpy as np


def decodificar(datos: bytes, ffmpeg: str = "ffmpeg") -> np.ndarray:
    exe = shutil.which(ffmpeg) or ffmpeg
    try:
        r = subprocess.run([exe, "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", "16000", "pipe:1"],
                           input=datos, capture_output=True, timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return np.zeros(0, np.float32)
    if r.stderr:
        logging.warning("ffmpeg: %s", r.stderr.decode("utf-8", "replace").strip()[:500])
    if r.returncode != 0:
        return np.zeros(0, np.float32)
    return np.frombuffer(r.stdout, np.float32).copy()
