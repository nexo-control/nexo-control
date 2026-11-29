"""Listas (la de la compra, tareas…) guardadas en listas.json."""
import json
from pathlib import Path


def _y(cosas: list) -> str:
    return cosas[0] if len(cosas) == 1 else ", ".join(cosas[:-1]) + " y " + cosas[-1]


def frase(nombre: str, cosas: list) -> str:
    if not cosas:
        return f"La lista {nombre} está vacía."
    return f"En la lista {nombre} tienes: {_y(cosas)}."


class Listas:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)

    def _leer(self) -> dict:
        try:
            d = json.loads(self.ruta.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _guardar(self, d: dict) -> None:
        d = {k: v for k, v in d.items() if v}
        self.ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    def nombres(self) -> list:
        return list(self._leer())

    def ver(self, nombre: str) -> list:
        return self._leer().get(nombre.lower().strip(), [])

    def anadir(self, nombre: str, cosa: str) -> None:
        d = self._leer()
        lista = d.setdefault(nombre.lower().strip(), [])
        if cosa.strip().lower() not in (x.lower() for x in lista):
            lista.append(cosa.strip())
        self._guardar(d)

    def quitar(self, nombre: str, cosa: str) -> bool:
        d = self._leer()
        lista = d.get(nombre.lower().strip(), [])
        nueva = [x for x in lista if x.lower() != cosa.strip().lower()]
        if len(nueva) == len(lista):
            return False
        d[nombre.lower().strip()] = nueva
        self._guardar(d)
        return True

    def vaciar(self, nombre: str) -> None:
        d = self._leer()
        d.pop(nombre.lower().strip(), None)
        self._guardar(d)
