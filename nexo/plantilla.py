"""Las instrucciones del cerebro son una plantilla (instrucciones.md) con huecos que se rellenan con los datos de cada
instalación (idioma, ciudad, carpetas, navegador, palabra de activación). Se escriben en datos/instrucciones.md."""
from pathlib import Path

IDIOMAS = {"es": "Spanish", "en": "English", "pt": "Portuguese", "fr": "French", "de": "German", "it": "Italian"}
CARPETAS = [("escritorio", "Desktop"), ("documentos", "Documents"), ("descargas", "Downloads"),
            ("imagenes", "Pictures"), ("musica", "Music"), ("videos", "Videos")]


def huecos(cfg: dict) -> dict:
    carpetas = cfg.get("carpetas") or {}
    lineas = [f"- {nombre}: {carpetas[clave]}" for clave, nombre in CARPETAS if carpetas.get(clave)]
    return {
        "LANGUAGE": IDIOMAS.get(cfg.get("idioma", "en"), "English"),
        "CITY": ((cfg.get("ciudad") or {}).get("nombre") or "(not set)"),
        "FOLDERS": "\n".join(lineas) or "- (use the Windows user folders)",
        "BROWSER": cfg.get("navegador") or "the default browser",
        "HOTWORD": (cfg.get("palabra") or "nexo").capitalize(),
    }


def generar(cfg: dict, base: Path, salida: Path) -> Path:
    texto = Path(base).read_text(encoding="utf-8")
    for clave, valor in huecos(cfg).items():
        texto = texto.replace("{{" + clave + "}}", valor)
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    return salida
