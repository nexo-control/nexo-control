"""Túnel SSH inverso al VPS para que el móvil llegue a Nexo desde fuera de casa.

El VPS (Caddy, con HTTPS) pasa nexo.<dominio> a su 127.0.0.1:47401, que el túnel trae hasta el 47401 de este PC
(la aplicación del móvil, con llave). Solo se abre en la interfaz local del VPS: nada queda abierto en internet
salvo a través de Caddy. Si se corta, se vuelve a abrir a los 10 s.
"""
import logging
import os
import shutil
import subprocess
import threading
import time

ESPERA_REINTENTO = 10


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
        while True:
            try:
                p = subprocess.Popen(orden(cfg), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
                logging.info("Túnel del móvil abierto (pid %s)", p.pid)
                _, err = p.communicate()
                logging.warning("Túnel del móvil cerrado: %s", (err or b"").decode("utf-8", "replace").strip()[:300])
            except OSError:
                logging.exception("No se pudo abrir el túnel del móvil")
            time.sleep(ESPERA_REINTENTO)

    h = threading.Thread(target=bucle, daemon=True, name="tunel-movil")
    h.start()
    return h
