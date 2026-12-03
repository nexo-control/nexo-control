"""El WhatsApp de NexoControl, en el programa del cliente: lo que pide «por WhatsApp» (una imagen, un PDF, un texto)
le llega desde el número de NexoControl, que ya tiene en la agenda, sin abrir su propio WhatsApp en el ordenador.

Para unirse, el móvil abre un chat con NexoControl con un código ya escrito; el cliente lo manda y listo
(pro/whatsapp.py en el servidor). Si no está unido, o el servidor no contesta, se usa el WhatsApp del ordenador
(nexo/whatsapp.py), como siempre.

El programa se presenta con su número de instalación y un secreto propio guardado en la caja cifrada.
"""
import base64
import json
import logging
import secrets
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import secreto as caja
from .version import VERSION

NOMBRE = "whatsapp_nexo"   # el secreto en la caja cifrada
GUARDAR = 60               # el estado se pregunta como mucho una vez por minuto
MAX_ARCHIVO = 8 * 1024 * 1024
AVISOS = {
    "es": {"no_hay": "El WhatsApp de NexoControl no está disponible ahora",
           "grande": "El archivo pasa de 8 MB: es demasiado grande para WhatsApp",
           "hecho": "enviado a tu WhatsApp desde NexoControl", "sin_servidor": "No hay conexión con NexoControl"},
    "en": {"no_hay": "NexoControl's WhatsApp isn't available right now",
           "grande": "The file is over 8 MB: too big for WhatsApp",
           "hecho": "sent to your WhatsApp from NexoControl", "sin_servidor": "Can't reach NexoControl"},
    "pt": {"no_hay": "O WhatsApp do NexoControl não está disponível agora",
           "grande": "O arquivo passa de 8 MB: é grande demais para o WhatsApp",
           "hecho": "enviado para o seu WhatsApp pelo NexoControl", "sin_servidor": "Sem conexão com o NexoControl"},
}


def _pedir(url: str, datos: dict) -> dict:
    req = urllib.request.Request(url, method="POST", data=json.dumps(datos).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": f"NexoControl/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return {"error": str(json.loads(e.read() or b"{}").get("error") or f"El servidor ha contestado {e.code}")}
        except ValueError:
            return {"error": f"El servidor ha contestado {e.code}"}
    except (OSError, ValueError) as e:
        raise OSError(str(e)) from None


class WhatsappNexo:
    def __init__(self, cfg: dict, carpeta: Path, pedir=_pedir, reloj=time.time):
        from .soporte import id_instalacion
        self.servidor = str(cfg.get("pro_servidor") or "").rstrip("/")
        self.idioma = cfg.get("idioma") if cfg.get("idioma") in AVISOS else "es"
        self.id = id_instalacion(Path(carpeta))
        self.pedir, self.reloj = pedir, reloj
        self._estado, self._hasta = {"disponible": False, "unido": False}, 0.0

    def _aviso(self, clave: str) -> str:
        return AVISOS[self.idioma][clave]

    def _secreto(self) -> str:
        if not caja.hay(NOMBRE):
            caja.guardar(NOMBRE, secrets.token_hex(24))
        return caja.leer(NOMBRE)

    def _llamar(self, que: str, **extra) -> dict:
        if not self.servidor:
            raise OSError("sin servidor")
        return self.pedir(f"{self.servidor}/whatsapp/{que}", {"instalacion": self.id, "secreto": self._secreto(), **extra})

    def estado(self, fresco: bool = False) -> dict:
        if fresco or self.reloj() >= self._hasta:
            try:
                r = self._llamar("estado")
                if "error" not in r:
                    self._estado = {"disponible": bool(r.get("disponible")), "unido": bool(r.get("unido"))}
            except OSError:
                pass  # sin conexión: se queda lo último que se supo
            self._hasta = self.reloj() + GUARDAR
        return dict(self._estado)

    def conectar(self) -> dict:
        """El enlace wa.me con el código ya escrito, para abrirlo en el móvil."""
        try:
            r = self._llamar("codigo", idioma=self.idioma)
        except OSError:
            return {"error": self._aviso("sin_servidor")}
        self._hasta = 0  # al volver, que pregunte de nuevo
        return {"enlace": r["enlace"]} if r.get("enlace") else {"error": r.get("error") or self._aviso("no_hay")}

    def soltar(self) -> dict:
        try:
            r = self._llamar("soltar")
        except OSError:
            return {"error": self._aviso("sin_servidor")}
        self._hasta = 0
        return {"ok": True} if r.get("ok") else {"error": r.get("error") or self._aviso("no_hay")}

    def unido(self) -> bool:
        return self.estado()["unido"]

    def enviar(self, texto: str) -> dict:
        return self._mandar(texto=str(texto)[:3000])

    def enviar_archivo(self, ruta: str, pie: str = "") -> dict:
        f = Path(ruta)
        if f.stat().st_size > MAX_ARCHIVO:
            return {"error": self._aviso("grande")}
        return self._mandar(nombre=f.name, archivo=base64.b64encode(f.read_bytes()).decode(), pie=pie[:200])

    def _mandar(self, **datos) -> dict:
        try:
            r = self._llamar("enviar", **datos)
        except OSError:
            return {"error": self._aviso("sin_servidor")}
        if r.get("ok"):
            return {"hecho": self._aviso("hecho")}
        self._hasta = 0
        return {"error": r.get("error") or self._aviso("no_hay")}


class Mensajero:
    """Lo que usan la IA y el Visualizador: «yo» va por el número de NexoControl si el cliente está unido; si no, o
    si falla, por el WhatsApp del ordenador."""

    def __init__(self, central: WhatsappNexo | None, escritorio):
        self.central, self.escritorio = central, escritorio

    def _por_nexo(self, destino: str) -> bool:
        return bool(self.central) and destino == "yo" and self.central.unido()

    def enviar(self, texto: str, destino: str = "yo") -> dict:
        if self._por_nexo(destino):
            r = self.central.enviar(texto)
            if not r.get("error"):
                return r
            logging.warning("WhatsApp de NexoControl: %s; va por el del ordenador", r["error"])
        return self.escritorio.enviar(texto, destino)

    def enviar_archivo(self, ruta: str, destino: str = "yo", pie: str = "") -> dict:
        if self._por_nexo(destino):
            r = self.central.enviar_archivo(ruta, pie=pie)
            if not r.get("error"):
                return r
            logging.warning("WhatsApp de NexoControl: %s; va por el del ordenador", r["error"])
        return self.escritorio.enviar_archivo(ruta, destino, pie=pie)
