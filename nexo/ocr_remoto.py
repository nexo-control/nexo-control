"""Leer el texto de la pantalla en otro ordenador de la casa (Tesseract por SSH), para gastar menos.

Opcional: solo se usa si config.json trae «ocr_remoto» con activo=true. Junto a cada captura, Nexo recibe el texto que
se ve y el punto de cada línea (en coordenadas de ESA imagen). Si con eso basta para decidir y pulsar, no hace falta
leer la imagen. Si no está configurado, si el otro ordenador no responde o tarda más de max_s segundos, devuelve None
y Nexo sigue exactamente como antes.

config.json:  "ocr_remoto": {"activo": true, "ssh": "usuario@ip", "llave": "~/.ssh/llave", "max_s": 6}
"""
import subprocess
from pathlib import Path

ORDEN = "OMP_THREAD_LIMIT=4 tesseract - - -l spa+eng --oem 1 --psm 3 tsv 2>/dev/null"


def lineas_de_tsv(tsv: str, conf_min: int = 60) -> list[tuple[str, int, int]]:
    """Agrupa las palabras de Tesseract en líneas: (texto, x_centro, y_centro). Descarta palabras dudosas."""
    grupos: dict[tuple, list] = {}
    for fila in tsv.splitlines()[1:]:
        c = fila.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        try:
            conf = float(c[10])
            x, y, w, h = (int(v) for v in c[6:10])
        except ValueError:
            continue
        if conf < conf_min:
            continue
        grupos.setdefault((c[2], c[3], c[4]), []).append((x, y, w, h, c[11].strip()))
    lineas = []
    for palabras in grupos.values():
        x0 = min(p[0] for p in palabras)
        y0 = min(p[1] for p in palabras)
        x1 = max(p[0] + p[2] for p in palabras)
        y1 = max(p[1] + p[3] for p in palabras)
        lineas.append((" ".join(p[4] for p in palabras), (x0 + x1) // 2, (y0 + y1) // 2))
    return sorted(lineas, key=lambda l: (l[2], l[1]))


def como_texto(lineas: list[tuple[str, int, int]]) -> str:
    return "\n".join(f"{t} @{x},{y}" for t, x, y in lineas)


def leer(jpg: bytes, conf: dict) -> str | None:
    o = conf.get("ocr_remoto") or {}
    if not o.get("activo") or not o.get("ssh"):
        return None
    llave = str(Path(o.get("llave", "~/.ssh/id_ed25519")).expanduser())
    try:
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=3", "-o", "LogLevel=ERROR",
                            "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                            "-i", llave, o["ssh"], ORDEN],
                           input=jpg, capture_output=True, timeout=o.get("max_s", 6),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0 or not r.stdout:
        return None
    texto = como_texto(lineas_de_tsv(r.stdout.decode("utf-8", "replace")))
    return texto or None
