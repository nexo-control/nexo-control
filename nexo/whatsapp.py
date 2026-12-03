"""WhatsApp de escritorio en un paso: abre el chat con su enlace interno (whatsapp://send), con el texto ya escrito,
pulsa Intro y comprueba con la vista rápida que se mandó. Sin capturas lentas ni esperas fijas.

Solo para números (o «yo», el chat con uno mismo). Para un contacto por su nombre, Nexo lo busca a mano.
"""
import json
import re
import time
import urllib.parse
from pathlib import Path

PERFIL = Path.home() / ".jarvis" / "perfil.json"


def enlace(numero: str, texto: str = "") -> str:
    e = "whatsapp://send?phone=" + re.sub(r"\D", "", numero)
    return e + ("&text=" + urllib.parse.quote(texto, safe="") if texto else "")


def numero(destino: str, perfil: Path = PERFIL) -> str | None:
    """«yo» → el número del dueño (perfil.json); un número con o sin + y espacios → solo cifras; un nombre → None."""
    if destino.strip().lower() in ("yo", "mi", "me", "propio", "self"):
        try:
            d = json.loads(Path(perfil).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        destino = d.get("telefono_internacional") or d.get("telefono") or ""
    cifras = re.sub(r"\D", "", destino)
    return cifras if len(cifras) >= 8 and not re.search(r"[A-Za-zÀ-ÿ]", destino) else None


def enviar(texto: str, destino: str = "yo") -> dict:
    import os

    import keyboard

    from . import ventanas, vista
    from .vscode import _portapapeles
    n = numero(destino)
    if not n:
        return {"error": "Para un contacto por su nombre: abre WhatsApp, búscalo y escribe con la vista rápida."}
    delante = ventanas.user32.GetForegroundWindow()  # al acabar se vuelve a lo que la persona estaba usando
    antes = vista.miniatura()
    os.startfile(enlace(n))  # abre WhatsApp en ese chat (el texto se pega después: así no se suma a un borrador)
    fin = time.time() + 10
    v = None
    while time.time() < fin:
        lista = ventanas.listar()
        if any(x["proceso"].lower() == "openwith.exe" for x in lista):
            return {"error": "Windows pregunta con qué programa abrir WhatsApp: elige el que uses y marca «Usar siempre»."}
        v = next((x for x in lista if x["proceso"].lower().startswith("whatsapp")), None)
        if v:
            break
        time.sleep(0.2)
    if not v:
        return {"error": "WhatsApp no se abrió."}
    ventanas._primer_plano(v["hwnd"])
    ya_delante = delante == v["hwnd"]
    vista.esperar_cambio(antes, maximo=0.8 if ya_delante else 2)  # chat ya a la vista: no hay nada que esperar
    base = vista.miniatura()
    anterior = _portapapeles()
    try:
        _portapapeles(texto)
        keyboard.send("ctrl+a")  # la caja de escribir tiene el foco: se sustituye cualquier borrador
        keyboard.send("ctrl+v")
        time.sleep(0.25)
        keyboard.send("enter")
        time.sleep(0.15)
    finally:
        if anterior is not None:
            _portapapeles(anterior)
    r = vista.esperar_cambio(base, maximo=2)  # el mensaje aparece en el chat
    resultado = {"hecho": f"mensaje enviado a {destino}", "segundos_espera": r["segundos"], **vista.mirar()}
    if delante and delante != v["hwnd"]:
        ventanas._primer_plano(delante)
    return resultado

def _portapapeles_archivo(ruta: str) -> bool:
    """Pone un archivo en el portapapeles (como «Copiar» en el Explorador) para pegarlo en WhatsApp como adjunto."""
    import subprocess
    orden = ("Add-Type -AssemblyName System.Windows.Forms; $c = New-Object System.Collections.Specialized.StringCollection; "
             "$c.Add($env:NEXO_ARCHIVO) | Out-Null; [System.Windows.Forms.Clipboard]::SetFileDropList($c)")
    import os
    r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", orden], capture_output=True, timeout=20,
                       env={**os.environ, "NEXO_ARCHIVO": str(Path(ruta).resolve())})
    return r.returncode == 0


def enviar_archivo(ruta: str, destino: str = "yo", pie: str = "") -> dict:
    """Manda una foto o un PDF como archivo (no como enlace): abre el chat, pega el archivo y pulsa Intro."""
    import os

    import keyboard

    from . import ventanas, vista
    if not Path(ruta).is_file():
        return {"error": "no encuentro el archivo"}
    n = numero(destino)
    if not n:
        return {"error": "Para un contacto por su nombre: abre WhatsApp, búscalo y adjúntalo a mano."}
    delante = ventanas.user32.GetForegroundWindow()
    antes = vista.miniatura()
    os.startfile(enlace(n))
    fin = time.time() + 10
    v = None
    while time.time() < fin:
        v = next((x for x in ventanas.listar() if x["proceso"].lower().startswith("whatsapp")), None)
        if v:
            break
        time.sleep(0.2)
    if not v:
        return {"error": "WhatsApp no se abrió."}
    ventanas._primer_plano(v["hwnd"])
    vista.esperar_cambio(antes, maximo=0.8 if delante == v["hwnd"] else 2)
    if not _portapapeles_archivo(ruta):
        return {"error": "no pude copiar el archivo"}
    base = vista.miniatura()
    keyboard.send("ctrl+v")
    vista.esperar_cambio(base, maximo=3)  # sale la vista previa del adjunto
    time.sleep(0.6)
    if pie:
        keyboard.write(pie[:200], delay=0.002)
        time.sleep(0.2)
    base = vista.miniatura()
    keyboard.send("enter")
    r = vista.esperar_cambio(base, maximo=4)
    if delante and delante != v["hwnd"]:
        ventanas._primer_plano(delante)
    return {"hecho": f"archivo enviado a {destino}", "segundos_espera": r["segundos"]}
