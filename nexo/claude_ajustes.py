"""Modelo y potencia de Claude en VS Code: las órdenes oficiales de Claude Code (/model y /effort) que Nexo escribe en
el chat, y lo que hay puesto ahora (lo guarda el propio Claude Code en ~/.claude/settings.json)."""
import json
from pathlib import Path

AJUSTES = Path.home() / ".claude" / "settings.json"

# Alias oficiales de Claude Code (cada uno es la última versión de su familia) y el nombre que se enseña
MODELOS = {"opus": "Opus 5.5", "sonnet": "Sonnet 5.5", "haiku": "Haiku 5.5", "fable": "Fable 5.2"}
POTENCIAS = ["low", "medium", "high", "xhigh", "max"]
NOMBRES_POTENCIA = {
    "es": ["Baja", "Media", "Alta", "Muy alta", "Máxima"],
    "en": ["Low", "Medium", "High", "Very high", "Maximum"],
    "pt": ["Baixa", "Média", "Alta", "Muito alta", "Máxima"],
}


def orden(tipo: str, valor: str) -> str:
    """La orden que se escribe en el chat. Solo las opciones de la lista (nada de texto libre)."""
    if tipo == "modelo" and valor in MODELOS:
        return f"/model {valor}"
    if tipo == "potencia" and valor in POTENCIAS:
        return f"/effort {valor}"
    raise ValueError(f"Opción no válida: {tipo}={valor!r}")


def _familia(modelo_id: str | None) -> str | None:
    for alias in MODELOS:
        if modelo_id and alias in modelo_id.lower():
            return alias
    return None


def actuales(ruta: Path = AJUSTES, modelo_sesion: str | None = None) -> dict:
    """Modelo y potencia puestos ahora. El modelo, el de la conversación abierta (si se sabe) o el guardado."""
    try:
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    modelo = _familia(modelo_sesion) or _familia(d.get("model"))
    potencia = None
    for clave, ajuste in (d.get("modelSettings") or {}).items():
        if modelo and _familia(clave) == modelo and isinstance(ajuste, dict):
            potencia = ajuste.get("effortLevel") or potencia
    potencia = potencia or d.get("effortLevel")
    return {"modelo": modelo, "potencia": potencia if potencia in POTENCIAS else None}


def opciones(idioma: str = "es") -> dict:
    nombres = NOMBRES_POTENCIA.get(idioma, NOMBRES_POTENCIA["es"])
    return {"modelos": [{"valor": k, "nombre": v} for k, v in MODELOS.items()],
            "potencias": [{"valor": k, "nombre": n} for k, n in zip(POTENCIAS, nombres)]}
