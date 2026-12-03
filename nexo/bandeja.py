"""Nexo en los iconos ocultos de la barra de tareas (la flechita de abajo a la derecha).

Nexo arranca sin abrir ninguna ventana: solo deja este icono. La pantalla del PC se abre al pulsar «Abrir Nexo»
(o con doble clic en el icono). VS Code puede quedarse escondido: sigue funcionando y Nexo le escribe igual, pero no
se ve hasta que se pulsa «Mostrar VS Code».
"""
import logging
import os
import subprocess
import threading
import time
import webbrowser
from pathlib import Path

from . import ventanas

TEXTOS = {
    "es": {"abrir": "Abrir Nexo", "mostrar": "Mostrar VS Code", "esconder": "Esconder VS Code", "salir": "Salir de Nexo",
           "titulo": "Nexo (trabajando)"},
    "en": {"abrir": "Open Nexo", "mostrar": "Show VS Code", "esconder": "Hide VS Code", "salir": "Quit Nexo",
           "titulo": "Nexo (running)"},
    "pt": {"abrir": "Abrir o Nexo", "mostrar": "Mostrar o VS Code", "esconder": "Esconder o VS Code", "salir": "Sair do Nexo",
           "titulo": "Nexo (trabalhando)"},
}


def chrome() -> str | None:
    """Ruta de Chrome (o Edge) para abrir la pantalla como una app, sin barras del navegador."""
    for base in (os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", ""), os.environ.get("LOCALAPPDATA", "")):
        for rel in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
            p = Path(base) / rel
            if base and p.is_file():
                return str(p)
    return None


# La pantalla va en un Chrome aparte (su propio perfil y proceso) para que estas opciones valgan aunque el Chrome normal
# esté abierto: tapada por VS Code o minimizada sigue viva, avisa de que está abierta (y el Lector se calla) y puede hablar.
SIN_FRENOS = ("--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
              "--disable-background-timer-throttling", "--autoplay-policy=no-user-gesture-required",
              "--no-first-run", "--no-default-browser-check")


def abrir_pantalla(puerto: int, perfil: Path | None = None, ruta: str = "/") -> None:
    """ruta «/#vincular»: la pantalla se abre con el código QR para enlazar el móvil ya a la vista."""
    url = f"http://127.0.0.1:{puerto}{ruta}"
    navegador = chrome()
    if navegador:
        if perfil is None:
            from . import config
            perfil = config.DATOS / "chrome-pantalla"
        subprocess.Popen([navegador, f"--app={url}", "--start-maximized", f"--user-data-dir={perfil}", *SIN_FRENOS],
                         close_fds=True)
    else:
        webbrowser.open(url)


def code_exe() -> str | None:
    p = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "Code.exe"
    if p.is_file():
        return str(p)
    for base in (os.environ.get("PROGRAMFILES", ""),):
        q = Path(base) / "Microsoft VS Code" / "Code.exe"
        if base and q.is_file():
            return str(q)
    return None


def ventanas_vscode() -> list:
    return [v for v in ventanas.listar() if v["proceso"].lower() == "code.exe" and v["titulo"].endswith("Visual Studio Code")]


def esconder_vscode() -> int:
    n = 0
    for v in ventanas_vscode():
        if not v["escondida"]:
            ventanas.esconder(v["hwnd"]); n += 1
    return n


def mostrar_vscode() -> int:
    n = 0
    for v in ventanas_vscode():
        if v["escondida"]:
            ventanas.mostrar(v["hwnd"]); n += 1
    return n


def vscode_escondido(espera: float = 90) -> None:
    """Al arrancar el ordenador: abre VS Code (si no lo está) y lo esconde en cuanto sale su ventana."""
    if ventanas_vscode():
        return  # ya estaba abierto (Nexo se ha reiniciado): no se toca
    exe = code_exe()
    if not exe:
        logging.warning("No encuentro VS Code para abrirlo escondido")
        return
    subprocess.Popen([exe], close_fds=True)
    fin = time.time() + espera
    while time.time() < fin:
        time.sleep(1)
        if ventanas_vscode():
            time.sleep(4)  # que termine de colocarse; si no, se vuelve a poner delante
            esconder_vscode()
            logging.info("VS Code abierto y escondido en los iconos ocultos")
            return
    logging.warning("VS Code no apareció en %s s", espera)


def menu_textos(idioma: str = "es") -> dict:
    return TEXTOS.get(idioma, TEXTOS["en"])


def poner_icono(puerto: int, icono_png: Path, idioma: str = "es", al_salir=None) -> None:
    """Pone el icono en un hilo aparte (no bloquea a Nexo)."""
    try:
        import pystray
        from PIL import Image
    except ImportError:
        logging.warning("Sin pystray: Nexo funciona, pero sin icono en los iconos ocultos")
        return
    t = menu_textos(idioma)

    def salir(icono, _):
        icono.stop()
        if al_salir:
            al_salir()
        os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem(t["abrir"], lambda *_: abrir_pantalla(puerto), default=True),
        pystray.MenuItem(t["mostrar"], lambda *_: mostrar_vscode()),
        pystray.MenuItem(t["esconder"], lambda *_: esconder_vscode()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(t["salir"], salir),
    )
    imagen = Image.open(icono_png).convert("RGBA").resize((64, 64))
    icono = pystray.Icon("nexo", imagen, t["titulo"], menu)
    threading.Thread(target=icono.run, daemon=True, name="bandeja").start()
