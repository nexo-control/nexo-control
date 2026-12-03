"""Copia de seguridad de lo que el cliente ya tenía, antes de que el instalador toque nada (punto 14 del pedido).

Se guarda en %LOCALAPPDATA%\\NexoControl\\copia-seguridad\\<momento>\\:
  vscode\\       sus ajustes de VS Code (Code\\User), sin lo pesado que no se cambia (globalStorage, History…)
  claude\\       su cerebro de Claude (~/.claude), sin las conversaciones ni lo temporal
  claude.json    su ~/.claude.json
  copia.json     qué se copió y la lista de extensiones que tenía

restaurar() lo deja todo como estaba: devuelve sus ficheros, quita lo que se añadió y desinstala las extensiones nuevas.
Las conversaciones y lo pesado no se copian ni se tocan nunca, así que tampoco se pierden al restaurar.
"""
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

NO_COPIAR_VSCODE = {"globalStorage", "workspaceStorage", "History", "logs", "CachedData"}
NO_COPIAR_CLAUDE = {"projects", "file-history", "shell-snapshots", "session-env", "todos", "debug", "cache",
                    "statsig", "telemetry", "backups", "ide", "downloads", "paste-cache"}
SIN_VENTANA = 0x08000000


def _base() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "NexoControl" / "copia-seguridad"


def carpeta_copias() -> Path:
    """Donde el instalador deja las copias (el programa la usa para «Dejarlo como estaba»)."""
    return _base()


def _rutas(casa: Path, appdata: Path) -> dict:
    return {"vscode": appdata / "Code" / "User", "claude": casa / ".claude", "claude_json": casa / ".claude.json",
            "extensiones": casa / ".vscode" / "extensions"}


def _largo(p: Path) -> str:
    """Ruta con el prefijo \\\\?\\ de Windows: sin él, las rutas de más de 260 letras (habilidades con carpetas muy
    hondas) no se pueden copiar."""
    s = str(Path(p).absolute())
    return s if os.name != "nt" or s.startswith("\\\\?\\") else "\\\\?\\" + s


def _copiar_carpeta(origen: Path, destino: Path, fuera: set, prefijo: str = "", fallos: list | None = None) -> list:
    """Copia fichero a fichero. Lo que está en uso o desaparece a mitad (temporales de Claude) se apunta en
    `fallos` («claude/state/x.tmp») y se sigue: un fichero así no puede dejar al cliente sin copia."""
    fallos = [] if fallos is None else fallos
    os.makedirs(_largo(destino), exist_ok=True)
    try:
        hijos = sorted(origen.iterdir())
    except OSError:
        fallos.append(prefijo.rstrip("/"))
        return fallos
    for p in hijos:
        if p.name in fuera:
            continue
        nombre = f"{prefijo}{p.name}"
        if p.is_dir() and not p.is_symlink():
            _copiar_carpeta(p, destino / p.name, set(), nombre + "/", fallos)
        else:
            try:
                shutil.copy2(_largo(p), _largo(destino / p.name))
            except OSError:
                fallos.append(nombre)
    return fallos


def id_extension(carpeta: str) -> str:
    """«anthropic.claude-code-2.1.334-win32-x64» → «anthropic.claude-code»."""
    m = re.match(r"(.+?)-\d+\.\d+", carpeta)
    return m.group(1) if m else carpeta


def hacer(casa: Path | None = None, appdata: Path | None = None, base: Path | None = None, momento: str | None = None):
    """Hace la copia. Devuelve lo apuntado en copia.json, o None si no había ni VS Code ni cerebro que guardar."""
    casa = Path(casa or Path.home())
    appdata = Path(appdata or os.environ.get("APPDATA", str(casa)))
    r = _rutas(casa, appdata)
    if not r["vscode"].is_dir() and not r["claude"].is_dir():
        return None
    carpeta = Path(base or _base()) / (momento or time.strftime("%Y-%m-%d_%H%M%S"))
    carpeta.mkdir(parents=True, exist_ok=True)
    hecho = {"carpeta": str(carpeta), "momento": carpeta.name, "vscode": False, "claude": False, "claude_json": False,
             "extensiones": sorted(p.name for p in r["extensiones"].iterdir() if p.is_dir()) if r["extensiones"].is_dir() else [],
             "no_copiados": []}
    if r["vscode"].is_dir():
        _copiar_carpeta(r["vscode"], carpeta / "vscode", NO_COPIAR_VSCODE, "vscode/", hecho["no_copiados"])
        hecho["vscode"] = True
    if r["claude"].is_dir():
        _copiar_carpeta(r["claude"], carpeta / "claude", NO_COPIAR_CLAUDE, "claude/", hecho["no_copiados"])
        hecho["claude"] = True
    if r["claude_json"].is_file():
        shutil.copy2(r["claude_json"], carpeta / "claude.json")
        hecho["claude_json"] = True
    # copia.json se escribe lo último: si existe, la copia está completa
    (carpeta / "copia.json").write_text(json.dumps(hecho, ensure_ascii=False, indent=2), encoding="utf-8")
    return hecho


def ultima(base: Path | None = None):
    carpeta = Path(base or _base())
    copias = sorted(p for p in carpeta.glob("*/copia.json")) if carpeta.is_dir() else []
    return json.loads(copias[-1].read_text(encoding="utf-8")) if copias else None


def _vaciar(carpeta: Path, salvo: set, guardar: set, prefijo: str) -> None:
    """Quita lo que hay para devolver lo de la copia, menos lo que no se copió (`guardar`, rutas «claude/state/x»):
    eso se queda tal cual, para no perder nunca nada del cliente. Lo que esté en uso tampoco se borra."""
    for p in list(carpeta.iterdir()):
        if p.name in salvo:
            continue
        nombre = f"{prefijo}{p.name}"
        try:
            if p.is_dir() and not p.is_symlink():
                if any(g == nombre or g.startswith(nombre + "/") for g in guardar):
                    _vaciar(p, set(), guardar, nombre + "/")
                else:
                    shutil.rmtree(_largo(p))
            elif nombre not in guardar:
                os.remove(_largo(p))
        except OSError:
            pass


def _code_cli() -> str | None:
    for base, resto in ((os.environ.get("LOCALAPPDATA"), ("Programs", "Microsoft VS Code")), (os.environ.get("PROGRAMFILES"), ("Microsoft VS Code",))):
        if base:
            cmd = Path(base).joinpath(*resto) / "bin" / "code.cmd"
            if cmd.is_file():
                return str(cmd)
    return shutil.which("code")


def _quitar_extension(ident: str) -> None:
    cli = _code_cli()
    if cli:
        subprocess.run([cli, "--uninstall-extension", ident], capture_output=True, timeout=120, creationflags=SIN_VENTANA)


def restaurar(carpeta, casa: Path | None = None, appdata: Path | None = None, quitar_extension=_quitar_extension) -> dict:
    """Deja VS Code y el cerebro como estaban al hacer la copia de `carpeta`."""
    carpeta = Path(carpeta)
    hecho = json.loads((carpeta / "copia.json").read_text(encoding="utf-8"))  # sin copia completa no se borra nada
    casa = Path(casa or Path.home())
    appdata = Path(appdata or os.environ.get("APPDATA", str(casa)))
    r = _rutas(casa, appdata)
    guardar = set(hecho.get("no_copiados", []))
    if hecho["vscode"] and (carpeta / "vscode").is_dir():
        r["vscode"].mkdir(parents=True, exist_ok=True)
        _vaciar(r["vscode"], NO_COPIAR_VSCODE, guardar, "vscode/")
        _copiar_carpeta(carpeta / "vscode", r["vscode"], set())
    if hecho["claude"] and (carpeta / "claude").is_dir():
        r["claude"].mkdir(parents=True, exist_ok=True)
        _vaciar(r["claude"], NO_COPIAR_CLAUDE, guardar, "claude/")
        _copiar_carpeta(carpeta / "claude", r["claude"], set())
    if hecho["claude_json"] and (carpeta / "claude.json").is_file():
        shutil.copy2(carpeta / "claude.json", r["claude_json"])
    quitadas = []
    if r["extensiones"].is_dir():
        antes = {id_extension(n) for n in hecho["extensiones"]}
        for p in sorted(r["extensiones"].iterdir()):
            ident = id_extension(p.name)
            if p.is_dir() and ident not in antes and ident not in quitadas:
                quitar_extension(ident)
                quitadas.append(ident)
    return {"restaurado": hecho["momento"], "extensiones_quitadas": quitadas}
