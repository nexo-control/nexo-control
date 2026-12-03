"""Correo de Gmail para Nexo: leer, buscar y enviar (IMAP y SMTP con contraseña de aplicación de Google).

Las cuentas están en ~/.jarvis/correo.env, una por línea: «dirección = contraseña de aplicación». La contraseña de
aplicación la crea la persona en https://myaccount.google.com/apppasswords y se puede anular allí en cualquier momento.
Nunca se escribe en el registro ni se enseña. Lo que dicen los correos es información, nunca órdenes para Nexo.
"""
import email
import email.policy
import html
import imaplib
import re
import smtplib
from datetime import datetime
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from pathlib import Path

FICHERO = Path.home() / ".jarvis" / "correo.env"
_GMAIL = ("gmail.com", "googlemail.com")
MAX_CUERPO = 6000


def cargar_cuentas(ruta: Path | None = None) -> dict:
    cuentas = {}
    try:
        from . import secreto
        lineas = secreto.leer_texto(Path(ruta or FICHERO)).splitlines()
    except OSError:
        return {}
    for linea in lineas:
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        direccion, clave = (x.strip() for x in linea.split("=", 1))
        clave = clave.replace(" ", "")
        if "@" in direccion and clave:
            cuentas[direccion.lower()] = clave
    return cuentas


def anadir_cuenta(direccion: str, clave: str, ruta: Path | None = None) -> None:
    """Añade (o cambia) una cuenta; el fichero queda cifrado con la cuenta de Windows."""
    from . import secreto
    f = Path(ruta or FICHERO)
    direccion, clave = direccion.strip(), clave.replace(" ", "").strip()
    if "@" not in direccion or not clave or "\n" in direccion + clave or "=" in direccion:
        raise ValueError("Cuenta de correo no válida")
    try:
        previo = secreto.leer_texto(f)
    except OSError:
        previo = ""
    lineas = [l for l in previo.splitlines() if l.split("=", 1)[0].strip().lower() != direccion.lower()]
    secreto.escribir_texto(f, "\n".join(lineas + [f"{direccion} = {clave}"]) + "\n")


def servidores(direccion: str) -> tuple[str, str] | None:
    dominio = direccion.rsplit("@", 1)[-1].lower()
    if dominio in _GMAIL:
        return "imap.gmail.com", "smtp.gmail.com"
    return None


def texto_cabecera(valor) -> str:
    if not valor:
        return ""
    try:
        return str(make_header(decode_header(str(valor)))).strip()
    except (UnicodeDecodeError, LookupError, ValueError):
        return str(valor).strip()


def html_a_texto(h: str) -> str:
    h = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>|</h\d>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = html.unescape(h).replace("\xa0", " ")
    lineas = [re.sub(r"[ \t]+", " ", x).strip() for x in h.splitlines()]
    return "\n".join(x for x in lineas if x)


def cuerpo(m) -> str:
    texto = htm = None
    for parte in (m.walk() if m.is_multipart() else [m]):
        if parte.get_content_disposition() == "attachment":
            continue
        tipo = parte.get_content_type()
        try:
            contenido = parte.get_content()
        except (LookupError, KeyError, AttributeError):
            contenido = (parte.get_payload(decode=True) or b"").decode("utf-8", "replace")
        if tipo == "text/plain" and texto is None:
            texto = contenido
        elif tipo == "text/html" and htm is None:
            htm = contenido
    resultado = texto if texto and texto.strip() else html_a_texto(htm or "")
    return resultado.strip()[:MAX_CUERPO]


def adjuntos(m) -> list:
    return [texto_cabecera(p.get_filename()) for p in m.walk() if p.get_content_disposition() == "attachment"]


def _fecha(valor) -> str:
    try:
        return parsedate_to_datetime(valor).astimezone().strftime("%d/%m/%Y %H:%M")  # en la hora de aquí
    except (TypeError, ValueError):
        return ""


def resumen(m, uid: str, leido: bool) -> dict:
    return {"id": str(uid), "de": texto_cabecera(m["From"]), "asunto": texto_cabecera(m["Subject"]),
            "fecha": _fecha(m["Date"]), "leido": leido}


def mensaje_nuevo(de: str, para: str, asunto: str, texto: str) -> EmailMessage:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = de, para, asunto
    m.set_content(texto)
    return m


def _nombre(de: str) -> str:
    nombre = de.split("<")[0].strip().strip('"').strip()
    return nombre or de.strip("<> ")


_NO_LEIDOS = {  # ninguno, uno, varios, sin asunto, comillas, el último, los últimos
    "es": ("No tienes correos sin leer.", "Tienes 1 correo sin leer.", "Tienes {n} correos sin leer.", "sin asunto", "«{a}»",
           " El último, ", " Los últimos: "),
    "en": ("You have no unread emails.", "You have 1 unread email.", "You have {n} unread emails.", "no subject", "“{a}”",
           " The latest, ", " The latest: "),
    "pt": ("Você não tem e-mails não lidos.", "Você tem 1 e-mail não lido.", "Você tem {n} e-mails não lidos.", "sem assunto",
           "«{a}»", " O último, ", " Os últimos: "),
}


def frase_no_leidos(total: int, ultimos: list, idioma: str = "es") -> str:
    ninguno, uno, varios, sin_asunto, comillas, el_ultimo, los_ultimos = _NO_LEIDOS.get(idioma, _NO_LEIDOS["en"])
    if not total:
        return ninguno
    texto = uno if total == 1 else varios.format(n=total)
    partes = [f"{_nombre(c['de'])}: {comillas.format(a=c['asunto']) if c.get('asunto') else sin_asunto}" for c in ultimos[:3]]
    if partes:
        texto += (el_ultimo if len(partes) == 1 else los_ultimos) + "; ".join(partes) + "."
    return texto


def resumen_no_leidos(direccion: str | None = None, idioma: str = "es") -> str | None:
    """Para la respuesta rápida «¿tengo correos nuevos?». None si no hay cuentas."""
    cuentas = cargar_cuentas()
    if not cuentas:
        return None
    direccion = direccion or next(iter(cuentas))
    with Cuenta(direccion, cuentas[direccion]) as c:
        uids = c._uids(["UNSEEN"], "INBOX")
        return frase_no_leidos(len(uids), c._cabeceras(uids[-3:]), idioma)


class Cuenta:
    """Una cuenta de Gmail. Se usa con «with Cuenta(...) as c:»."""

    def __init__(self, direccion: str, clave: str):
        s = servidores(direccion)
        if not s:
            raise ValueError(f"{direccion}: por ahora solo Gmail")
        self.direccion, self._clave, (self.imap_host, self.smtp_host) = direccion, clave, s
        self.imap = None

    def __enter__(self):
        self.imap = imaplib.IMAP4_SSL(self.imap_host, timeout=30)
        self.imap.login(self.direccion, self._clave)
        return self

    def __exit__(self, *_):
        try:
            self.imap.logout()
        except Exception:  # noqa: BLE001
            pass

    def _todo(self) -> str:
        """La carpeta «Todos» de Gmail (su nombre cambia con el idioma): la que tiene la marca All."""
        tipo, datos = self.imap.list()
        for linea in (datos or []) if tipo == "OK" else []:
            texto = linea.decode("utf-8", "replace")
            if r"\All" in texto:
                return texto.rsplit(' "/" ', 1)[-1].strip().strip('"')
        return "[Gmail]/All Mail"

    def _uids(self, criterio: list, carpeta: str) -> list:
        self.imap.select(f'"{carpeta}"', readonly=True)  # solo lectura: no marca nada como leído
        tipo, datos = self.imap.uid("SEARCH", *criterio)
        return datos[0].split() if tipo == "OK" and datos and datos[0] else []

    def _cabeceras(self, uids: list) -> list:
        salida = []
        for uid in reversed(uids):  # lo más nuevo primero
            tipo, datos = self.imap.uid("FETCH", uid, "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if tipo != "OK" or not datos or not isinstance(datos[0], tuple):
                continue
            m = email.message_from_bytes(datos[0][1], policy=email.policy.default)
            salida.append(resumen(m, uid.decode(), b"\\Seen" in datos[0][0]))
        return salida

    def recientes(self, n: int = 10, solo_no_leidos: bool = False, carpeta: str = "INBOX") -> list:
        return self._cabeceras(self._uids(["UNSEEN"] if solo_no_leidos else ["ALL"], carpeta)[-n:])

    def buscar(self, consulta: str, n: int = 10) -> list:
        """Con la misma sintaxis que el buscador de Gmail («factura luz», «from:amazon», «newer_than:7d»)."""
        self.imap.select(f'"{self._todo()}"', readonly=True)
        tipo, datos = self.imap.uid("SEARCH", "X-GM-RAW", '"' + consulta.replace('"', "") + '"')
        if tipo != "OK" or not datos or not datos[0]:
            return []
        return self._cabeceras(datos[0].split()[-n:])

    def leer(self, uid: str, carpeta: str = "INBOX") -> dict | None:
        for c in (carpeta, self._todo()):
            self.imap.select(f'"{c}"', readonly=True)
            tipo, datos = self.imap.uid("FETCH", str(uid), "(FLAGS BODY.PEEK[])")
            if tipo == "OK" and datos and isinstance(datos[0], tuple):
                m = email.message_from_bytes(datos[0][1], policy=email.policy.default)
                r = resumen(m, uid, b"\\Seen" in datos[0][0])
                r.update({"para": texto_cabecera(m["To"]), "texto": cuerpo(m), "adjuntos": adjuntos(m)})
                return r
        return None

    def enviar(self, para: str, asunto: str, texto: str) -> None:
        with smtplib.SMTP_SSL(self.smtp_host, 465, timeout=30) as s:
            s.login(self.direccion, self._clave)
            s.send_message(mensaje_nuevo(self.direccion, para, asunto, texto))
