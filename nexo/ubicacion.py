"""Dónde está el ordenador, para que el tiempo sea el de su zona y no el de una ciudad fija.

La posición la da Windows (su servicio de ubicación: Wi-Fi o GPS). El nombre del sitio sale de OpenStreetMap
(Nominatim), al que solo va la posición redondeada a unos 1 km. Se repasa cada 3 horas: si el portátil viaja, el
tiempo cambia con él. Si Windows no da la ubicación (desactivada), se queda la ciudad elegida al configurar.
No se escribe en config.json: la última posición conocida va en datos/ubicacion.json.
"""
import json
import logging
import math
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

CADA = 3 * 3600
MOVIDO_KM = 3  # por debajo, es el mismo sitio: no se vuelve a pedir el nombre
AGENTE = "NexoControl/1.0 (+https://getnexocontrol.com)"
_PS = (
    "Add-Type -AssemblyName System.Device;"
    "$w = New-Object System.Device.Location.GeoCoordinateWatcher;"
    "$w.Start($false) | Out-Null; $i = 0;"
    "while ($w.Status -ne 'Ready' -and $w.Permission -ne 'Denied' -and $i -lt 60) { Start-Sleep -Milliseconds 250; $i++ };"
    "$p = $w.Position.Location;"
    "if ($w.Permission -ne 'Denied' -and -not $p.IsUnknown) {"
    " [string]::Format([Globalization.CultureInfo]::InvariantCulture, '{0} {1}', $p.Latitude, $p.Longitude) };"
    "$w.Stop()"
)


def posicion_windows() -> tuple | None:
    """(latitud, longitud) del servicio de ubicación de Windows, o None si está desactivado o no sabe."""
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS], capture_output=True,
                           text=True, timeout=30, creationflags=0x08000000)
        lat, lon = (float(x) for x in r.stdout.split())
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        return None
    return lat, lon


def nombre_osm(lat: float, lon: float, idioma: str) -> str:
    """Ciudad (o pueblo) de esa posición según OpenStreetMap; «» si no contesta."""
    q = urllib.parse.urlencode({"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 10, "accept-language": idioma})
    pedido = urllib.request.Request(f"https://nominatim.openstreetmap.org/reverse?{q}", headers={"User-Agent": AGENTE})
    try:
        with urllib.request.urlopen(pedido, timeout=10) as r:
            d = json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return ""
    a = d.get("address") or {}
    for k in ("city", "town", "village", "municipality", "county", "state"):
        if a.get(k):
            return str(a[k])[:60]
    return str(d.get("name") or "")[:60]


def _km(a: dict, lat: float, lon: float) -> float:
    if a.get("lat") is None or a.get("lon") is None:
        return float("inf")
    dlat, dlon = math.radians(lat - a["lat"]), math.radians(lon - a["lon"])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat)) * math.cos(math.radians(a["lat"])) * math.sin(dlon / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


class Ubicacion:
    def __init__(self, cfg: dict, carpeta: Path, posicion=posicion_windows, nombre=nombre_osm):
        self.cfg, self.fichero = cfg, Path(carpeta) / "ubicacion.json"
        self._posicion, self._nombre = posicion, nombre
        if self._activa():
            try:  # al arrancar, la última conocida (sin esperar a Windows)
                d = json.loads(self.fichero.read_text(encoding="utf-8"))
                if d.get("lat") is not None:
                    self.cfg["ciudad"] = {"nombre": d.get("nombre", ""), "lat": d["lat"], "lon": d["lon"]}
            except (OSError, ValueError):
                pass

    def _activa(self) -> bool:
        return self.cfg.get("ciudad_auto", True) is not False

    def actualizar(self) -> bool:
        """True si ha puesto la ubicación de ahora."""
        if not self._activa():
            return False
        p = self._posicion()
        if not p:
            return False
        lat, lon = round(p[0], 2), round(p[1], 2)
        actual = self.cfg.get("ciudad") or {}
        if _km(actual, lat, lon) < MOVIDO_KM and actual.get("nombre"):
            return True  # sigue en el mismo sitio
        nombre = self._nombre(lat, lon, self.cfg.get("idioma", "en")) or ""
        self.cfg["ciudad"] = {"nombre": nombre, "lat": lat, "lon": lon}
        try:
            self.fichero.parent.mkdir(parents=True, exist_ok=True)
            self.fichero.write_text(json.dumps({**self.cfg["ciudad"], "momento": time.time()}, ensure_ascii=False),
                                    encoding="utf-8")
        except OSError:
            pass
        logging.info("Ubicación puesta para el tiempo: %s", nombre or "sin nombre")
        return True

    def arrancar(self) -> None:
        def bucle():
            while True:
                try:
                    self.actualizar()
                except Exception:  # noqa: BLE001 - nunca tira el programa
                    logging.exception("Ubicación: fallo")
                time.sleep(CADA)
        threading.Thread(target=bucle, daemon=True, name="ubicacion").start()
