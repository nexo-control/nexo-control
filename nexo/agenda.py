"""Temporizadores, alarmas y recordatorios (como un Echo Dot).

Se guardan en agenda.json. Claude los apunta con nexo_cli.py (otro proceso) y el servidor los vigila cada segundo:
por eso cada operación vuelve a leer el fichero (es pequeño).
"""
import json
import secrets
from datetime import datetime, timedelta
from pathlib import Path

TIPOS = ("temporizador", "alarma", "recordatorio")


_FRASES = {  # (con texto, sin texto) por tipo
    "es": {"temporizador": ("Se acabó el temporizador: {t}.", "Se acabó el temporizador."),
           "alarma": ("¡Es la hora de tu alarma: {t}!", "¡Es la hora de tu alarma!"),
           "recordatorio": ("Te recuerdo: {t}.", "Tienes un recordatorio.")},
    "en": {"temporizador": ("Timer's up: {t}.", "Timer's up."),
           "alarma": ("It's time for your alarm: {t}!", "It's time for your alarm!"),
           "recordatorio": ("Reminder: {t}.", "You have a reminder.")},
    "pt": {"temporizador": ("O temporizador acabou: {t}.", "O temporizador acabou."),
           "alarma": ("Hora do seu alarme: {t}!", "Hora do seu alarme!"),
           "recordatorio": ("Lembrete: {t}.", "Você tem um lembrete.")},
}


def frase(aviso: dict, idioma: str = "es") -> str:
    t = (aviso.get("texto") or "").strip()
    con, sin = _FRASES.get(idioma, _FRASES["en"]).get(aviso["tipo"], _FRASES.get(idioma, _FRASES["en"])["recordatorio"])
    return con.format(t=t) if t else sin


class Agenda:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)

    def _leer(self) -> list:
        try:
            d = json.loads(self.ruta.read_text(encoding="utf-8"))
            return d if isinstance(d, list) else []
        except (OSError, ValueError):
            return []

    def _guardar(self, lista: list) -> None:
        tmp = self.ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.ruta)

    def anadir(self, tipo: str, cuando: datetime, texto: str, repetir: str | None = None) -> str:
        if tipo not in TIPOS:
            raise ValueError(f"Tipo desconocido: {tipo}")
        lista = self._leer()
        i = secrets.token_hex(3)
        lista.append({"id": i, "tipo": tipo, "cuando": cuando.isoformat(timespec="seconds"),
                      "texto": texto, "repetir": repetir})
        self._guardar(sorted(lista, key=lambda x: x["cuando"]))
        return i

    def listar(self) -> list:
        return self._leer()

    def de_hoy(self, ahora: datetime) -> list:
        return [x for x in self._leer() if datetime.fromisoformat(x["cuando"]).date() == ahora.date()]

    def quitar(self, i: str) -> bool:
        lista = self._leer()
        nueva = [x for x in lista if x["id"] != i]
        if len(nueva) == len(lista):
            return False
        self._guardar(nueva)
        return True

    def vencidos(self, ahora: datetime) -> list:
        lista = self._leer()
        vencidos, quedan = [], []
        for x in lista:
            cuando = datetime.fromisoformat(x["cuando"])
            if cuando > ahora:
                quedan.append(x)
                continue
            vencidos.append(x)
            if x.get("repetir") == "diario":
                while cuando <= ahora:
                    cuando += timedelta(days=1)
                quedan.append(dict(x, cuando=cuando.isoformat(timespec="seconds")))
        if vencidos:
            self._guardar(sorted(quedan, key=lambda x: x["cuando"]))
        return vencidos
