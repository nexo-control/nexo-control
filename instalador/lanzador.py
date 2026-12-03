"""Instalador de NexoControl: una ventana grande sin marcos de Windows (diseño propio en pagina/), con la foto de cada
paso, su texto y la voz de Nexo en el idioma del cliente. Se empaqueta en un .exe con el logo (construir.py).

Lo que la página no puede hacer sola (cerrar, minimizar, saber el idioma de Windows y, en los pasos siguientes,
analizar e instalar) lo hace la clase Api, que la página llama con window.pywebview.api.
"""
import ctypes
import os
import subprocess
import sys
import threading
from pathlib import Path

import webview

import analisis
import copia
import control
import cuenta
import habilidades
import complementos
import programas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # nexo/ (datos, secretos y altas los comparte el programa)
from nexo import altas, perfil, secreto  # noqa: E402

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
PAGINA = BASE / "pagina" / "index.html"
IDIOMAS = {0x0A: "es", 0x16: "pt", 0x09: "en"}  # idioma principal de Windows → el del instalador


def idioma_windows() -> str:
    try:
        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
    except (AttributeError, OSError):
        return "en"
    return IDIOMAS.get(lcid & 0x3FF, "en")


class Api:
    def __init__(self):
        self._ventana = None
        self._resultados = {}  # lo que encontró el análisis, para los pasos siguientes
        self._preparacion = programas.Preparacion(hacer_copia=copia.hacer)
        self._claude = cuenta.PasoClaude()
        self._control = None
        self._cerebro = None
        self._herramientas = complementos.PasoHerramientas()
        self._restablecer = {"estado": "nada"}

    def comprobaciones(self) -> list:
        return list(analisis.COMPROBACIONES)

    def comprobar(self, cual: str) -> dict:
        r = analisis.comprobar(cual)
        self._resultados[cual] = r
        return r

    def resumen(self) -> dict:
        return analisis.resumen(list(self._resultados.values()))

    # ---- paso 3: copia de seguridad y programas ----
    def preparar(self) -> dict:
        self._preparacion.empezar(self.resumen()["instalar"])
        return self._preparacion.estado()

    def estado_preparar(self) -> dict:
        return self._preparacion.estado()

    # ---- paso 4: Claude ----
    def claude_empezar(self) -> dict:
        self._claude.empezar()
        return self._claude.estado()

    def claude_estado(self) -> dict:
        e = self._claude.estado()
        if e["extension"] in ("hecho", "pagina") and not e["listo"]:
            e = self._claude.comprobar()  # mira si el cliente ya ha entrado en la página de Claude
        return e

    def claude_entrar(self) -> None:
        self._claude.entrar(otra_vez=True)

    def claude_mejorar(self) -> None:
        self._claude.mejorar_plan()

    # ---- paso 5: el programa NexoControl ----
    PRIVACIDAD = {"en": "https://getnexocontrol.com/privacy.html", "es": "https://getnexocontrol.com/es/privacy.html",
                  "pt": "https://getnexocontrol.com/pt/privacy.html"}

    def abrir_privacidad(self, idioma: str) -> bool:
        import webbrowser
        return bool(webbrowser.open(self.PRIVACIDAD.get(idioma, self.PRIVACIDAD["en"])))

    def control_empezar(self, idioma: str, datos_anonimos: bool = True) -> dict:
        if self._control is None:
            self._control = control.PasoControl(idioma=idioma if idioma in ("es", "en", "pt") else "en",
                                                datos_anonimos=datos_anonimos is not False)
        e = self._control.estado()
        if not (e["terminado"] and not e["error"]):
            self._control.empezar()  # si ya está corriendo no hace nada; si falló, vuelve a intentarlo
        return self._control.estado()

    def control_estado(self) -> dict:
        return self._control.estado() if self._control else {}

    # ---- paso 6: el cerebro de Claude ----
    def cerebro_plan(self, idioma: str) -> dict:
        idioma = idioma if idioma in ("es", "en", "pt") else "en"
        if self._cerebro is None:
            self._cerebro = habilidades.Cerebro(idioma=idioma)
        self._cerebro.idioma = idioma
        cat = self._cerebro.catalogo()
        def en(textos):  # en su idioma; si faltara, en inglés o en el que haya
            return textos.get(idioma) or textos.get("en") or next(iter(textos.values()), "")
        return {"plan": self._cerebro.plan(), "grupos": {g: en(n) for g, n in cat["grupos"].items()},
                "habilidades": [{"id": h["id"], "grupo": h["grupo"], "para": en(h["para"])} for h in cat["habilidades"]],
                "copia": bool(self._preparacion.copia_hecha)}

    def cerebro_instalar(self, elegidas: list, normas: bool) -> dict:
        self._cerebro.empezar(list(elegidas), bool(normas))
        return self._cerebro.estado()

    def cerebro_estado(self) -> dict:
        return self._cerebro.estado() if self._cerebro else {}

    # ---- paso 7: datos del cliente (cifrados con su cuenta de Windows; ninguna tarjeta) ----
    def datos_leer(self) -> dict:
        return perfil.leer()

    def datos_guardar(self, datos: dict) -> dict:
        return {"guardados": len(perfil.guardar(datos or {}))}

    # ---- paso 8: altas en las IA gratis (las hace Nexo solo cuando ya funciona) ----
    def altas_catalogo(self, idioma: str) -> dict:
        e = altas.estado()
        try:
            con_clave = secreto.hay("gmail")
        except OSError:
            con_clave = False
        return {"servicios": altas.catalogo(idioma), "correo": e["correo"] or perfil.leer().get("correo", ""),
                "hechas": e["hechas"], "con_clave": con_clave, "proveedor": e.get("proveedor", "")}

    ENTRAR = {"google": "https://accounts.google.com/", "microsoft": "https://login.live.com/"}

    def altas_entrar(self, proveedor: str) -> bool:
        """«Continuar con Google / Microsoft»: abre su página de entrar en el navegador del cliente (el mismo que usará
        Nexo para las altas). Si ya estaba dentro, no tiene que hacer nada. Aquí no se escribe ni se guarda contraseña."""
        url = self.ENTRAR.get(proveedor)
        if not url:
            return False
        import webbrowser
        return bool(webbrowser.open(url))

    def altas_guardar(self, ids: list, proveedor: str = "google", correo: str = "") -> dict:
        d = altas.apuntar(list(ids or []), str(correo or perfil.leer().get("correo", "")), proveedor=str(proveedor))
        return {"pendientes": len(d["pendientes"])}

    # ---- paso 9: herramientas de Claude (complementos y MCP) ----
    def herramientas_catalogo(self, idioma: str) -> list:
        return complementos.catalogo(idioma)

    def herramientas_instalar(self, ids: list) -> dict:
        self._herramientas.empezar(list(ids or []))
        return self._herramientas.estado()

    def herramientas_estado(self) -> dict:
        return self._herramientas.estado()

    # ---- paso 10: abrir Nexo y cerrar el instalador ----
    def abrir_nexo(self) -> bool:
        destino = Path(getattr(self._control, "destino", None) or
                       Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / "NexoControl")
        pythonw = destino / ".venv" / "Scripts" / "pythonw.exe"
        if not pythonw.is_file():
            return False
        subprocess.Popen([str(pythonw), "-c", "from nexo import bandeja; bandeja.abrir_pantalla(47400, ruta='/#vincular')"], cwd=str(destino),
                         creationflags=0x08000000, close_fds=True)
        return True

    # ---- «Dejarlo como estaba» (punto 14): vuelve a la copia de seguridad ----
    def restablecer_hay(self) -> str:
        h = copia.ultima()
        return h["momento"] if h else ""

    def restablecer(self) -> dict:
        h = copia.ultima()
        if not h or self._restablecer["estado"] == "haciendo":
            return dict(self._restablecer)
        self._restablecer = {"estado": "haciendo"}

        def correr():
            try:
                copia.restaurar(copia.carpeta_copias() / h["momento"])
                self._restablecer = {"estado": "hecho"}
            except Exception:  # noqa: BLE001 - se le dice que no se pudo
                self._restablecer = {"estado": "fallo"}
        threading.Thread(target=correr, daemon=True).start()
        return dict(self._restablecer)

    def restablecer_estado(self) -> dict:
        return dict(self._restablecer)

    def idioma(self) -> str:
        return idioma_windows()

    def minimizar(self) -> None:
        self._ventana.minimize()

    def cerrar(self) -> None:
        self._ventana.destroy()


def medidas(ancho_pantalla: int, alto_pantalla: int, barra: int = 48) -> tuple:
    """Tamaño y posición de la ventana: como mucho 1280x780, sin pasar del 92 % de la pantalla (ya con la escala de
    Windows aplicada) ni tapar la barra de tareas; siempre centrada."""
    alto_util = max(alto_pantalla - barra, 400)
    w = int(min(1280, ancho_pantalla * 0.92))
    h = int(min(780, alto_util * 0.94, w * 0.62))
    return w, h, (ancho_pantalla - w) // 2, max((alto_util - h) // 2, 0)


def main() -> None:
    api = Api()
    try:
        p = webview.screens[0]
        w, h, x, y = medidas(p.width, p.height)
    except (IndexError, AttributeError):
        w, h, x, y = 1180, 640, None, None
    ventana = webview.create_window("NexoControl", str(PAGINA), js_api=api, width=w, height=h, x=x, y=y,
                                    frameless=True, easy_drag=False, resizable=False, background_color="#06141B")
    api._ventana = ventana
    webview.start(http_server=True, private_mode=False)


if __name__ == "__main__":
    main()
