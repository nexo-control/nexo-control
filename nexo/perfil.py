"""Datos del cliente para rellenar altas y formularios por él (paso 7 del instalador). Nunca una tarjeta.

Se guardan cifrados con su cuenta de Windows en ~/.jarvis/perfil.dat y no salen del ordenador.
  python -m nexo.perfil ver      (para que Nexo los use al rellenar un formulario)
"""
import json
import sys
from pathlib import Path

from .secreto import dpapi

FICHERO = Path.home() / ".jarvis" / "perfil.dat"
CAMPOS = ("nombre", "apellidos", "correo", "telefono", "nacimiento", "documento", "direccion", "ciudad",
          "codigo_postal", "provincia", "pais", "empresa")
LARGO = 200


def limpiar(datos: dict) -> dict:
    """Solo los campos conocidos, como texto corto y sin saltos de línea. Nada de tarjetas aunque lleguen."""
    fuera = {}
    for k in CAMPOS:
        v = " ".join(str((datos or {}).get(k) or "").split())[:LARGO]
        if v:
            fuera[k] = v
    return fuera


def guardar(datos: dict, fichero: Path = None) -> dict:
    f = Path(fichero or FICHERO)
    d = limpiar(datos)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(dpapi(json.dumps(d, ensure_ascii=False).encode("utf-8"), True))
    return d


def leer(fichero: Path = None) -> dict:
    f = Path(fichero or FICHERO)
    if not f.exists():
        return {}
    try:
        return json.loads(dpapi(f.read_bytes(), False).decode("utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    d = leer()
    print("\n".join(f"{k}: {v}" for k, v in d.items()) or "no details saved")


if __name__ == "__main__":
    main()
