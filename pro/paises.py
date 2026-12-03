"""País de cada instalación a partir de su IP, con la base gratuita «IP to Country Lite» de DB-IP (CC BY 4.0,
https://db-ip.com), que está en el propio VPS: no se pregunta a nadie de fuera y la IP no se guarda.

La base se descarga y se cambia cada mes con pro/actualizar_paises.sh.
"""
import ipaddress
import logging
import threading
from pathlib import Path


class Paises:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self._lector, self._abierto, self._cerrojo = None, None, threading.Lock()

    def _abrir(self):
        try:
            momento = self.ruta.stat().st_mtime
        except OSError:
            return None
        with self._cerrojo:
            if self._abierto != momento:  # la primera vez o cuando la base se ha actualizado
                try:
                    import maxminddb
                    self._lector, self._abierto = maxminddb.open_database(str(self.ruta)), momento
                except (OSError, ValueError, ImportError) as e:
                    logging.warning("Base de países no disponible (%s)", type(e).__name__)
                    self._lector = None
            return self._lector

    def de(self, ip: str) -> str:
        """Código de dos letras (ES, BR, US…) o «» si no se sabe."""
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            return ""
        lector = self._abrir()
        if not lector:
            return ""
        try:
            r = lector.get(ip) or {}
        except (ValueError, OSError):
            return ""
        codigo = str((r.get("country") or {}).get("iso_code") or "")
        return codigo.upper() if len(codigo) == 2 and codigo.isalpha() else ""
