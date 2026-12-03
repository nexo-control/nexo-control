"""Datos para la pestaña Utilidades de la pantalla del PC: reloj, tiempo, velocidad de internet, gráfica, procesos,
discos, red, aparatos conectados, tiempo encendido, agenda y listas. Todo real; si algo no se puede medir, va vacío."""
import json
import re
import socket
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

import psutil

from . import tiempo as tiempo_mod

MAX_VELOCIDAD = 30
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_ARP = re.compile(r"^\s*(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})\s+(\S+)", re.M)


def leer_arp(salida: str) -> list:
    """Aparatos vistos en la red (tabla ARP de Windows); solo los dinámicos, que son los de verdad."""
    vistos = []
    for ip, mac, tipo in _ARP.findall(salida):
        if tipo.lower().startswith(("din", "dyn")) and not ip.endswith(".255"):
            vistos.append({"ip": ip, "mac": mac.lower().replace("-", ":")})
    return vistos


def _aparatos() -> list:
    try:
        r = subprocess.run(["arp", "-a"], capture_output=True, timeout=10, creationflags=SIN_VENTANA)
        return leer_arp(r.stdout.decode("cp850", errors="replace"))
    except (OSError, subprocess.SubprocessError):
        return []


def nombre_windows(producto: str, build: int, version: str = "") -> str:
    """El registro dice «Windows 10» también en Windows 11: lo que manda es el número de compilación (22000 o más)."""
    nombre = producto.replace("Windows 10", "Windows 11") if build >= 22000 else producto
    return f"{nombre} {version}".strip()


def _sistema() -> dict:
    """Qué ordenador es: Windows y su versión, procesador, tarjeta gráfica y nombre del equipo (no cambia: se lee una vez)."""
    d = {"nombre": socket.gethostname()}
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
            def leer(n):
                return str(winreg.QueryValueEx(k, n)[0])
            try:
                version = leer("DisplayVersion")
            except OSError:
                version = ""
            d["so"] = nombre_windows(leer("ProductName"), int(leer("CurrentBuildNumber")), version)
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            d["cpu"] = " ".join(str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).split())
    except (OSError, ValueError, ImportError):
        pass
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-CimInstance Win32_VideoController | Select-Object -First 1).Name"],
                           capture_output=True, text=True, timeout=20, creationflags=SIN_VENTANA)
        if r.stdout.strip():
            d["grafica"] = r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return d


def _grafica() -> dict | None:
    """Uso de la gráfica (motor 3D) y memoria dedicada, con los contadores de Windows (sirve para AMD y NVIDIA)."""
    orden = ("$u=(Get-Counter '\\GPU Engine(*engtype_3D)\\Utilization Percentage' -EA SilentlyContinue).CounterSamples"
             " | Measure-Object CookedValue -Sum | % Sum;"
             "$m=(Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage' -EA SilentlyContinue).CounterSamples"
             " | Measure-Object CookedValue -Maximum | % Maximum;"
             "@{uso=$u;mem=$m} | ConvertTo-Json -Compress")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", orden], capture_output=True, text=True,
                           timeout=20, creationflags=SIN_VENTANA)
        d = json.loads(r.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if d.get("uso") is None and d.get("mem") is None:
        return None
    return {"uso": round(min(float(d.get("uso") or 0), 100), 1), "memoria_mb": round(float(d.get("mem") or 0) / 1e6)}


_CIELOS = {"es": tiempo_mod._CIELO, "en": tiempo_mod._CIELO_EN, "pt": tiempo_mod._CIELO_PT}


def resumir_tiempo(datos: dict, ciudad: str, ahora: str | None = None, idioma: str = "es") -> dict:
    c, h, d = datos["current"], datos["hourly"], datos["daily"]
    ahora = (ahora or datetime.now().strftime("%Y-%m-%dT%H:%M"))[:13]
    ini = next((i for i, t in enumerate(h["time"]) if t[:13] >= ahora), 0)
    horas = [{"hora": h["time"][i][11:16], "temp": round(h["temperature_2m"][i]),
              "lluvia": (h.get("precipitation_probability") or [None] * len(h["time"]))[i]}
             for i in range(ini, min(ini + 12, len(h["time"])))]
    return {"temp": round(c["temperature_2m"]), "cielo": _CIELOS.get(idioma, tiempo_mod._CIELO_EN).get(c.get("weather_code"), ""),
            "codigo": c.get("weather_code"), "viento": round(c.get("wind_speed_10m") or 0),
            "humedad": c.get("relative_humidity_2m"), "max": round(d["temperature_2m_max"][0]),
            "min": round(d["temperature_2m_min"][0]),
            "sol": [d["sunrise"][0][11:16], d["sunset"][0][11:16]] if d.get("sunrise") else None, "horas": horas}


def _consultar_tiempo(lat: float, lon: float) -> dict | None:
    q = {"latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 2,
         "current": "temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m",
         "hourly": "temperature_2m,precipitation_probability",
         "daily": "temperature_2m_max,temperature_2m_min,sunrise,sunset"}
    try:
        with urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q), timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return None


class Utilidades:
    def __init__(self, cfg: dict, carpeta: Path):
        self.cfg, self.carpeta = cfg, Path(carpeta)
        self._cache: dict = {}
        self._red = {"t": None, "rx": 0, "tx": 0}
        self._procs: dict = {}
        self._midiendo = threading.Lock()
        self._leyendo: set = set()

    def _fondo(self, clave: str, segundos: float, fn):
        """Lo lento (gráfica, aparatos, tiempo) se lee en otro hilo: se devuelve lo último que hay sin esperar."""
        t, v = self._cache.get(clave, (0.0, None))
        if time.monotonic() - t > segundos and clave not in self._leyendo:
            self._leyendo.add(clave)

            def leer():
                try:
                    self._cache[clave] = (time.monotonic(), fn())
                finally:
                    self._leyendo.discard(clave)
            threading.Thread(target=leer, daemon=True, name=f"util-{clave}").start()
        return v

    def _cacheado(self, clave: str, segundos: float, fn):
        t, v = self._cache.get(clave, (0.0, None))
        if time.monotonic() - t > segundos or clave not in self._cache:
            v = fn()
            self._cache[clave] = (time.monotonic(), v)
        return v

    # ---- ordenador ----
    def _red_ahora(self) -> dict:
        c, ahora, a = psutil.net_io_counters(), time.monotonic(), self._red
        baj = sub = 0.0
        if a["t"] is not None:
            dt = max(ahora - a["t"], 0.001)
            baj, sub = (c.bytes_recv - a["rx"]) / dt / 1024, (c.bytes_sent - a["tx"]) / dt / 1024
        a.update(t=ahora, rx=c.bytes_recv, tx=c.bytes_sent)
        return {"bajada_kbs": round(max(baj, 0), 1), "subida_kbs": round(max(sub, 0), 1),
                "total_bajado_gb": round(c.bytes_recv / 1e9, 2), "total_subido_gb": round(c.bytes_sent / 1e9, 2)}

    def _procesos_cpu(self, n: int = 6) -> list:
        """Los que más procesador gastan (la primera vez salen a 0: psutil necesita dos medidas)."""
        vivos, lista, nucleos = {}, [], psutil.cpu_count() or 1
        for p in psutil.process_iter():
            if not p.pid:  # «System Idle Process»
                continue
            p = self._procs.get(p.pid, p)  # el mismo objeto de la vez anterior, para que mida la diferencia
            vivos[p.pid] = p
            try:
                with p.oneshot():
                    lista.append({"nombre": p.name(), "cpu": round(p.cpu_percent(None) / nucleos, 1),
                                  "ram_mb": round(p.memory_info().rss / 1e6)})
            except psutil.Error:
                continue
        self._procs = vivos
        return sorted(lista, key=lambda x: (x["cpu"], x["ram_mb"]), reverse=True)[:n]

    def _discos(self) -> list:
        from . import sistema
        return sistema._discos()

    def _bateria(self) -> dict | None:
        b = psutil.sensors_battery()
        return {"pct": round(b.percent), "enchufado": b.power_plugged} if b else None

    # ---- tiempo ----
    def _tiempo(self) -> dict | None:
        c = self.cfg.get("ciudad") or {}
        if c.get("lat") is None:
            return None
        d = _consultar_tiempo(c["lat"], c["lon"])
        return resumir_tiempo(d, c.get("nombre", ""), idioma=self.cfg.get("idioma", "en")) if d else None

    # ---- agenda y listas (los mismos ficheros que usa la voz) ----
    def _json(self, nombre: str, vacio):
        try:
            return json.loads((self.carpeta / nombre).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return vacio

    # ---- velocidad de internet ----
    def historial_velocidad(self) -> list:
        h = self._json("velocidad.json", [])
        return h if isinstance(h, list) else []

    def _guardar_velocidad(self, r: dict) -> None:
        h = (self.historial_velocidad() + [r])[-MAX_VELOCIDAD:]
        self.carpeta.mkdir(parents=True, exist_ok=True)
        (self.carpeta / "velocidad.json").write_text(json.dumps(h), encoding="utf-8")

    def medir_velocidad(self) -> dict:
        """Prueba con los servidores de velocidad de Cloudflare (gratis, sin cuenta): ping, bajada (25 MB) y subida (5 MB)."""
        if not self._midiendo.acquire(blocking=False):
            return {"error": "ya se está midiendo"}
        try:
            pings = []
            for _ in range(4):
                t = time.perf_counter()
                try:
                    socket.create_connection(("speed.cloudflare.com", 443), timeout=5).close()
                    pings.append((time.perf_counter() - t) * 1000)
                except OSError:
                    pass
            cab = {"User-Agent": "Nexo"}
            t = time.perf_counter()
            with urllib.request.urlopen(urllib.request.Request(
                    "https://speed.cloudflare.com/__down?bytes=25000000", headers=cab), timeout=60) as r:
                n = len(r.read())
            bajada = n * 8 / 1e6 / (time.perf_counter() - t)
            cuerpo = b"0" * 5_000_000
            t = time.perf_counter()
            urllib.request.urlopen(urllib.request.Request("https://speed.cloudflare.com/__up", data=cuerpo, headers=cab,
                                                          method="POST"), timeout=60).read()
            subida = len(cuerpo) * 8 / 1e6 / (time.perf_counter() - t)
            r = {"bajada_mbps": round(bajada, 1), "subida_mbps": round(subida, 1),
                 "ping_ms": round(min(pings)) if pings else None, "momento": time.time()}
            self._guardar_velocidad(r)
            return r
        except (OSError, ValueError) as e:
            return {"error": f"no se pudo medir: {e}"}
        finally:
            self._midiendo.release()

    # ---- todo junto ----
    def datos(self) -> dict:
        arranque = psutil.boot_time()
        return {
            "nucleos": psutil.cpu_percent(percpu=True),
            "frecuencia_mhz": round(psutil.cpu_freq().current) if psutil.cpu_freq() else None,
            "procesos": self._procesos_cpu(),
            "discos": self._cacheado("discos", 60, self._discos),
            "red": self._red_ahora(),
            "encendido_s": round(time.time() - arranque),
            "encendido_desde": datetime.fromtimestamp(arranque).strftime("%d/%m %H:%M"),
            "bateria": self._bateria(),
            "grafica": self._fondo("grafica", 8, _grafica),
            "aparatos": self._fondo("aparatos", 60, _aparatos),
            "tiempo": self._fondo("tiempo", 900, self._tiempo),
            "agenda": self._json("agenda.json", []),
            "listas": self._json("listas.json", {}),
            "velocidad": self.historial_velocidad(),
            "sistema": self._fondo("sistema", 86400, _sistema),
        }
