"""La cuenta de Claude y cuánto uso queda (lo mismo que «Account & Usage» de VS Code).

- Cuenta: ~/.claude.json («oauthAccount»), sin claves.
- Uso: solo el último uso que el propio Claude Code dejó guardado en ~/.claude.json. El producto NUNCA usa ni toca
  el inicio de sesión de Claude del cliente (condiciones de Anthropic: code.claude.com/docs/en/legal-and-compliance).
"""
import json
import time
from datetime import datetime, timedelta, tzinfo
from pathlib import Path

CLAUDE_JSON = Path.home() / ".claude.json"

_PLANES = {"claude_pro": "Claude Pro", "claude_max": "Claude Max", "claude_team": "Claude Team",
           "claude_enterprise": "Claude Enterprise", "claude_free": "Claude Free", "pro": "Claude Pro", "max": "Claude Max"}
_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]


def _json(ruta: Path) -> dict | None:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def nombre_plan(tipo: str | None) -> str:
    if not tipo:
        return "Desconocido"
    return _PLANES.get(tipo, tipo.replace("_", " ").title())


def leer_cuenta(ruta: Path = CLAUDE_JSON) -> dict | None:
    d = _json(ruta)
    oa = (d or {}).get("oauthAccount")
    if not oa:
        return None
    return {"metodo": "Claude AI", "correo": oa.get("emailAddress"), "nombre": oa.get("displayName"),
            "organizacion": oa.get("organizationName"), "plan": nombre_plan(oa.get("organizationType"))}


def leer_uso_guardado(ruta: Path = CLAUDE_JSON) -> dict | None:
    d = _json(ruta)
    return ((d or {}).get("cachedUsageUtilization") or {}).get("utilization")


def edad_uso_guardado(ruta: Path = CLAUDE_JSON) -> float | None:
    """Minutos desde que Claude Code guardó el uso (None si no hay)."""
    d = _json(ruta)
    ms = ((d or {}).get("cachedUsageUtilization") or {}).get("fetchedAtMs")
    return (time.time() * 1000 - ms) / 60000 if ms else None


def orden_refrescar(ejecutable: list) -> list:
    """`claude -p /usage`: el PROPIO Claude Code pide el uso con su sesión y lo guarda en ~/.claude.json (sin gastar:
    es una orden suya, no una pregunta). Así Nexo nunca toca la sesión de Claude."""
    return [*ejecutable, "-p", "/usage", "--no-session-persistence"]


def refrescar(ejecutable: list, entorno: dict | None = None) -> bool:
    import subprocess
    try:
        r = subprocess.run(orden_refrescar(ejecutable), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=90, env=entorno, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _cuando(iso: str, ahora: datetime, zona: tzinfo | None, idioma: str = "es") -> str:
    from . import frases
    idioma = frases.idioma_de(idioma)
    fin = (datetime.fromisoformat(iso) + timedelta(seconds=30)).astimezone(zona).replace(second=0, microsecond=0)
    hoy = ahora.astimezone(zona).date()
    hora = fin.strftime("%H:%M")
    dias = (fin.date() - hoy).days
    if dias == 0:
        return frases.f(idioma, "hoy", hora=hora)
    if dias == 1:
        return frases.f(idioma, "manana", hora=hora)
    return frases.f(idioma, "otro_dia", dia=frases.DIAS[idioma][fin.weekday()], d=fin.day,
                    mes=frases.MESES[idioma][fin.month - 1], hora=hora)


def resumen_uso(util: dict | None, ahora: datetime | None = None, zona: tzinfo | None = None, idioma: str = "es") -> dict:
    ahora = ahora or datetime.now().astimezone()
    r = {}
    for clave, nombre in (("five_hour", "sesion"), ("seven_day", "semana")):
        v = (util or {}).get(clave)
        if not v or v.get("utilization") is None:
            r[nombre] = None
            continue
        if v.get("resets_at") and datetime.fromisoformat(v["resets_at"]) <= ahora:
            # el dato guardado es de antes de renovarse: el porcentaje ya no vale (empieza de cero)
            r[nombre] = {"pct": 0, "renueva": "", "renovada": True}
            continue
        r[nombre] = {"pct": round(v["utilization"]),
                     "renueva": _cuando(v["resets_at"], ahora, zona, idioma) if v.get("resets_at") else ""}
    return r


def frase_uso(r: dict, idioma: str = "es") -> str:
    from . import frases
    partes = []
    for clave, nombre in (("sesion", "uso_sesion"), ("semana", "uso_semana")):
        d = r.get(clave)
        if d and d.get("renovada"):
            partes.append(frases.f(idioma, nombre + "_renovada"))
        elif d:
            partes.append(frases.f(idioma, nombre, pct=d["pct"], cuando=d["renueva"]))
    return (". ".join(p[0].upper() + p[1:] for p in partes) + ".") if partes else frases.f(idioma, "uso_nada")
