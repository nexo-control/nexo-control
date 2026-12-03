"""Paso 3 del instalador: instala con winget los programas que faltan, uno a uno y sin que el cliente haga nada.

Si winget no está o un programa no se puede instalar, se abre sola su página de descarga (punto 13 del pedido).
El estado se consulta desde la página cada poco (Instalador.estado()), así la ventana no se queda congelada.
"""
import shutil
import subprocess
import threading
import webbrowser

ORDEN = ("vscode", "python", "git", "node", "ffmpeg")
PAQUETES = {"vscode": "Microsoft.VisualStudioCode", "python": "Python.Python.3.12", "git": "Git.Git",
            "node": "OpenJS.NodeJS.LTS", "ffmpeg": "Gyan.FFmpeg"}
POR_USUARIO = {"vscode", "python", "ffmpeg"}  # se instalan sin pedir permiso de administrador
PAGINAS = {"vscode": "https://code.visualstudio.com/download", "python": "https://www.python.org/downloads/windows/",
           "git": "https://git-scm.com/download/win", "node": "https://nodejs.org/en/download",
           "ffmpeg": "https://www.gyan.dev/ffmpeg/builds/"}
# winget: «ya está instalado» y «no hay nada nuevo que instalar» también valen
YA_INSTALADO = (-1978335135, -1978335189, 0x8A150061, 0x8A15002B)
SIN_VENTANA = 0x08000000
ESPERA = 30 * 60  # un programa grande con internet lento


def orden_winget(cual: str) -> list:
    o = ["winget", "install", "--id", PAQUETES[cual], "-e", "--silent", "--accept-package-agreements",
         "--accept-source-agreements", "--disable-interactivity"]
    if cual in POR_USUARIO:
        o += ["--scope", "user"]
    return o


def _hay_winget() -> bool:
    return shutil.which("winget") is not None


def _ejecutar(orden, **kw):
    return subprocess.run(orden, capture_output=True, text=True, timeout=ESPERA, creationflags=SIN_VENTANA, **kw)


class Instalador:
    def __init__(self, ejecutar=_ejecutar, abrir=webbrowser.open, hay_winget=_hay_winget):
        self._ejecutar, self._abrir, self._hay_winget = ejecutar, abrir, hay_winget
        self._lista, self._estados, self._actual, self._terminado = [], {}, None, False
        self._candado = threading.Lock()

    def estado(self) -> dict:
        with self._candado:
            return {"lista": list(self._lista), "estados": dict(self._estados), "actual": self._actual,
                    "terminado": self._terminado}

    def _poner(self, cual, estado):
        with self._candado:
            self._estados[cual] = estado
            self._actual = cual if estado == "instalando" else None

    def instalar(self, faltan) -> None:
        lista = [c for c in ORDEN if c in faltan]
        with self._candado:
            self._lista, self._estados, self._terminado = lista, {c: "pendiente" for c in lista}, False
        winget = bool(lista) and self._hay_winget()
        for cual in lista:
            self._poner(cual, "instalando")
            bien = False
            if winget:
                o = orden_winget(cual)
                intentos = [o, o[:-2]] if cual in POR_USUARIO else [o]  # sin «solo para el usuario» si no se deja
                for orden in intentos:
                    try:
                        r = self._ejecutar(orden)
                        bien = r.returncode == 0 or r.returncode in YA_INSTALADO
                    except (OSError, subprocess.SubprocessError):
                        bien = False
                    if bien:
                        break
            if bien:
                self._poner(cual, "hecho")
            else:
                self._abrir(PAGINAS[cual])  # que lo descargue desde su página, ya abierta
                self._poner(cual, "pagina")
        with self._candado:
            self._terminado = True

    def en_segundo_plano(self, faltan) -> None:
        threading.Thread(target=self.instalar, args=(list(faltan),), daemon=True).start()


class Preparacion:
    """Paso 3 entero: primero la copia de seguridad (una sola vez) y después los programas que faltan."""

    def __init__(self, hacer_copia, instalador: Instalador | None = None):
        self._hacer_copia, self.instalador = hacer_copia, instalador or Instalador()
        self._copia, self.copia_hecha, self._empezada = "pendiente", None, False
        self._candado = threading.Lock()

    def estado(self) -> dict:
        p = self.instalador.estado()
        with self._candado:
            return {"copia": self._copia, "lista": p["lista"], "estados": p["estados"], "actual": p["actual"],
                    "terminado": self._empezada and self._copia not in ("pendiente", "haciendo") and p["terminado"]}

    def hacer(self, faltan) -> None:
        with self._candado:
            self._copia = "haciendo"
        try:
            self.copia_hecha = self._hacer_copia()
            estado = "hecha" if self.copia_hecha else "nada"
        except Exception:  # noqa: BLE001 — sin copia no se toca nada suyo; el cliente lo ve en pantalla
            estado = "fallo"
        with self._candado:
            self._copia = estado
        self.instalador.instalar(faltan)

    def empezar(self, faltan) -> None:
        with self._candado:
            if self._empezada:
                return
            self._empezada = True
        threading.Thread(target=self.hacer, args=(list(faltan),), daemon=True).start()
