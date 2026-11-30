"""Creem (creem.io), la plataforma que cobra la cuota y manda la clave de licencia al cliente en su recibo.

Solo se usan dos llamadas de su API de licencias: activar (un ordenador nuevo) y validar (¿sigue pagada?).
La clave de API va en la variable de entorno CREEM_API_KEY y nunca sale del servidor. Para probar sin cobrar,
CREEM_API=https://test-api.creem.io (el modo de pruebas de Creem).
Cambiar de plataforma (Paddle u otra) es escribir otra clase con estos dos mismos métodos.
"""
import json
import os
import urllib.error
import urllib.request

from .licencias import ClaveNoValida

API = "https://api.creem.io"
CADUCADA = "expired"


class Creem:
    def __init__(self, api_key: str | None = None, api: str | None = None, espera: float = 15):
        self.api_key = api_key if api_key is not None else os.environ.get("CREEM_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("Falta CREEM_API_KEY")
        self.api = (api or os.environ.get("CREEM_API") or API).rstrip("/")
        self.espera = espera

    def _pedir(self, ruta: str, cuerpo: dict) -> dict:
        req = urllib.request.Request(f"{self.api}{ruta}", data=json.dumps(cuerpo).encode(), method="POST",
                                     headers={"x-api-key": self.api_key, "Content-Type": "application/json",
                                              "Accept": "application/json", "User-Agent": "NexoControl-Pro"})
        with urllib.request.urlopen(req, timeout=self.espera) as r:
            return json.loads(r.read() or b"{}")

    def activar(self, clave: str, nombre: str) -> dict:
        try:
            d = self._pedir("/v1/licenses/activate", {"key": clave, "instance_name": nombre})
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:  # no existe (404), sin huecos (403), caducada (410)…
                raise ClaveNoValida("Esa clave no vale o ya no admite más ordenadores") from None
            raise OSError(f"Creem no contesta ({e.code})") from None
        inst = d.get("instance")
        if isinstance(inst, list):
            inst = inst[-1] if inst else {}
        return {"estado": d.get("status", ""), "instancia": (inst or {}).get("id", "")}

    def validar(self, clave: str, instancia: str) -> str:
        try:
            return self._pedir("/v1/licenses/validate", {"key": clave, "instance_id": instancia}).get("status", "")
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):  # revocada o caducada
                return CADUCADA
            raise OSError(f"Creem no contesta ({e.code})") from None
