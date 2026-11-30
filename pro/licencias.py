"""Licencias del plan Pro y a qué puerto va cada dirección.

Cada ordenador activado tiene una dirección propia (<id>.<base>) y un puerto en 127.0.0.1 del servidor, donde su
túnel SSH deja la app del móvil. Su llave SSH solo puede abrir ese puerto. Cada hora se pregunta a la plataforma de
cobros si la clave sigue pagada: si no, la dirección deja de responder y la llave deja de entrar.
"""
import re
import secrets
import sqlite3
import time
from pathlib import Path

ACTIVA = "active"
LLAVE_SSH = re.compile(r"^(ssh-ed25519|ecdsa-sha2-nistp256|ssh-rsa) [A-Za-z0-9+/]{60,800}={0,3}( [\w.@+-]{1,64})?$")
ID = re.compile(r"^[a-z0-9]{8,32}$")


class ClaveNoValida(Exception):
    """La clave no existe, no está pagada o ya no admite más ordenadores."""


class Almacen:
    def __init__(self, ruta: Path, base: str, primer_puerto: int = 48001, ultimo_puerto: int = 48999,
                 limite_por_clave: int | None = None):
        self.limite = limite_por_clave  # PayPal no cuenta ordenadores: lo cuenta el almacén
        self.base = base.lower().strip(".")
        self.primer, self.ultimo = primer_puerto, ultimo_puerto
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(ruta), check_same_thread=False)
        self.db.execute("""CREATE TABLE IF NOT EXISTS equipos (
            id TEXT PRIMARY KEY, clave TEXT NOT NULL, instancia TEXT NOT NULL, nombre TEXT NOT NULL,
            llave TEXT NOT NULL UNIQUE, puerto INTEGER NOT NULL UNIQUE, estado TEXT NOT NULL,
            creado REAL NOT NULL, revisado REAL NOT NULL)""")
        self.db.commit()

    # --- activar --------------------------------------------------------------------------------------------------
    def activar(self, clave: str, nombre: str, llave: str, cobros) -> dict:
        llave = (llave or "").strip()
        if "\n" in llave or "\r" in llave or not LLAVE_SSH.match(llave):
            raise ValueError("La llave SSH del ordenador no es válida")
        clave = (clave or "").strip()
        if not clave or len(clave) > 200:
            raise ClaveNoValida("Falta la clave de licencia")
        nombre = (nombre or "Ordenador").strip()[:60]
        fila = self.db.execute("SELECT id, puerto, clave FROM equipos WHERE llave = ?", (llave,)).fetchone()
        if fila and fila[2] == clave:  # el mismo PC otra vez: lo mismo de antes, sin gastar otra activación
            if cobros.validar(clave, self._instancia(fila[0])) != ACTIVA:
                raise ClaveNoValida("La licencia no está activa")
            self._estado(fila[0], ACTIVA)
            return self._respuesta(fila[0], fila[1])
        if self.limite and not fila:
            (usados,) = self.db.execute("SELECT COUNT(*) FROM equipos WHERE clave = ?", (clave,)).fetchone()
            if usados >= self.limite:
                raise ClaveNoValida(f"Esta licencia ya está en {self.limite} ordenadores")
        r = cobros.activar(clave, nombre)
        if r.get("estado") != ACTIVA:
            raise ClaveNoValida("La licencia no está activa")
        puerto = self._puerto_libre()
        nuevo = secrets.token_hex(5)  # 10 caracteres: no se adivina
        ahora = time.time()
        if fila:  # esa llave estaba con otra clave: se queda con la nueva
            self.db.execute("DELETE FROM equipos WHERE id = ?", (fila[0],))
        self.db.execute("INSERT INTO equipos VALUES (?,?,?,?,?,?,?,?,?)",
                        (nuevo, clave, str(r.get("instancia") or ""), nombre, llave, puerto, ACTIVA, ahora, ahora))
        self.db.commit()
        return self._respuesta(nuevo, puerto)

    def _respuesta(self, id_: str, puerto: int) -> dict:
        return {"dominio": f"{id_}.{self.base}", "puerto": puerto}

    def _instancia(self, id_: str) -> str:
        return self.db.execute("SELECT instancia FROM equipos WHERE id = ?", (id_,)).fetchone()[0]

    def _puerto_libre(self) -> int:
        usados = {p for (p,) in self.db.execute("SELECT puerto FROM equipos")}
        for p in range(self.primer, self.ultimo + 1):
            if p not in usados:
                return p
        raise RuntimeError("No quedan puertos libres en el servidor")

    def _estado(self, id_: str, estado: str) -> None:
        self.db.execute("UPDATE equipos SET estado = ?, revisado = ? WHERE id = ?", (estado, time.time(), id_))
        self.db.commit()

    # --- revisar cada cierto tiempo -------------------------------------------------------------------------------
    def revisar(self, cobros) -> list:
        """Pregunta por cada ordenador si su clave sigue pagada. Si la plataforma no contesta, no cambia nada."""
        cambios = []
        for id_, clave, instancia, estado in self.db.execute(
                "SELECT id, clave, instancia, estado FROM equipos").fetchall():
            try:
                nuevo = cobros.validar(clave, instancia)
            except Exception:  # noqa: BLE001 - una caída de la plataforma no deja a nadie sin servicio
                continue
            if nuevo != estado:
                self._estado(id_, nuevo)
                cambios.append((id_, nuevo))
        return cambios

    # --- lo que preguntan Caddy y SSH -----------------------------------------------------------------------------
    def _id_de(self, host: str) -> str | None:
        host = (host or "").lower().split(":")[0].strip(".")
        if not host.endswith("." + self.base):
            return None
        id_ = host[: -len(self.base) - 1]
        return id_ if ID.match(id_) else None

    def puerto_de(self, host: str) -> int | None:
        id_ = self._id_de(host)
        if not id_:
            return None
        fila = self.db.execute("SELECT puerto FROM equipos WHERE id = ? AND estado = ?", (id_, ACTIVA)).fetchone()
        return fila[0] if fila else None

    def permitido(self, host: str) -> bool:
        return self.puerto_de(host) is not None

    def llaves(self) -> str:
        """Las líneas de authorized_keys de los ordenadores al día: cada llave solo abre su puerto."""
        filas = self.db.execute("SELECT puerto, llave FROM equipos WHERE estado = ? ORDER BY puerto", (ACTIVA,))
        return "".join(f'restrict,port-forwarding,permitlisten="127.0.0.1:{p}" {k}\n' for p, k in filas)
