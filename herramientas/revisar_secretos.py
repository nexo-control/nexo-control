"""Vigilante de secretos: impide que se guarde (commit) o se suba nada con claves, contraseñas o llaves privadas.

    python herramientas/revisar_secretos.py            revisa lo que se va a guardar (lo usa el gancho pre-commit)
    python herramientas/revisar_secretos.py --todo     revisa todos los ficheros del repositorio

Sale con error (y no deja guardar) si encuentra algo. Nunca imprime el secreto: solo el fichero, la línea y el tipo.
"""
import re
import subprocess
import sys

FICHEROS_PROHIBIDOS = re.compile(r"(^|/)(\.env[^/]*|[^/]*\.env|[^/]*\.pem|[^/]*\.key|[^/]*\.p12|[^/]*\.pfx|id_(rsa|ed25519|ecdsa)[^/]*"
                                 r"|\.ssh/.*|\.jarvis/.*|credentials[^/]*\.json|\.credentials\.json|config\.json)$", re.I)
PATRONES = [
    ("clave de Anthropic", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("clave de OpenAI u otra sk-", re.compile(r"\bsk-[A-Za-z0-9]{32,}")),
    ("token de GitHub", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}")),
    ("clave de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("clave de Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("llave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("token Bearer escrito", re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{30,}")),
    ("contraseña de aplicación de Google",
     re.compile(r"(?i)(clave|password|contrase|app)[^\n]{0,40}\b(?!x{4})[a-z]{4} (?!x{4})[a-z]{4} [a-z]{4} [a-z]{4}\b")),
    ("clave asignada en el código", re.compile(r"(?i)(api[_-]?key|secret|token|password|contrase(ñ|n)a)\s*[:=]\s*['\"][^'\"\s]{16,}['\"]")),
]
def _personales() -> list:
    """Datos personales del dueño que nunca se publican: ~/.jarvis/no_publicar.txt (fuera del proyecto)."""
    from pathlib import Path
    try:
        lineas = (Path.home() / ".jarvis" / "no_publicar.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [l.strip().lower() for l in lineas if l.strip() and not l.startswith("#")]


PERSONALES = _personales()
PERMITIDOS = ("tests/", "herramientas/revisar_secretos.py")  # ejemplos falsos en pruebas y este propio fichero


def _git(*args) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def revisar(nombre: str, texto: str) -> list:
    problemas = []
    if FICHEROS_PROHIBIDOS.search(nombre.replace("\\", "/")):
        problemas.append((nombre, 0, "fichero que no debe subirse nunca"))
    bajo = texto.lower()
    for dato in PERSONALES:
        if dato in bajo:
            problemas.append((nombre, 0, "un dato personal de la lista privada"))
            break
    if nombre.startswith(PERMITIDOS):
        return problemas
    for n, linea in enumerate(texto.splitlines(), 1):
        for tipo, patron in PATRONES:
            if patron.search(linea):
                problemas.append((nombre, n, tipo))
    return problemas


def main(args: list) -> int:
    if "--todo" in args:
        nombres = [f for f in _git("ls-files").splitlines() if f]
        leer = lambda f: open(f, encoding="utf-8", errors="replace").read()  # noqa: E731
    else:
        nombres = [f for f in _git("diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if f]
        leer = lambda f: _git("show", f":{f}")  # noqa: E731
    problemas = []
    for f in nombres:
        try:
            problemas += revisar(f, leer(f))
        except (OSError, UnicodeError):
            continue
    for f, n, tipo in problemas:
        print(f"BLOQUEADO: {f}{':' + str(n) if n else ''} parece contener: {tipo}")
    if problemas:
        print("No se guarda nada. Quita el secreto (va en ~/.jarvis, nunca en el proyecto) y vuelve a intentarlo.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
