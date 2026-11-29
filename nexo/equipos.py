"""Otros ordenadores con Nexo, para verlos y hablarles desde el móvil de este.

Cada ordenador tiene su propia aplicación del móvil (con su llave) publicada en el VPS. Este PC guarda la dirección y la
llave de los demás en ~/.jarvis/equipos.json (fuera del proyecto, nunca en git) y hace de puente: el móvil solo habla con
este PC y este pide los datos al otro. Así el móvil no necesita las llaves de los demás.
"""
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

FICHERO = Path.home() / ".jarvis" / "equipos.json"
# Lo único que se puede pedir a otro ordenador a través de este
RUTAS = {("GET", "estado"), ("POST", "texto"), ("POST", "voz")}


def permitida(metodo: str, ruta: str) -> bool:
    """Solo hablar, voz, estado y el audio de la respuesta: nada de pantalla, ajustes ni tele del otro PC."""
    return (metodo, ruta) in RUTAS or (metodo == "GET" and re.fullmatch(r"audio/[A-Za-z0-9_-]{1,64}", ruta) is not None)


def _id(nombre: str) -> str:
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "pc"


def cargar(ruta: Path = FICHERO) -> list:
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [e for e in datos if isinstance(e, dict) and {"id", "nombre", "url"} <= e.keys()
            and (e.get("llave") or e.get("cookie"))]


def _guardar(lista: list, ruta: Path) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")


def anadir(nombre: str, enlace: str, ruta: Path = FICHERO) -> dict:
    """Añade (o actualiza) un ordenador a partir de su enlace de vincular (https://…/entrar?llave=…)."""
    p = urlsplit(enlace.strip())
    llave = (parse_qs(p.query).get("llave") or [""])[0]
    if p.scheme not in ("http", "https") or not p.netloc or len(llave) < 16:
        raise ValueError("Hace falta el enlace de vincular del otro ordenador (el del código QR), con su llave.")
    e = {"id": _id(nombre), "nombre": nombre.strip(), "url": f"{p.scheme}://{p.netloc}", "llave": llave}
    lista = [x for x in cargar(ruta) if x["id"] != e["id"]] + [e]
    _guardar(lista, ruta)
    return e


def anadir_vinculado(nombre: str, url: str, cookie: str, ruta: Path = FICHERO) -> dict:
    """Añade un ordenador vinculado con su código de 6 cifras: se guarda la cookie que dio, no su llave."""
    e = {"id": _id(nombre), "nombre": nombre.strip(), "url": url.rstrip("/"), "cookie": cookie}
    lista = [x for x in cargar(ruta) if x["id"] != e["id"]] + [e]
    _guardar(lista, ruta)
    return e


def credencial(e: dict, firmar) -> str:
    """El valor de la cookie con la que este PC habla con el otro."""
    return e.get("cookie") or firmar(e["llave"])


def quitar(id_: str, ruta: Path = FICHERO) -> bool:
    lista = cargar(ruta)
    nueva = [x for x in lista if x["id"] != id_]
    if len(nueva) == len(lista):
        return False
    _guardar(nueva, ruta)
    return True


def publico(lista: list) -> list:
    """Lo que ve el móvil: solo el nombre (ni la dirección ni la llave)."""
    return [{"id": e["id"], "nombre": e["nombre"]} for e in lista]
