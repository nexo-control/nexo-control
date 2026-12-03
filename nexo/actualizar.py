"""Actualizaciones firmadas de NexoControl.

La web publica «ultima.json» (versión, nombre del zip, su huella sha256, su tamaño y las notas) con una firma Ed25519 que
lo cubre todo. Solo se instala si la firma es de la llave de NexoControl (config «actualizaciones_clave»), la versión es
más nueva, la huella del zip coincide y cada fichero del zip cae dentro de las piezas del programa (nunca config.json,
datos/ ni .venv/). Antes de escribir se copia lo que cambia en datos/actualizaciones/antes-<versión>; si algo falla a
mitad, todo vuelve a como estaba. Lo publica el dueño con herramientas/publicar_version.py.
"""
import base64
import hashlib
import io
import json
import logging
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from .version import VERSION

# Lo que es del programa (lo mismo que lleva el instalador en programa.zip): una actualización no puede tocar nada más
PIEZAS = ("nexo/", "web/", "docs/asistente/", "herramientas/__init__.py", "herramientas/descargar_modelos.py",
          "herramientas/guardar_clave.py", "iniciar.pyw", "instalar.ps1", "desinstalar.ps1", "requirements.txt",
          "instrucciones.md", "nexo_cli.py", "LICENSE", "README.md")
FICHERO = re.compile(r"^nexocontrol-\d+(\.\d+){1,3}\.zip$")
MAX_ZIP = 60 * 1024 * 1024
CADA = 6 * 3600  # cada cuánto mira si hay versión nueva


def mas_nueva(a: str, b: str) -> bool:
    """¿La versión a es más nueva que b? Una versión rara nunca lo es."""
    try:
        return tuple(int(x) for x in a.split(".")) > tuple(int(x) for x in b.split("."))
    except (ValueError, AttributeError):
        return False


def _mensaje(anuncio: dict) -> bytes:
    return json.dumps({k: v for k, v in anuncio.items() if k != "firma"}, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def firmar(anuncio: dict, privada) -> str:
    """Firma del anuncio con la llave privada (Ed25519PrivateKey). Solo la usa el dueño al publicar."""
    return base64.b64encode(privada.sign(_mensaje(anuncio))).decode()


def firma_buena(anuncio: dict, publica_b64: str) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(publica_b64)).verify(
            base64.b64decode(anuncio.get("firma", "")), _mensaje(anuncio))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def nombre_seguro(nombre: str) -> bool:
    """Solo rutas relativas, sin «..», dentro de las piezas del programa."""
    if not nombre or "\\" in nombre or ":" in nombre or nombre.startswith("/"):
        return False
    p = PurePosixPath(nombre)
    if any(x in ("..", "") for x in p.parts):
        return False
    return any(nombre == x or (x.endswith("/") and nombre.startswith(x)) for x in PIEZAS)


def _bajar(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "NexoControl/" + VERSION})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(MAX_ZIP + 1)


class Actualizador:
    def __init__(self, cfg: dict, carpeta: Path, datos: Path, bajar=_bajar, version: str = VERSION,
                 instalar_requisitos=None):
        self.cfg, self.carpeta, self.datos = cfg, Path(carpeta), Path(datos)
        self._bajar, self.version = bajar, version
        self._instalar_requisitos = instalar_requisitos or self._pip
        self._candado = threading.Lock()
        self._ultimo: dict | None = None
        self._cuando = 0.0

    # ---- mirar ----
    def _anuncio(self) -> dict | None:
        """El anuncio de la web si está bien firmado; si no, nada."""
        url = self.cfg.get("actualizaciones_url", "")
        clave = self.cfg.get("actualizaciones_clave", "")
        if not url or not clave:
            return None
        try:
            a = json.loads(self._bajar(url))
        except (OSError, ValueError) as e:
            logging.info("actualizaciones: no se pudo mirar (%s)", e)
            return None
        if not isinstance(a, dict) or not firma_buena(a, clave):
            logging.warning("actualizaciones: anuncio sin firma buena, no se hace caso")
            return None
        if not FICHERO.match(str(a.get("fichero", ""))) or not re.fullmatch(r"[0-9a-f]{64}", str(a.get("sha256", ""))):
            return None
        return a

    def comprobar(self, forzar: bool = True) -> dict:
        if not forzar and self._ultimo is not None and time.time() - self._cuando < CADA:
            return self._ultimo
        a = self._anuncio()
        nueva = a["version"] if a and mas_nueva(str(a.get("version")), self.version) else None
        self._ultimo = {"version": self.version, "nueva": nueva, "notas": (a.get("notas") or {}) if nueva else {}}
        self._cuando = time.time()
        return self._ultimo

    # ---- instalar ----
    def _pip(self) -> bool:
        py = self.carpeta / ".venv" / "Scripts" / "python.exe"
        try:
            r = subprocess.run([str(py if py.exists() else sys.executable), "-m", "pip", "install", "--quiet", "-r",
                                str(self.carpeta / "requirements.txt")], cwd=self.carpeta, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1200,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def instalar(self) -> dict:
        with self._candado:
            return self._instalar()

    def _instalar(self) -> dict:
        a = self._anuncio()
        if not a:
            return {"error": "sin_firma"}
        if not mas_nueva(str(a["version"]), self.version):
            return {"error": "sin_novedad"}
        base = self.cfg["actualizaciones_url"].rsplit("/", 1)[0]
        try:
            datos = self._bajar(f"{base}/{a['fichero']}")
        except OSError:
            return {"error": "sin_conexion"}
        if len(datos) > MAX_ZIP or len(datos) != a.get("tamano", len(datos)) or hashlib.sha256(datos).hexdigest() != a["sha256"]:
            return {"error": "huella"}
        try:
            z = zipfile.ZipFile(io.BytesIO(datos))
            nombres = [i.filename for i in z.infolist() if not i.is_dir()]
        except zipfile.BadZipFile:
            return {"error": "zip"}
        if not nombres or not all(nombre_seguro(n) for n in nombres):
            return {"error": "zip"}

        copia = self.datos / "actualizaciones" / f"antes-{self.version}"
        if copia.exists():
            shutil.rmtree(copia, ignore_errors=True)
        nuevos, copiados = [], []
        req_antes = self._leer("requirements.txt")
        try:
            for n in nombres:
                destino = self.carpeta / n
                if destino.exists():
                    (copia / n).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(destino, copia / n)
                    copiados.append(n)
                else:
                    nuevos.append(n)
            for n in nombres:
                destino = self.carpeta / n
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(z.read(n))
            if self._leer("requirements.txt") != req_antes and not self._instalar_requisitos():
                raise RuntimeError("requisitos")
        except (OSError, RuntimeError, KeyError) as e:
            logging.error("actualizaciones: falló al instalar %s (%s); vuelvo a como estaba", a["version"], e)
            self._deshacer(copia, copiados, nuevos)
            return {"error": "instalar"}
        logging.info("actualizaciones: instalada la %s (copia en %s)", a["version"], copia)
        self._ultimo = None
        return {"ok": True, "version": a["version"], "reiniciar": True}

    def _leer(self, nombre: str) -> bytes | None:
        p = self.carpeta / nombre
        return p.read_bytes() if p.exists() else None

    def _deshacer(self, copia: Path, copiados: list, nuevos: list) -> None:
        for n in copiados:
            try:
                shutil.copy2(copia / n, self.carpeta / n)
            except OSError:
                logging.exception("actualizaciones: no pude devolver %s", n)
        for n in nuevos:
            (self.carpeta / n).unlink(missing_ok=True)


def reiniciar(espera: float = 2.0) -> None:
    """Arranca otro Nexo igual que este dentro de unos segundos (cuando este ya ha soltado los puertos) y se va."""
    orden = [sys.executable, *getattr(sys, "orig_argv", sys.argv)[1:]]
    codigo = f"import time,subprocess;time.sleep(4);subprocess.Popen({orden!r})"
    subprocess.Popen([sys.executable, "-c", codigo], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0)
                     | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0), close_fds=True)
    threading.Timer(espera, lambda: __import__("os")._exit(0)).start()
