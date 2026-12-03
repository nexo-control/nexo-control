"""Acceso directo de Nexo.

    pythonw iniciar.pyw          arranca Nexo (si no está ya) y abre su ventana
    pythonw iniciar.pyw --oculto arranca Nexo sin abrir ventana (lo usa el acceso de Inicio de Windows)
    pythonw iniciar.pyw --apagar apaga Nexo (servidor y cerebro)
"""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

from nexo import config  # noqa: E402

SIN_VENTANA = subprocess.CREATE_NO_WINDOW


def responde(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=1):
            return True
    except OSError:
        return False


def navegador() -> str | None:
    candidatos = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    return next((c for c in candidatos if os.path.exists(c)), None)


def orden_apagar(carpeta: Path) -> str:
    """Solo los procesos de Python del entorno de ESTA carpeta: si en el PC hay otro Nexo, no se toca."""
    venv = str(Path(carpeta) / ".venv").replace("'", "''")
    return ("Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'pythonw.exe' -or $_.Name -eq 'python.exe')"
            f" -and $_.ExecutablePath -like '{venv}\\*' }} | ForEach-Object {{ taskkill /T /F /PID $_.ProcessId }}")


def apagar() -> None:
    subprocess.run(["powershell", "-NoProfile", "-Command", orden_apagar(CARPETA)], creationflags=SIN_VENTANA)


def main() -> None:
    cfg = config.cargar()
    url = f"http://127.0.0.1:{cfg['puerto']}/"
    if "--apagar" in sys.argv:
        apagar()
        return
    if not responde(url):
        pythonw = CARPETA / ".venv" / "Scripts" / "pythonw.exe"
        subprocess.Popen([str(pythonw), "-m", "nexo"], cwd=str(CARPETA), creationflags=SIN_VENTANA)
        for _ in range(60):
            time.sleep(0.5)
            if responde(url):
                break
    if "--oculto" in sys.argv:
        return  # al encender Windows: solo el icono en los iconos ocultos; la pantalla se abre desde allí
    nav = navegador()
    if nav:
        subprocess.Popen([nav, f"--app={url}", "--start-maximized"], creationflags=SIN_VENTANA)
    else:
        os.startfile(url)


if __name__ == "__main__":
    main()
