"""Notificaciones en el móvil aunque esté en otra aplicación (Web Push, sin cuentas ni programas).

Nexo firma cada aviso con su propia clave (VAPID), que se crea la primera vez y se guarda en ~/.jarvis.
La clave privada nunca se enseña ni va al registro. El aviso viaja cifrado por el servicio de notificaciones del
navegador del móvil (en Android, el de Google) hasta la página de Nexo, que lo muestra.
"""
import base64
import json
import logging
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid01
from pywebpush import WebPushException, webpush

# Contacto obligatorio en VAPID. Apple rechaza (403 BadJwtToken) los dominios falsos como localhost.invalid, así que
# va la web del programa; se puede cambiar con la variable de entorno NEXO_CONTACTO_PUSH (https://… o mailto:…).
CONTACTO_POR_DEFECTO = "https://getnexocontrol.com"


def contacto() -> str:
    return os.environ.get("NEXO_CONTACTO_PUSH", "").strip() or CONTACTO_POR_DEFECTO


def _vapid(ruta: Path) -> Vapid01:
    """La clave privada va cifrada con la cuenta de Windows (las versiones viejas la tenían en claro: se cifra sola)."""
    from . import secreto
    ruta = Path(ruta)
    if ruta.exists():
        return Vapid01.from_pem(secreto.leer_texto(ruta).encode("ascii"))
    v = Vapid01()
    v.generate_keys()
    secreto.escribir_texto(ruta, v.private_pem().decode("ascii"))
    return v


def clave_publica(ruta: Path) -> str:
    """La clave pública en el formato que pide el navegador (applicationServerKey)."""
    pub = _vapid(ruta).public_key.public_bytes(serialization.Encoding.X962,
                                               serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(pub).decode().rstrip("=")


class Suscripciones:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)

    def lista(self) -> list:
        try:
            return json.loads(self.ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def _guardar(self, lista: list) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(json.dumps(lista), encoding="utf-8")

    def anadir(self, sub: dict) -> bool:
        k = (sub or {}).get("keys") or {}
        if not str(sub.get("endpoint", "")).startswith("https://") or not k.get("p256dh") or not k.get("auth"):
            return False
        limpia = {"endpoint": sub["endpoint"], "keys": {"p256dh": k["p256dh"], "auth": k["auth"]}}
        lista = [s for s in self.lista() if s["endpoint"] != limpia["endpoint"]] + [limpia]
        self._guardar(lista[-5:])  # como mucho 5 móviles/navegadores
        return True

    def quitar(self, endpoint: str) -> None:
        self._guardar([s for s in self.lista() if s["endpoint"] != endpoint])


def avisar(sus: Suscripciones, ruta_clave: Path, titulo: str, texto: str) -> int:
    """Manda el aviso a todos los móviles apuntados. Devuelve a cuántos llegó."""
    _vapid(ruta_clave)  # que la clave exista
    datos = json.dumps({"titulo": titulo, "texto": texto[:300]}, ensure_ascii=False)
    n = 0
    for s in sus.lista():
        try:
            webpush(subscription_info=s, data=datos, vapid_private_key=_vapid(ruta_clave),
                    vapid_claims={"sub": contacto()}, ttl=3600)
            n += 1
        except WebPushException as e:
            codigo = getattr(getattr(e, "response", None), "status_code", None)
            if codigo in (404, 410):  # el móvil ya no la usa
                sus.quitar(s["endpoint"])
            else:
                logging.info("Aviso al móvil: no se pudo mandar (%s)", codigo)
    return n
