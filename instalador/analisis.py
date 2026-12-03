"""Análisis del ordenador del cliente (paso 2 del instalador). Solo mira, no cambia nada.

Cada comprobación devuelve {id, grupo, estado, datos}: el estado es «bien», «aviso» (funciona pero justo) o «falta»
(se instala en el paso siguiente) y los datos son números o nombres que la página mete en los textos de su idioma
(textos.json → informe.items). Sin psutil ni nada que haya que instalar: registro de Windows, ctypes y carpetas.
"""
import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
from pathlib import Path

CASA = Path.home()
GRUPOS = ("equipo", "programas", "ia")
COMPROBACIONES = {
    "sistema": "equipo", "procesador": "equipo", "memoria": "equipo", "disco": "equipo", "grafica": "equipo",
    "internet": "equipo",
    "vscode": "programas", "claude": "programas", "python": "programas", "git": "programas", "node": "programas",
    "ffmpeg": "programas",
    "ias": "ia", "cerebro": "ia",
}
INSTALABLES = ("vscode", "claude", "python", "git", "node", "ffmpeg", "cerebro")
MEMORIA_JUSTA, DISCO_JUSTO = 8, 15  # GB: por debajo, aviso
SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW: que no salga una consola negra al preguntar versiones


def _which(nombre: str):
    return shutil.which(nombre)


def _env(nombre: str) -> Path | None:
    v = os.environ.get(nombre)
    return Path(v) if v else None


def _version_de(exe: str, *args: str) -> str:
    try:
        r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=6, creationflags=SIN_VENTANA)
    except (OSError, subprocess.SubprocessError):
        return ""
    m = re.search(r"\d+\.\d+(\.\d+)?", (r.stdout or "") + (r.stderr or ""))
    return m.group(0) if m else ""


def _registro(ruta: str, valor: str) -> str:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ruta) as k:
            return str(winreg.QueryValueEx(k, valor)[0]).strip()
    except OSError:
        return ""


# ---------- equipo ----------

def limpio(nombre: str) -> str:
    """Nombre de procesador o gráfica sin marcas registradas ni frecuencias: «Intel Core i7-4790»."""
    n = re.sub(r"\((R|TM|C)\)", "", nombre, flags=re.I)
    n = re.sub(r"\s*@.*$", "", n)
    n = re.sub(r"\b(CPU|Processor)\b", "", n)
    return re.sub(r"\s+", " ", n).strip()


def _sistema():
    clave = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    nombre = _registro(clave, "ProductName") or "Windows"
    compilacion = _registro(clave, "CurrentBuildNumber")
    if compilacion.isdigit() and int(compilacion) >= 22000:  # Windows 11 sigue diciendo «Windows 10» en el registro
        nombre = nombre.replace("Windows 10", "Windows 11")
    version = _registro(clave, "DisplayVersion")
    texto = f"{nombre} {version}".strip()
    viejo = compilacion.isdigit() and int(compilacion) < 10240
    return ("aviso" if viejo else "bien"), {"nombre": texto}


def _procesador():
    nombre = _registro(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString") or "—"
    nombre = limpio(nombre)
    hilos = os.cpu_count() or 0
    return ("aviso" if 0 < hilos < 4 else "bien"), {"nombre": nombre, "hilos": hilos}


def _memoria_gb() -> float:
    class Estado(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    e = Estado()
    e.dwLength = ctypes.sizeof(Estado)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
    return e.ullTotalPhys / 1024 ** 3


def _memoria():
    gb = _memoria_gb()
    return ("aviso" if gb < MEMORIA_JUSTA - 0.5 else "bien"), {"gb": round(gb)}


def _disco_libre_gb() -> float:
    unidad = os.environ.get("SYSTEMDRIVE", "C:") + "\\"
    return shutil.disk_usage(unidad).free / 1024 ** 3


def _disco():
    gb = _disco_libre_gb()
    return ("aviso" if gb < DISCO_JUSTO else "bien"), {"gb": round(gb)}


def _grafica():
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    nombres = []
    for n in range(6):
        d = _registro(rf"{base}\{n:04d}", "DriverDesc")
        if d and d not in nombres and "Basic" not in d and "Virtual" not in d and "Remote" not in d:
            nombres.append(limpio(d))
    return "bien", {"nombre": " · ".join(nombres) or "—"}


def _internet():
    for anfitrion in ("1.1.1.1", "8.8.8.8"):
        try:
            with socket.create_connection((anfitrion, 443), timeout=3):
                return "bien", {}
        except OSError:
            continue
    return "aviso", {}


# ---------- programas ----------

def _code_exe() -> Path | None:
    for base, resto in ((_env("LOCALAPPDATA"), ("Programs", "Microsoft VS Code")), (_env("PROGRAMFILES"), ("Microsoft VS Code",))):
        if base and (base.joinpath(*resto) / "Code.exe").is_file():
            return base.joinpath(*resto) / "Code.exe"
    return None


def _vscode():
    exe = _code_exe()
    if not exe:
        return "falta", {}
    # VS Code nuevo guarda la versión en una subcarpeta con código (…/fd90a6deb0/resources/app/package.json)
    paquetes = [exe.parent / "resources" / "app" / "package.json", *exe.parent.glob("*/resources/app/package.json")]
    paquetes = sorted((p for p in paquetes if p.is_file()), key=lambda p: p.stat().st_mtime)
    version = ""
    if paquetes:
        try:
            version = json.loads(paquetes[-1].read_text(encoding="utf-8")).get("version", "")
        except (OSError, ValueError):
            pass
    return "bien", {"version": version}


def _extensiones() -> list:
    carpeta = CASA / ".vscode" / "extensions"
    return [p.name for p in carpeta.iterdir() if p.is_dir()] if carpeta.is_dir() else []


def _claude():
    versiones = []
    for nombre in _extensiones():
        m = re.match(r"anthropic\.claude-code-(\d+)\.(\d+)\.(\d+)", nombre)
        if m:
            versiones.append(tuple(int(x) for x in m.groups()))
    if versiones:
        return "bien", {"version": ".".join(map(str, max(versiones))), "donde": "vscode"}
    exe = _which("claude") or next((str(p) for p in (CASA / ".local" / "bin" / "claude.exe",) if p.is_file()), None)
    if exe:
        return "bien", {"version": _version_de(exe, "--version"), "donde": "terminal"}
    return "falta", {}


def _programa(nombres: tuple, carpetas: tuple = ()):
    """Busca un programa en el PATH (sin el atajo falso de la Tienda de Windows) o en carpetas típicas."""
    for n in nombres:
        exe = _which(n)
        if exe and "WindowsApps" not in exe:
            return exe
    for patron in carpetas:
        base, _, resto = patron.partition("/")
        raiz = _env(base)
        if raiz:
            hallados = sorted(raiz.glob(resto))
            if hallados:
                return str(hallados[-1])
    return None


def _python():
    exe = _programa(("python", "py"), ("LOCALAPPDATA/Programs/Python/Python3*/python.exe",))
    return ("bien", {"version": _version_de(exe, "--version")}) if exe else ("falta", {})


def _git():
    exe = _programa(("git",), ("PROGRAMFILES/Git/cmd/git.exe",))
    return ("bien", {"version": _version_de(exe, "--version")}) if exe else ("falta", {})


def _node():
    exe = _programa(("node",), ("PROGRAMFILES/nodejs/node.exe",))
    return ("bien", {"version": _version_de(exe, "--version")}) if exe else ("falta", {})


def _ffmpeg():
    exe = _programa(("ffmpeg",), ("LOCALAPPDATA/Microsoft/WinGet/Links/ffmpeg.exe",))
    return ("bien", {"version": _version_de(exe, "-version")}) if exe else ("falta", {})


# ---------- inteligencias artificiales y cerebro ----------

# nombre → dónde se nota que está: paquete de la Tienda (prefijo), carpeta de programa o extensión de VS Code
IAS = {
    "ChatGPT": {"paquete": "OpenAI.ChatGPT", "extension": "openai.chatgpt-"},
    "Copilot": {"paquete": "Microsoft.Copilot_"},
    "GitHub Copilot": {"extension": "github.copilot"},
    "Claude": {"paquete": "Claude_", "carpeta": ("LOCALAPPDATA/AnthropicClaude",)},
    "Gemini": {"extension": "google.geminicodeassist"},
    "Perplexity": {"paquete": "AI.Perplexity", "carpeta": ("LOCALAPPDATA/Programs/Perplexity",)},
    "Ollama": {"carpeta": ("LOCALAPPDATA/Programs/Ollama",), "orden": "ollama"},
    "LM Studio": {"carpeta": ("LOCALAPPDATA/Programs/LM Studio", "LOCALAPPDATA/Programs/lm-studio")},
    "Cursor": {"carpeta": ("LOCALAPPDATA/Programs/cursor",)},
    "Windsurf": {"carpeta": ("LOCALAPPDATA/Programs/Windsurf",)},
}


def _ias():
    paquetes_dir = (_env("LOCALAPPDATA") or Path("-")) / "Packages"
    paquetes = [p.name for p in paquetes_dir.iterdir()] if paquetes_dir.is_dir() else []
    extensiones = _extensiones()
    hay = []
    for nombre, senal in IAS.items():
        encontrada = (
            ("paquete" in senal and any(p.startswith(senal["paquete"]) for p in paquetes))
            or ("extension" in senal and any(e.startswith(senal["extension"]) for e in extensiones))
            or any((_env(c.partition("/")[0]) or Path("-")).joinpath(c.partition("/")[2]).exists() for c in senal.get("carpeta", ()))
            or ("orden" in senal and _which(senal["orden"]))
        )
        if encontrada:
            hay.append(nombre)
    return "bien", {"lista": ", ".join(hay), "cuantas": len(hay)}


def _cerebro():
    claude = CASA / ".claude"
    habilidades = claude / "skills"
    n = sum(1 for p in habilidades.iterdir() if p.is_dir()) if habilidades.is_dir() else 0
    if not (claude / "CLAUDE.md").is_file() and n == 0:
        return "falta", {}
    return "bien", {"habilidades": n}


_FUNCIONES = {"sistema": _sistema, "procesador": _procesador, "memoria": _memoria, "disco": _disco, "grafica": _grafica,
              "internet": _internet, "vscode": _vscode, "claude": _claude, "python": _python, "git": _git, "node": _node,
              "ffmpeg": _ffmpeg, "ias": _ias, "cerebro": _cerebro}


def comprobar(cual: str) -> dict:
    """Una comprobación. Si algo sale mal, aviso en vez de romper el instalador."""
    grupo = COMPROBACIONES.get(cual, "equipo")
    try:
        estado, datos = _FUNCIONES[cual]()
    except Exception:  # noqa: BLE001 — un PC raro no puede dejar al cliente sin instalador
        estado, datos = "aviso", {}
    return {"id": cual, "grupo": grupo, "estado": estado, "datos": datos}


def resumen(resultados: list) -> dict:
    instalar = [r["id"] for r in resultados if r["id"] in INSTALABLES and r["estado"] == "falta"]
    avisos = [r["id"] for r in resultados if r["estado"] == "aviso"]
    return {"instalar": instalar, "avisos": avisos}
