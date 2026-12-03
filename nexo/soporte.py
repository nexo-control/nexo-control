"""Lo que el programa manda al servidor de NexoControl (config «pro_servidor»):

- latido cada 5 minutos: número de instalación (al azar, sin datos personales), versión, sistema, idioma, clave de
  licencia y cuántas veces se ha usado cada cosa desde el último aviso. El servidor contesta si la licencia está pagada.
- los errores del programa (lo que va al registro como ERROR), sin rutas ni el nombre del usuario de Windows.
- los reportes del asistente del servicio técnico (nexo/asistente.py): tema, tipo, si se resolvió y un resumen.
  Las conversaciones no salen del PC.

Sin internet el programa sigue: se recuerda lo último que dijo el servidor y vale 7 días.
"""
import hashlib
import json
import logging
import os
import platform
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from .version import VERSION

CADA = 300                 # latido cada 5 minutos
GRACIA = 7 * 86400         # sin poder preguntar, la última respuesta vale una semana
MAX_ERRORES_DIA = 20
USOS = ("voz", "vscode", "ia", "movil", "pantalla", "manos")


def _pedir(metodo: str, url: str, datos: dict | None = None) -> dict:
    req = urllib.request.Request(url, method=metodo, data=json.dumps(datos).encode() if datos is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": f"NexoControl/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise OSError(f"El servidor ha contestado {e.code}") from None
    except ValueError:
        raise OSError("Respuesta no válida del servidor") from None


def id_instalacion(carpeta: Path) -> str:
    f = Path(carpeta) / "instalacion.json"
    try:
        i = json.loads(f.read_text(encoding="utf-8")).get("id", "")
        if re.fullmatch(r"[a-f0-9]{32}", i):
            return i
    except (OSError, ValueError, AttributeError):
        pass
    i = secrets.token_hex(16)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"id": i}), encoding="utf-8")
    return i


def sistema() -> str:
    if sys.platform == "win32":
        build = sys.getwindowsversion().build
        return f"Windows {'11' if build >= 22000 else platform.release()}"
    return f"{platform.system()} {platform.release()}"[:60]


def limpiar(texto: str) -> str:
    """Quita del texto la carpeta del usuario y su nombre de Windows (el dueño no necesita saberlo)."""
    casa = str(Path.home())
    usuario = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    for t in {casa, casa.replace("\\", "/"), casa.replace("\\", "\\\\")}:
        if t:
            texto = texto.replace(t, "~")
    if len(usuario) >= 3:
        texto = re.sub(re.escape(usuario), "usuario", texto, flags=re.IGNORECASE)
    return texto


class Soporte:
    def __init__(self, cfg: dict, carpeta: Path, pedir=_pedir, reloj=time.time):
        self.servidor = str(cfg.get("pro_servidor") or "").rstrip("/")
        self.cfg, self.pedir, self.reloj = cfg, pedir, reloj
        self.carpeta = Path(carpeta)
        self.id = id_instalacion(self.carpeta)
        self.usos = Counter()
        self.cerrojo = threading.Lock()
        self.errores_hoy, self.vistos, self.dia = 0, set(), ""
        self.estado = self._leer()
        self.pendientes = []  # reportes que no se pudieron mandar (sin internet): salen con el siguiente latido

    def _leer(self) -> dict:
        try:
            d = json.loads((self.carpeta / "soporte.json").read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _guardar(self) -> None:
        f = self.carpeta / "soporte.json"
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.estado), encoding="utf-8")
        os.replace(tmp, f)

    def contar(self, tipo: str) -> None:
        if tipo in USOS:
            with self.cerrojo:
                self.usos[tipo] += 1

    # --- latido ---------------------------------------------------------------------------------------------------
    def latido(self) -> dict:
        if not self.servidor:
            return {}
        with self.cerrojo:
            usos = dict(self.usos)
        clave = str(self.cfg.get("licencia") or "")
        if self.anonimos():
            datos = {"instalacion": self.id, "clave": clave, "version": VERSION,
                     "so": sistema(), "idioma": str(self.cfg.get("idioma") or ""), "usos": usos}
        elif clave:  # con los datos anónimos apagados, solo lo justo para comprobar la licencia de Pro
            datos, usos = {"instalacion": self.id, "clave": clave, "version": VERSION}, {}
        else:
            return {}
        try:
            r = self.pedir("POST", f"{self.servidor}/latido", datos)
        except OSError:
            return {}
        with self.cerrojo:
            self.usos.subtract(usos)
            self.usos = +self.usos  # quita los que han quedado a cero
        self.estado = {"licencia": str(r.get("licencia") or ""), "momento": self.reloj()}
        self._mandar_pendientes()
        try:
            self._guardar()
        except OSError:
            logging.warning("No se pudo guardar el estado del soporte")
        return r

    def anonimos(self) -> bool:
        """Estadísticas de uso, errores y reportes al servidor de NexoControl: se pueden apagar («datos_anonimos»)."""
        return self.cfg.get("datos_anonimos", True) is not False

    def licencia(self) -> str:
        """active / expired / none / limite, o «sin_comprobar» si nunca se ha podido preguntar o hace más de 7 días."""
        lic, cuando = self.estado.get("licencia"), float(self.estado.get("momento") or 0)
        if not lic or self.reloj() - cuando > GRACIA:
            return "sin_comprobar"
        return lic

    # --- errores --------------------------------------------------------------------------------------------------
    def error(self, texto: str) -> None:
        if not self.servidor or not self.anonimos():
            return
        texto = limpiar(str(texto or "").strip())[:8000]
        if not texto:
            return
        huella = hashlib.sha256(texto.encode()).hexdigest()
        with self.cerrojo:
            hoy = time.strftime("%Y-%m-%d", time.localtime(self.reloj()))
            if hoy != self.dia:
                self.dia, self.errores_hoy = hoy, 0
            if huella in self.vistos or self.errores_hoy >= MAX_ERRORES_DIA:
                return
            self.vistos.add(huella)
            self.errores_hoy += 1
        try:
            self.pedir("POST", f"{self.servidor}/error", {"instalacion": self.id, "version": VERSION, "texto": texto})
        except OSError:
            pass  # sin red o servidor caído: el error sigue en nexo.log

    # --- reportes del servicio técnico ----------------------------------------------------------------------------
    def reportar(self, caso: dict) -> None:
        """Un caso del asistente: {caso, tema, tipo, resuelto, resumen}. Sin internet, se guarda y sale después."""
        if not self.servidor or not self.anonimos():
            return
        datos = {"instalacion": self.id, "version": VERSION, "idioma": str(self.cfg.get("idioma") or ""), **caso}
        with self.cerrojo:
            self.pendientes = [p for p in self.pendientes if p.get("caso") != datos.get("caso")][-50:] + [datos]
        self._mandar_pendientes()

    def _mandar_pendientes(self) -> None:
        with self.cerrojo:
            lista, self.pendientes = self.pendientes, []
        for i, d in enumerate(lista):
            try:
                self.pedir("POST", f"{self.servidor}/reporte", d)
            except OSError:
                with self.cerrojo:
                    self.pendientes = lista[i:] + self.pendientes
                return


class ManejadorErrores(logging.Handler):
    """Manda al dueño lo que el programa apunta como ERROR (con su traza), en otro hilo para no frenar nada."""

    def __init__(self, soporte: Soporte, en_hilo: bool = True):
        super().__init__(level=logging.ERROR)
        self.soporte, self.en_hilo = soporte, en_hilo
        self.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            texto = self.format(record)
        except Exception:  # noqa: BLE001
            return
        if self.en_hilo:
            threading.Thread(target=self.soporte.error, args=(texto,), daemon=True, name="soporte-error").start()
        else:
            self.soporte.error(texto)
