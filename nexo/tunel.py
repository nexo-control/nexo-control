"""Túnel SSH inverso al VPS para que el móvil llegue a Nexo desde fuera de casa.

El VPS (Caddy, con HTTPS) pasa nexo.<dominio> a su 127.0.0.1:47401, que el túnel trae hasta el 47401 de este PC
(la aplicación del móvil, con llave). Solo se abre en la interfaz local del VPS: nada queda abierto en internet
salvo a través de Caddy. Si se corta, se vuelve a abrir a los 10 s; si falla seguido, espera cada vez más (hasta 5 min).
Antes de abrirlo se cierran los túneles viejos de este PC (de un Nexo anterior) que aún ocupan el puerto del VPS.
"""
import json
import logging
import os
import shutil
import subprocess
import threading
import time

ESPERA_REINTENTO = 10
ESPERA_MAXIMA = 300
VIVO_MINIMO = 60  # si el túnel duró más que esto, no cuenta como fallo seguido


def espera(fallos: int) -> int:
    """Segundos antes de reintentar: 10 s las primeras veces, luego el doble cada vez, como mucho 5 min."""
    return min(ESPERA_MAXIMA, ESPERA_REINTENTO * 2 ** max(0, fallos - 1))


def huerfanos(procesos: list, reenvio: str, propio: int | None = None) -> list:
    """De (pid, nombre, orden) los ssh que llevan nuestro mismo reenvío -R y no son el túnel actual."""
    return [pid for pid, nombre, cmd in procesos
            if pid != propio and str(nombre).lower().startswith("ssh") and f"-R {reenvio}" in (cmd or "")]


def _procesos_ssh() -> list:
    ps = ("@(Get-CimInstance Win32_Process -Filter \"Name='ssh.exe'\" | "
          "Select-Object ProcessId, Name, CommandLine) | ConvertTo-Json -Compress")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        datos = json.loads(r.stdout or "[]")
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return []
    datos = [datos] if isinstance(datos, dict) else datos
    return [(d.get("ProcessId"), d.get("Name") or "", d.get("CommandLine") or "") for d in datos or []]


def cerrar_huerfanos(cfg: dict) -> int:
    o = orden(cfg)
    pids = huerfanos(_procesos_ssh(), o[o.index("-R") + 1])
    for pid in pids:
        try:  # sin tubos y con tiempo máximo (ver cerebro._matar)
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        except (subprocess.TimeoutExpired, OSError):
            logging.warning("taskkill no ha contestado con el túnel viejo %s", pid)
    if pids:
        logging.info("Túnel del móvil: cerrados %d túneles viejos que ocupaban el puerto", len(pids))
    return len(pids)


def orden(cfg: dict) -> list:
    m = cfg["movil"]
    windows = r"C:\Windows\System32\OpenSSH\ssh.exe"  # el de Windows: no depende de Git
    ssh = windows if os.path.exists(windows) else (shutil.which("ssh") or "ssh")
    p = m["puerto"]
    return [ssh, "-N", "-T",
            "-R", f"127.0.0.1:{m.get('puerto_vps') or p}:127.0.0.1:{p}",  # otro PC: otro puerto en el VPS
            "-i", m["llave_ssh"],
            "-o", "BatchMode=yes", "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3",
            "-o", "StrictHostKeyChecking=accept-new",
            f"{m['usuario_vps']}@{m['vps']}"]


def enlace(cfg: dict, llave: str) -> str | None:
    m = cfg["movil"]
    if not m.get("activo"):
        return None
    return f"https://{m['dominio']}/entrar?llave={llave}"


def mantener(cfg: dict) -> threading.Thread:
    """Abre el túnel en segundo plano y lo reabre si se corta, mientras viva Nexo."""
    def bucle():
        fallos = 0
        cerrar_huerfanos(cfg)
        while True:
            inicio = time.monotonic()
            try:
                p = subprocess.Popen(orden(cfg), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
                logging.info("Túnel del móvil abierto (pid %s)", p.pid)
                _, err = p.communicate()
                texto = (err or b"").decode("utf-8", "replace").strip()
                fallos = 0 if time.monotonic() - inicio > VIVO_MINIMO else fallos + 1
                if fallos <= 3 or fallos % 20 == 0:  # sin llenar el registro si el fallo sigue
                    logging.warning("Túnel del móvil cerrado (fallo %d seguido): %s", fallos, texto[:300])
                if "forwarding failed" in texto:
                    cerrar_huerfanos(cfg)
            except OSError:
                fallos += 1
                logging.exception("No se pudo abrir el túnel del móvil")
            time.sleep(espera(fallos))

    h = threading.Thread(target=bucle, daemon=True, name="tunel-movil")
    h.start()
    return h
