"""WhatsApp de NexoControl: lo que el cliente pide «por WhatsApp» le llega desde el número de NexoControl, que tiene
guardado en la agenda (así no sale como desconocido ni como spam), sin abrir su propio WhatsApp en el ordenador.

Unión sin SMS: el programa pide un código; el cliente lo manda desde su WhatsApp al número de NexoControl (enlace
wa.me con el texto ya escrito). Evolution API avisa al servidor (POST /whatsapp/aviso/<llave>, solo desde el propio VPS)
y se apunta el número que lo mandó. Desde entonces el servidor solo escribe a ESE número: nadie puede usar el número de
NexoControl para escribir a otros.

Cada instalación se presenta con su número de instalación y un secreto suyo (se guarda solo su huella). El primer
secreto que llega se queda con la instalación; otro distinto no puede ni pedir códigos ni mandar.

Variables del servidor: WA_NUMERO (el de NexoControl, con prefijo; vacío = apagado), WA_EVOLUTION_URL,
WA_EVOLUTION_CLAVE, WA_INSTANCIA y WA_LLAVE_AVISO (la que va en la dirección del aviso de Evolution, 32+ caracteres).
"""
import base64
import hashlib
import hmac
import json
import mimetypes
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ID = re.compile(r"^[a-f0-9]{32}$")
CODIGO = re.compile(r"NEXO-([A-HJ-NP-Z2-9]{6})")
LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I, que se confunden
CADUCA = 30 * 60             # el código vale media hora
ENVIOS_HORA = 60             # mensajes por instalación y hora
MAX_ARCHIVO = 8 * 1024 * 1024
MAX_TEXTO = 3000
TIPOS = {".png": "image", ".jpg": "image", ".jpeg": "image", ".webp": "image", ".gif": "image",
         ".pdf": "document", ".zip": "document", ".txt": "document", ".csv": "document", ".docx": "document",
         ".xlsx": "document", ".pptx": "document", ".mp4": "video", ".mp3": "audio", ".ogg": "audio"}
IDIOMAS = ("es", "en", "pt")
TEXTO_UNIRSE = {"es": "Conectar mi NexoControl: {}", "en": "Connect my NexoControl: {}", "pt": "Conectar meu NexoControl: {}"}
LISTO = {
    "es": "Hecho. Lo que le pidas a Nexo por WhatsApp te llegará por este chat. Guarda este número como NexoControl.",
    "en": "Done. Whatever you ask Nexo to send on WhatsApp will arrive in this chat. Save this number as NexoControl.",
    "pt": "Pronto. O que você pedir ao Nexo pelo WhatsApp vai chegar por este chat. Salve este número como NexoControl.",
}


class NoEsTuyo(Exception):
    """Esa instalación ya es de otro secreto."""


def _huella(secreto: str) -> str:
    return hashlib.sha256(secreto.encode()).hexdigest()


def _comprobar(instalacion, secreto) -> tuple[str, str]:
    instalacion, secreto = str(instalacion or ""), str(secreto or "")
    if not ID.match(instalacion) or not (32 <= len(secreto) <= 128):
        raise ValueError("Petición no válida")
    return instalacion, secreto


class Enlaces:
    def __init__(self, ruta: Path, reloj=time.time):
        self.reloj = reloj
        self.cerrojo = threading.Lock()
        self.db = sqlite3.connect(str(ruta), check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS enlaces (instalacion TEXT PRIMARY KEY, huella TEXT NOT NULL, numero TEXT,"
                        " codigo TEXT, hasta REAL, idioma TEXT, unido REAL)")
        self.db.commit()

    def _mia(self, instalacion: str, secreto: str):
        fila = self.db.execute("SELECT huella, numero FROM enlaces WHERE instalacion=?", (instalacion,)).fetchone()
        if fila and not hmac.compare_digest(fila[0], _huella(secreto)):
            raise NoEsTuyo()
        return fila

    def pedir_codigo(self, instalacion, secreto, idioma="es") -> str:
        instalacion, secreto = _comprobar(instalacion, secreto)
        idioma = idioma if idioma in IDIOMAS else "es"
        codigo = "".join(secrets.choice(LETRAS) for _ in range(6))
        with self.cerrojo:
            fila = self._mia(instalacion, secreto)
            if fila:
                self.db.execute("UPDATE enlaces SET codigo=?, hasta=?, idioma=? WHERE instalacion=?",
                                (codigo, self.reloj() + CADUCA, idioma, instalacion))
            else:
                self.db.execute("INSERT INTO enlaces (instalacion, huella, codigo, hasta, idioma) VALUES (?,?,?,?,?)",
                                (instalacion, _huella(secreto), codigo, self.reloj() + CADUCA, idioma))
            self.db.commit()
        return f"NEXO-{codigo}"

    def unir(self, numero: str, texto: str):
        """Un mensaje que llega al número de NexoControl: si lleva un código vivo, ese número queda unido a su
        instalación. Devuelve (instalacion, idioma) o None."""
        m = CODIGO.search(str(texto or "").upper())
        numero = re.sub(r"\D", "", str(numero or ""))
        if not m or not (8 <= len(numero) <= 15):
            return None
        with self.cerrojo:
            fila = self.db.execute("SELECT instalacion, idioma FROM enlaces WHERE codigo=? AND hasta>=?",
                                   (m.group(1), self.reloj())).fetchone()
            if not fila:
                return None
            self.db.execute("UPDATE enlaces SET numero=?, codigo=NULL, hasta=NULL, unido=? WHERE instalacion=?",
                            (numero, self.reloj(), fila[0]))
            self.db.commit()
        return fila[0], fila[1] or "es"

    def numero(self, instalacion, secreto):
        try:
            instalacion, secreto = _comprobar(instalacion, secreto)
            with self.cerrojo:
                fila = self._mia(instalacion, secreto)
        except (ValueError, NoEsTuyo):
            return None
        return fila[1] if fila else None

    def soltar(self, instalacion, secreto) -> None:
        instalacion, secreto = _comprobar(instalacion, secreto)
        with self.cerrojo:
            if self._mia(instalacion, secreto):
                self.db.execute("UPDATE enlaces SET numero=NULL, unido=NULL WHERE instalacion=?", (instalacion,))
                self.db.commit()


def del_aviso(evento) -> tuple[str, str] | None:
    """(número, texto) de un mensaje que alguien manda al número de NexoControl; None si es otra cosa."""
    try:
        if str(evento.get("event", "")).lower().replace("_", ".") != "messages.upsert":
            return None
        datos = evento["data"]
        datos = datos[0] if isinstance(datos, list) else datos
        clave, mensaje = datos["key"], datos.get("message") or {}
    except (AttributeError, KeyError, IndexError, TypeError):
        return None
    if clave.get("fromMe"):
        return None
    jid = str(clave.get("remoteJid") or "")
    if jid.endswith("@lid"):  # WhatsApp esconde el teléfono: Evolution lo da aparte
        jid = str(clave.get("senderPn") or clave.get("remoteJidAlt") or "")
    if not jid.endswith("@s.whatsapp.net"):
        return None  # grupos, estados, difusiones
    texto = mensaje.get("conversation") or (mensaje.get("extendedTextMessage") or {}).get("text") or ""
    return jid.split("@")[0].split(":")[0], str(texto)


def _pedir(url: str, cuerpo: dict, cabeceras: dict) -> dict:
    req = urllib.request.Request(url, method="POST", data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json", **cabeceras})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise OSError(f"Evolution ha contestado {e.code}") from None
    except ValueError:
        return {}


class Evolution:
    """El puente con WhatsApp (Evolution API en el propio VPS)."""

    def __init__(self, base: str, clave: str, instancia: str, pedir=_pedir):
        self.base, self.clave, self.instancia, self.pedir = base.rstrip("/"), clave, instancia, pedir

    def _url(self, que: str) -> str:
        return f"{self.base}/message/{que}/{urllib.parse.quote(self.instancia, safe='')}"

    def enviar_texto(self, numero: str, texto: str) -> None:
        self.pedir(self._url("sendText"), {"number": numero, "text": texto}, {"apikey": self.clave})

    def enviar_archivo(self, numero: str, datos: bytes, nombre: str, pie: str = "") -> None:
        ext = Path(nombre).suffix.lower()
        self.pedir(self._url("sendMedia"), {
            "number": numero, "mediatype": TIPOS.get(ext, "document"),
            "mimetype": mimetypes.guess_type(nombre)[0] or "application/octet-stream",
            "caption": pie, "fileName": nombre, "media": base64.b64encode(datos).decode()}, {"apikey": self.clave})


class SinUnir(Exception):
    pass


class Demasiados(Exception):
    pass


class Central:
    """Lo que usa el servidor: uniones, el puente y los topes."""

    def __init__(self, enlaces: Enlaces, puente, numero: str, llave_aviso: str, reloj=time.time):
        self.enlaces, self.puente, self.reloj = enlaces, puente, reloj
        self.numero_nexo = re.sub(r"\D", "", numero or "")
        self.llave_aviso = llave_aviso or ""
        self.envios: dict[str, list] = {}

    @property
    def disponible(self) -> bool:
        return bool(self.numero_nexo and self.puente)

    def estado(self, instalacion, secreto) -> dict:
        return {"disponible": self.disponible, "unido": bool(self.disponible and self.enlaces.numero(instalacion, secreto))}

    def codigo(self, instalacion, secreto, idioma) -> dict:
        idioma = idioma if idioma in IDIOMAS else "es"
        codigo = self.enlaces.pedir_codigo(instalacion, secreto, idioma)
        texto = TEXTO_UNIRSE[idioma].format(codigo)
        return {"codigo": codigo, "texto": texto,
                "enlace": f"https://wa.me/{self.numero_nexo}?text={urllib.parse.quote(texto, safe='')}"}

    def aviso_valido(self, llave: str) -> bool:
        return len(self.llave_aviso) >= 32 and hmac.compare_digest(llave.encode(), self.llave_aviso.encode())

    def aviso(self, evento) -> None:
        m = del_aviso(evento)
        if not m:
            return
        unido = self.enlaces.unir(*m)
        if unido:
            self.puente.enviar_texto(m[0], LISTO[unido[1]])

    def enviar(self, d: dict) -> None:
        numero = self.enlaces.numero(d.get("instalacion"), d.get("secreto"))
        if not numero:
            raise SinUnir()
        texto, archivo = d.get("texto"), d.get("archivo")
        if archivo is not None:
            nombre = Path(str(d.get("nombre") or "")).name
            if Path(nombre).suffix.lower() not in TIPOS or len(str(archivo)) > MAX_ARCHIVO * 4 // 3 + 8:
                raise ValueError("Archivo no permitido")
            try:
                datos = base64.b64decode(str(archivo), validate=True)
            except ValueError:
                raise ValueError("Archivo no válido") from None
            if not datos or len(datos) > MAX_ARCHIVO:
                raise ValueError("Archivo no permitido")
        elif not isinstance(texto, str) or not texto.strip():
            raise ValueError("Nada que mandar")
        self._contar(str(d["instalacion"]))
        if archivo is not None:
            self.puente.enviar_archivo(numero, datos, nombre, str(d.get("pie") or "")[:200])
        else:
            self.puente.enviar_texto(numero, texto[:MAX_TEXTO])

    def _contar(self, instalacion: str) -> None:
        ahora = self.reloj()
        hechos = [t for t in self.envios.get(instalacion, []) if ahora - t < 3600]
        if len(hechos) >= ENVIOS_HORA:
            raise Demasiados()
        self.envios[instalacion] = hechos + [ahora]
