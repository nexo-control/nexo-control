"""Paso 5 del instalador: el programa NexoControl, que es lo que deja a Nexo manejar el ordenador.

1. Copia los ficheros del programa (programa.zip, metido en el .exe al construirlo) a %LOCALAPPDATA%\\Programs\\NexoControl.
   Lo que ya tuviera el cliente ahí (datos/, config.json, .venv) se queda: solo se ponen encima los ficheros del programa.
2. Ejecuta instalar.ps1 escondido, en su idioma (-NoLaunch -NoLogin: Claude ya quedó listo en el paso 4) y sigue sus
   marcas @@paquetes, @@voz, @@accesos y @@terminado para enseñar en qué va.
3. Deja Nexo en marcha, escondido junto al reloj (iniciar.pyw --oculto).
"""
import os
import json
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
FASES = ("copiar", "paquetes", "voz", "accesos", "arranque")
SIN_VENTANA = 0x08000000


def destino_por_defecto() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / "NexoControl"


def _leer_lineas(orden, al_leer) -> int:
    p = subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         creationflags=SIN_VENTANA, encoding="utf-8", errors="replace")
    for linea in p.stdout:
        al_leer(linea.rstrip())
    return p.wait()


def _lanzar(orden):
    subprocess.Popen(orden, cwd=str(Path(orden[1]).parent), creationflags=SIN_VENTANA, close_fds=True)


class PasoControl:
    def __init__(self, destino=None, zip_programa=None, idioma="en", leer_lineas=_leer_lineas, lanzar=_lanzar,
                 datos_anonimos: bool = True):
        self.datos_anonimos = bool(datos_anonimos)
        self.destino = Path(destino or destino_por_defecto())
        self._zip = Path(zip_programa or BASE / "programa.zip")
        self.idioma, self._leer_lineas, self._lanzar = idioma, leer_lineas, lanzar
        self._fases, self._error, self._terminado, self._corriendo = {f: "pendiente" for f in FASES}, "", False, False
        self._al_cambiar = lambda: None
        self._candado = threading.Lock()

    def estado(self) -> dict:
        with self._candado:
            return {"fases": dict(self._fases), "error": self._error, "terminado": self._terminado,
                    "carpeta": str(self.destino)}

    def _poner(self, fase, estado):
        with self._candado:
            self._fases[fase] = estado
        self._al_cambiar()

    def _copiar(self) -> None:
        raiz = self.destino.resolve()
        raiz.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(self._zip) as z:
            for nombre in z.namelist():
                ruta = (raiz / nombre).resolve()
                if raiz != ruta and raiz not in ruta.parents:
                    raise ValueError(f"ruta fuera de la carpeta: {nombre}")
            z.extractall(raiz)

    def hacer(self) -> None:
        with self._candado:
            self._fases, self._error, self._terminado = {f: "pendiente" for f in FASES}, "", False
        try:
            self._poner("copiar", "instalando")
            self._copiar()
            (self.destino / "privacidad.json").write_text(json.dumps({"datos_anonimos": self.datos_anonimos}), encoding="utf-8")
            self._poner("copiar", "hecho")
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            self._fin("copiar", str(e))
            return
        actual = ["paquetes"]  # Python, ffmpeg y Claude ya están (pasos 3 y 4): el primer trozo largo son los paquetes
        self._poner("paquetes", "instalando")
        ultima_error = []

        def al_leer(linea: str):
            if linea.startswith("@@"):
                nueva = linea[2:].strip()
                if nueva in ("voz", "accesos", "terminado") and actual[0] != nueva:
                    self._poner(actual[0], "hecho")
                    actual[0] = nueva
                    if nueva != "terminado":
                        self._poner(nueva, "instalando")
            elif "ERROR" in linea or "ERRO " in linea:
                ultima_error.append(linea.split("  ", 2)[-1].strip())

        orden = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                 f"[Console]::OutputEncoding = [Text.Encoding]::UTF8; & '{self.destino / 'instalar.ps1'}'",
                 "-Language", self.idioma, "-NoLaunch", "-NoLogin"]
        try:
            codigo = self._leer_lineas(orden, al_leer)
        except OSError as e:
            codigo, ultima_error = 1, [str(e)]
        if codigo != 0 or actual[0] != "terminado":
            self._fin(actual[0] if actual[0] != "terminado" else "accesos", (ultima_error or ["instalar.log"])[-1])
            return
        self._poner("arranque", "instalando")
        try:
            self._lanzar([str(self.destino / ".venv" / "Scripts" / "pythonw.exe"), str(self.destino / "iniciar.pyw"), "--oculto"])
            self._poner("arranque", "hecho")
        except OSError as e:
            self._fin("arranque", str(e))
            return
        with self._candado:
            self._terminado = True
        self._al_cambiar()

    def _fin(self, fase, error):
        with self._candado:
            self._fases[fase], self._error, self._terminado = "fallo", error or "?", True
        self._al_cambiar()

    def empezar(self) -> None:
        with self._candado:
            if self._corriendo:
                return
            self._corriendo = True

        def correr():
            try:
                self.hacer()
            finally:
                with self._candado:
                    self._corriendo = False
        threading.Thread(target=correr, daemon=True).start()
