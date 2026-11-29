"""El chat de Claude en VS Code, visto y manejado desde Nexo.

- Leer: cada conversación de VS Code se guarda en ~/.claude/projects/<carpeta>/<id>.jsonl (una línea por
  mensaje, con «entrypoint»: «claude-vscode»). Se sigue la más reciente y se convierte en eventos sencillos.
- Escribir: se pone VS Code delante, se pulsa el atajo que pone el cursor en el chat (ATAJO, que se añade a los
  atajos de VS Code con instalar_atajo), se pega el texto, se pulsa Enter y se vuelve a poner Nexo delante.
"""
import ctypes
import json
import logging
import os
import re
import threading
import time
from pathlib import Path

PROYECTOS = Path.home() / ".claude" / "projects"
ATAJO = "ctrl+alt+shift+f9"
ATAJOS_VSCODE = Path(os.environ.get("APPDATA", "")) / "Code" / "User" / "keybindings.json"
_ETIQUETAS = re.compile(r"<(system-reminder|ide_selection|ide_opened_file|ide_diagnostics)>.*?</\1>", re.S)
_ORDEN = re.compile(r"^\s*<(command-name|command-message|local-command-stdout|command-args|bash-input|bash-stdout)>")
MAX_CODIGO = 4000


def _bloques(contenido) -> list:
    if isinstance(contenido, str):
        return [{"type": "text", "text": contenido}]
    return contenido or []


def _de(linea: str) -> dict | None:
    try:
        return json.loads(linea)
    except ValueError:
        return None


def eventos(lineas) -> list:
    """Convierte líneas del fichero de conversación en lo que se enseña en la pantalla."""
    salida = []
    for linea in lineas:
        d = _de(linea) if isinstance(linea, str) else linea
        if not d:
            continue
        tipo = d.get("type")
        if tipo == "ai-title" and d.get("aiTitle"):
            salida.append({"tipo": "titulo", "texto": d["aiTitle"]})
        elif tipo == "user" and not d.get("isMeta") and not d.get("isSidechain"):
            bloques = _bloques((d.get("message") or {}).get("content"))
            if any(b.get("type") == "tool_result" for b in bloques):
                continue  # resultado de una herramienta: Claude sigue trabajando
            texto = " ".join(b.get("text", "") for b in bloques if b.get("type") == "text")
            if _ORDEN.match(texto):
                continue
            texto = _ETIQUETAS.sub("", texto).strip()
            if texto:
                salida.append({"tipo": "tu", "texto": texto})
        elif tipo == "assistant" and not d.get("isSidechain"):
            for b in _bloques((d.get("message") or {}).get("content")):
                if b.get("type") == "text" and b.get("text", "").strip():
                    salida.append({"tipo": "claude", "texto": b["text"].strip()})
                elif b.get("type") == "tool_use":
                    salida.append(_herramienta(b.get("name", ""), b.get("input") or {}))
    return salida


def _herramienta(nombre: str, e: dict) -> dict:
    if nombre in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        texto = e.get("content") or e.get("new_string") or e.get("new_source") or ""
        if not texto and e.get("edits"):
            texto = "\n".join(x.get("new_string", "") for x in e["edits"])
        return {"tipo": "codigo", "fichero": Path(str(e.get("file_path") or e.get("notebook_path") or "")).name,
                "texto": texto[:MAX_CODIGO]}
    detalle = e.get("description") or e.get("pattern") or e.get("file_path") or e.get("query") or e.get("url") or ""
    if nombre == "Read" and detalle:
        detalle = "Leyendo " + Path(str(detalle)).name
    return {"tipo": "herramienta", "texto": str(detalle or nombre)[:200]}


def trabajando(evs: list) -> bool:
    """Claude está trabajando si lo último no es una respuesta suya en texto."""
    utiles = [e for e in evs if e["tipo"] != "titulo"]
    return bool(utiles) and utiles[-1]["tipo"] != "claude"


def modelo(lineas) -> str | None:
    for linea in reversed(list(lineas)):
        d = _de(linea) if isinstance(linea, str) else linea
        if d and d.get("type") == "assistant" and (d.get("message") or {}).get("model"):
            return d["message"]["model"]
    return None


def _es_de_vscode(f: Path) -> bool:
    try:
        with f.open(encoding="utf-8", errors="replace") as h:
            for _, linea in zip(range(60), h):
                if '"entrypoint"' in linea:
                    return '"entrypoint":"claude-vscode"' in linea.replace(" ", "")
    except OSError:
        pass
    return False


def ultima_sesion(carpeta: Path = PROYECTOS, excluir: set | None = None) -> Path | None:
    try:
        ficheros = sorted(Path(carpeta).glob("*/*.jsonl"), key=lambda f: f.stat().st_mtime, reverse=True)
    except OSError:
        return None
    excluir = excluir or set()
    return next((f for f in ficheros[:30] if f.stem not in excluir and _es_de_vscode(f)), None)


def carpeta_de(f: Path) -> str | None:
    try:
        with f.open(encoding="utf-8", errors="replace") as h:
            for linea in h:
                d = _de(linea)
                if d and d.get("cwd"):
                    return d["cwd"]
    except OSError:
        pass
    return None


class Seguidor:
    """Sigue la conversación más reciente de VS Code y da solo lo nuevo."""

    def __init__(self, carpeta: Path = PROYECTOS, excluir=None):
        self.carpeta = Path(carpeta)
        self.excluir = excluir or (lambda: set())  # conversaciones que no son de VS Code (la del propio Nexo)
        self.fichero: Path | None = None
        self.posicion = 0
        self.lineas: list = []  # todas las líneas leídas de la conversación actual

    def leer(self) -> dict:
        f = ultima_sesion(self.carpeta, self.excluir())
        nueva = f is not None and f != self.fichero
        if nueva:
            self.fichero, self.posicion, self.lineas = f, 0, []
        if not self.fichero:
            return {"nueva": False, "eventos": [], "fichero": None}
        try:
            with self.fichero.open("rb") as h:
                h.seek(self.posicion)
                trozo = h.read()
        except OSError:
            return {"nueva": nueva, "eventos": [], "fichero": str(self.fichero)}
        fin = trozo.rfind(b"\n")
        if fin < 0:
            return {"nueva": nueva, "eventos": [], "fichero": str(self.fichero)}
        self.posicion += fin + 1
        nuevas = trozo[:fin].decode("utf-8", errors="replace").splitlines()
        self.lineas.extend(x for x in nuevas if x.strip())
        return {"nueva": nueva, "eventos": eventos(nuevas), "fichero": str(self.fichero)}

    def todo(self) -> list:
        return eventos(self.lineas)

    def modelo(self) -> str | None:
        return modelo(self.lineas[-200:])


# --- ventanas y teclado ---

def ventana_vscode(lista: list, carpeta: str | None) -> dict | None:
    code = [v for v in lista if v["proceso"].lower() == "code.exe" and v["titulo"].endswith("Visual Studio Code")]
    if carpeta:
        nombre = Path(carpeta).name.lower()
        for v in code:
            if f" - {nombre} - " in f" - {v['titulo'].lower()}":
                return v
    return code[0] if code else None


def ventana_nexo(lista: list) -> dict | None:
    return next((v for v in lista if v["titulo"] == "Nexo"), None)


def instalar_atajo(ruta: Path = ATAJOS_VSCODE) -> bool:
    """Añade a VS Code el atajo que pone el cursor en el chat de Claude (si no está ya). Devuelve si lo añadió."""
    entrada = {"key": ATAJO, "command": "claude-vscode.focus"}
    lista = []
    if ruta.exists():
        texto = ruta.read_text(encoding="utf-8")
        if '"claude-vscode.focus"' in texto and ATAJO in texto:
            return False
        sin_comentarios = re.sub(r"^\s*//.*$", "", texto, flags=re.M)
        try:
            lista = json.loads(sin_comentarios or "[]")
        except ValueError:
            logging.error("No se pudo leer %s: no se toca", ruta)
            return False
        (ruta.with_suffix(".json.antes-nexo")).write_text(texto, encoding="utf-8")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(lista + [entrada], indent=2), encoding="utf-8")
    return True


def _portapapeles(texto: str | None = None) -> str | None:
    """Lee (texto=None) o pone texto en el portapapeles de Windows."""
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.GetClipboardData.restype = ctypes.c_void_p
    u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    CF_UNICODETEXT = 13
    for _ in range(10):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return None
    try:
        if texto is None:
            h = u.GetClipboardData(CF_UNICODETEXT)
            if not h:
                return None
            p = k.GlobalLock(h)
            try:
                return ctypes.wstring_at(p)
            finally:
                k.GlobalUnlock(h)
        u.EmptyClipboard()
        datos = ctypes.create_unicode_buffer(texto)
        h = k.GlobalAlloc(0x0042, ctypes.sizeof(datos))
        p = k.GlobalLock(h)
        ctypes.memmove(p, datos, ctypes.sizeof(datos))
        k.GlobalUnlock(h)
        u.SetClipboardData(CF_UNICODETEXT, h)
        return texto
    finally:
        u.CloseClipboard()


def ventana_a_devolver(anterior: int | None, vscode_hwnd: int) -> int | None:
    """Tras escribir en VS Code se vuelve a la ventana que la persona estaba usando (nunca se saca Nexo por su cuenta)."""
    return anterior if anterior and anterior != vscode_hwnd else None


def enviar(texto: str, carpeta: str | None, idioma: str = "es") -> str | None:
    """Escribe el texto en el chat de Claude de VS Code. Devuelve None si todo fue bien o el motivo del fallo."""
    import keyboard

    from . import ventanas
    lista = ventanas.listar()
    v = ventana_vscode(lista, carpeta)
    if not v:
        from . import frases
        return frases.f(idioma, "vscode_cerrado")
    delante = ventanas.user32.GetForegroundWindow()
    anterior = _portapapeles()
    try:
        ventanas._primer_plano(v["hwnd"])
        time.sleep(0.9)
        for _ in range(2):  # el atajo solo pone el cursor en el chat: repetirlo no hace daño y evita fallos
            keyboard.send(ATAJO)
            time.sleep(0.4)
        keyboard.send("ctrl+a")  # que no se mezcle con algo a medio escribir
        keyboard.send("backspace")
        _portapapeles(texto)
        keyboard.send("ctrl+v")
        time.sleep(0.3)
        keyboard.send("enter")
        time.sleep(0.4)
    finally:
        if anterior is not None:
            _portapapeles(anterior)
        volver = ventana_a_devolver(delante, v["hwnd"])
        if volver:
            ventanas._primer_plano(volver)
    return None


class Puente:
    """Lo que el servidor necesita de VS Code y de la cuenta de Claude."""

    def __init__(self, carpeta: Path = PROYECTOS, marca_lector: Path | None = None, excluir=None, idioma: str = "es",
                 refrescar=None):
        from . import cuenta as _cuenta
        self._cuenta = _cuenta
        self._refrescar = refrescar      # pide a Claude Code que actualice el uso guardado (claude -p /usage)
        self._proximo_refresco = 0.0
        self.idioma = idioma
        self.seguidor = Seguidor(carpeta, excluir)
        self.marca_lector = marca_lector

    def callar_lector(self, texto: str) -> None:
        """Orden mandada desde el móvil: el Lector de Pantalla no lee en el PC la respuesta (ya la lee el móvil).
        El Lector borra la marca cuando Claude termina de contestar esa orden."""
        if not self.marca_lector or not self.seguidor.fichero:
            return
        try:
            self.marca_lector.write_text(json.dumps({"sesion": self.seguidor.fichero.stem, "texto": texto,
                                                     "momento": time.time()}, ensure_ascii=False), encoding="utf-8")
        except OSError:
            logging.exception("No se pudo avisar al Lector")

    def leer(self) -> dict:
        return self.seguidor.leer()

    def todo(self) -> list:
        return self.seguidor.todo()

    def modelo(self) -> str | None:
        return self.seguidor.modelo()

    def enviar(self, texto: str) -> str | None:
        carpeta = carpeta_de(self.seguidor.fichero) if self.seguidor.fichero else None
        return enviar(texto, carpeta, self.idioma)

    def cuenta(self) -> dict | None:
        return self._cuenta.leer_cuenta()

    def uso(self) -> dict:
        # Solo lo que el propio Claude Code guardó en ~/.claude.json (nunca se usa la sesión de Claude del cliente)
        ahora = time.time()
        edad = self._cuenta.edad_uso_guardado()
        if self._refrescar and (edad is None or edad > 5) and ahora >= self._proximo_refresco:
            self._proximo_refresco = ahora + 5 * 60  # como mucho cada 5 minutos, en segundo plano
            threading.Thread(target=self._refrescar, daemon=True, name="uso-claude").start()
        mejor = (ahora - edad * 60, self._cuenta.leer_uso_guardado()) if edad is not None else (0, None)
        r = self._cuenta.resumen_uso(mejor[1], idioma=self.idioma)
        r["hora"] = time.strftime("%H:%M", time.localtime(mejor[0])) if mejor[0] else None
        return r
