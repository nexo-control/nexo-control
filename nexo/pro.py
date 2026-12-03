"""Plan Pro: con la clave de licencia (llega en el recibo de pago), el móvil entra desde fuera de casa por el
servidor de NexoControl, sin montar un servidor propio.

    python nexo_cli.py pro activar <CLAVE> ["Nombre del PC"]

Crea una llave SSH solo para esto (%USERPROFILE%\\.ssh\\nexo_pro), la registra en el servidor con la clave y deja
config.json → movil listo. El túnel es el mismo de siempre (nexo/tunel.py). La clave se guarda en config.json
(«licencia»): el programa la manda en su latido para saber si la suscripción sigue pagada (nexo/soporte.py).
"""
import json
import platform
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

LLAVE = Path.home() / ".ssh" / "nexo_pro"


class ErrorPro(Exception):
    pass


def _pedir(url: str, datos: dict) -> tuple:
    req = urllib.request.Request(url, data=json.dumps(datos).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "NexoControl"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def _crear_llave(llave: Path) -> None:
    if llave.exists() and llave.with_suffix(".pub").exists():
        return
    llave.parent.mkdir(parents=True, exist_ok=True)
    w = Path(r"C:\Windows\System32\OpenSSH\ssh-keygen.exe")
    keygen = str(w) if w.exists() else (shutil.which("ssh-keygen") or "ssh-keygen")
    subprocess.run([keygen, "-q", "-t", "ed25519", "-N", "", "-C", "nexo-pro", "-f", str(llave)], check=True)


def activar(clave: str, servidor: str, ruta_config, llave=None, nombre: str | None = None, pedir=_pedir) -> dict:
    clave = (clave or "").strip()
    if not clave:
        raise ErrorPro("Falta la clave de licencia (está en el recibo del pago)")
    llave = Path(llave or LLAVE)
    _crear_llave(llave)
    publica = llave.with_suffix(".pub").read_text(encoding="utf-8").strip()
    nombre = (nombre or platform.node() or "Ordenador")[:60]
    try:
        codigo, r = pedir(servidor.rstrip("/") + "/activar", {"clave": clave, "nombre": nombre, "llave": publica})
    except OSError:
        raise ErrorPro("No se puede conectar con el servidor de NexoControl: mira la conexión a internet") from None
    if codigo != 200:
        raise ErrorPro(r.get("error") or f"El servidor ha contestado {codigo}")
    ruta = Path(ruta_config)
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    movil = datos.get("movil") or {}
    movil.update({"activo": True, "vps": r["servidor"], "usuario_vps": r["usuario"], "llave_ssh": str(llave),
                  "dominio": r["dominio"], "puerto_vps": int(r["puerto"]), "pro": True})
    datos["movil"] = movil
    from . import secreto
    secreto.guardar("licencia", clave)  # cifrada, nunca en config.json
    datos.pop("licencia", None)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"dominio": r["dominio"], "nota": "Reinicia NexoControl: el móvil entrará por https://" + r["dominio"]}
