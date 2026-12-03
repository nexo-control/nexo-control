"""El Visualizador: lo que Claude (VS Code) o Nexo mandan para que el usuario lo vea en la pestaña Nexo.

Se manda con `nexo_cli.py mostrar <archivo|carpeta|web> [título]`:
- una web (http/https): se guarda la dirección;
- un archivo (foto, PDF, vídeo, HTML…): se copia aquí, así se sigue viendo aunque se borre el original;
- una carpeta con index.html (un proyecto web): se enseña tal cual, sin copiarla, y solo se sirve lo de dentro.
La lista (lo último primero) se guarda en visor.json.
"""
import hashlib
import json
import logging
import shutil
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path

MAXIMO = 5  # lo más antiguo se borra solo (también su fichero)
TIPOS = {".png": "imagen", ".jpg": "imagen", ".jpeg": "imagen", ".webp": "imagen", ".gif": "imagen",
         ".pdf": "pdf", ".mp4": "video", ".webm": "video", ".mov": "video", ".html": "html", ".htm": "html"}



AVISOS = {
    "es": {"sin_index": "Esa carpeta no tiene index.html: dime qué archivo enseñar.",
           "no_esta": "No encuentro «{origen}».", "quitado": "Ya no está en el Visualizador."},
    "en": {"sin_index": "That folder has no index.html: tell me which file to show.",
           "no_esta": "I can't find “{origen}”.", "quitado": "It's no longer in the Viewer."},
    "pt": {"sin_index": "Essa pasta não tem index.html: diga qual arquivo mostrar.",
           "no_esta": "Não encontro “{origen}”.", "quitado": "Já não está no Visualizador."},
}

class Visor:
    def __init__(self, carpeta, idioma: str = "en"):
        self.idioma = idioma if idioma in AVISOS else "en"
        self.carpeta = Path(carpeta)
        self._cerrojo = threading.Lock()

    # ---- lista guardada ----
    def _leer(self) -> list:
        try:
            d = json.loads((self.carpeta / "visor.json").read_text(encoding="utf-8"))
            return d if isinstance(d, list) else []
        except (OSError, ValueError):
            return []

    def _guardar(self, lista: list) -> None:
        self.carpeta.mkdir(parents=True, exist_ok=True)
        (self.carpeta / "visor.json").write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")

    def lista(self) -> list:
        return self._leer()

    def _item(self, i: str) -> dict | None:
        return next((x for x in self._leer() if x.get("id") == i), None)

    # ---- mandar algo ----
    def _repetida(self, huella: str) -> bool:
        return any(y.get("huella") == huella for y in self._leer())

    def _poner(self, x: dict) -> None:
        """Lo nuevo arriba; lo que pasa de MAXIMO se quita de la lista y su fichero se borra."""
        with self._cerrojo:
            lista = [x] + self._leer()
            for viejo in lista[MAXIMO:]:
                if viejo.get("archivo"):
                    (self.carpeta / viejo["archivo"]).unlink(missing_ok=True)
            self._guardar(lista[:MAXIMO])

    def mostrar_datos(self, datos: bytes, extension: str, titulo: str) -> dict:
        """Una imagen que está en memoria (una captura de pantalla que ha mirado Nexo, por ejemplo)."""
        huella = hashlib.sha1(datos).hexdigest()
        if self._repetida(huella):
            return {"repetida": True}
        x = {"id": uuid.uuid4().hex[:12], "momento": time.time(), "huella": huella}
        extension = extension if extension.startswith(".") else "." + extension
        nombre = f"{x['id']}{extension.lower()}"
        self.carpeta.mkdir(parents=True, exist_ok=True)
        (self.carpeta / nombre).write_bytes(datos)
        x.update(tipo=TIPOS.get(extension.lower(), "archivo"), archivo=nombre, titulo=titulo)
        self._poner(x)
        return x

    def mostrar(self, origen: str, titulo: str = "") -> dict:
        origen = str(origen or "").strip().strip('"')
        x = {"id": uuid.uuid4().hex[:12], "momento": time.time()}
        if origen.lower().startswith(("http://", "https://")):
            x.update(tipo="web", url=origen, titulo=titulo or origen)
        else:
            p = Path(origen).expanduser()
            if p.is_dir():
                if not (p / "index.html").is_file():
                    return {"error": self._aviso("sin_index")}
                x.update(tipo="proyecto", ruta=str(p.resolve()), titulo=titulo or p.name)
            elif p.is_file():
                x["huella"] = hashlib.sha1(p.read_bytes()).hexdigest()
                if self._repetida(x["huella"]):
                    return {"repetida": True}
                nombre = f"{x['id']}{p.suffix.lower()}"
                self.carpeta.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, self.carpeta / nombre)
                x.update(tipo=TIPOS.get(p.suffix.lower(), "archivo"), archivo=nombre, titulo=titulo or p.name)
            else:
                return {"error": self._aviso("no_esta").format(origen=origen)}
        self._poner(x)
        return x

    def quitar(self, i: str) -> bool:
        with self._cerrojo:
            lista = self._leer()
            x = next((y for y in lista if y.get("id") == i), None)
            if not x:
                return False
            if x.get("archivo"):
                (self.carpeta / x["archivo"]).unlink(missing_ok=True)
            self._guardar([y for y in lista if y is not x])
        return True

    # ---- servir lo que se enseña ----
    def archivo(self, i: str, ruta: str) -> Path | None:
        """El fichero que hay que servir; None si no existe o si la ruta intenta salirse de la carpeta del proyecto."""
        x = self._item(i)
        if not x:
            return None
        if x.get("archivo"):
            f = self.carpeta / x["archivo"]
            return f if f.is_file() and not ruta else None
        if x.get("tipo") == "proyecto":
            base = Path(x["ruta"]).resolve()
            f = (base / (ruta.replace("\\", "/") or "index.html")).resolve()
            if f.is_dir():
                f = f / "index.html"
            if base not in f.parents and f != base:
                return None
            return f if f.is_file() else None
        return None

    def para_whatsapp(self, i: str) -> dict:
        """Lo que se manda: el archivo tal cual, un proyecto en .zip o, si es una web, su dirección como texto."""
        x = self._item(i)
        if not x:
            return {"error": self._aviso("quitado")}
        if x["tipo"] == "web":
            return {"texto": f"{x['titulo']}: {x['url']}" if x["titulo"] != x["url"] else x["url"]}
        if x["tipo"] == "proyecto":
            base = Path(x["ruta"])
            destino = Path(tempfile.gettempdir()) / f"{''.join(c for c in x['titulo'] if c.isalnum() or c in ' -_').strip() or 'proyecto'}.zip"
            with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
                for f in base.rglob("*"):
                    if f.is_file() and not any(p in (".git", "node_modules", ".venv", "__pycache__") for p in f.relative_to(base).parts):
                        z.write(f, f.relative_to(base))
            return {"ruta": str(destino)}
        return {"ruta": str(self.carpeta / x["archivo"]), "pie": x["titulo"] if x["tipo"] == "pdf" else ""}

    def _aviso(self, clave: str) -> str:
        return AVISOS[self.idioma][clave]


# ---- para todo el programa: lo que se crea o se mira sale solo en el Visualizador del móvil ----
def _carpeta_por_defecto() -> Path:
    from . import config
    return config.DATOS / "visor"


CARPETA = None  # None: datos/visor del programa (las pruebas lo cambian)
IDIOMA = "es"  # lo pone el arranque con el idioma del cliente
TITULOS = {
    "nexo_mira": {"es": "Lo que ha mirado Nexo", "en": "What Nexo looked at", "pt": "O que o Nexo olhou"},
    "claude_mira": {"es": "Lo que ha mirado Claude", "en": "What Claude looked at", "pt": "O que o Claude olhou"},
    "subida": {"es": "Lo que has subido", "en": "What you uploaded", "pt": "O que você enviou"},
}


def titulo(clave: str, extra: str = "") -> str:
    t = TITULOS[clave].get(IDIOMA) or TITULOS[clave]["en"]
    return f"{t}: {extra}" if extra else t


def enviar(origen, titulo: str = "") -> dict | None:
    """Manda una imagen, un PDF o un fichero (ruta o bytes de un JPEG) al Visualizador. Nunca lanza errores: si algo
    falla, el programa sigue igual."""
    try:
        v = Visor(CARPETA or _carpeta_por_defecto())
        if isinstance(origen, (bytes, bytearray)):
            ext = ".png" if bytes(origen[:4]) == b"\x89PNG" else ".jpg"
            return v.mostrar_datos(bytes(origen), ext, titulo)
        if not Path(origen).is_file():
            return None
        return v.mostrar(str(origen), titulo)
    except Exception as e:  # noqa: BLE001 - el Visualizador nunca tira nada
        logging.warning("Visualizador: no se pudo poner (%s)", type(e).__name__)
        return None
