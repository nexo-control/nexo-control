"""Datos del ordenador: uso (psutil), temperaturas (vigilante) y salud de los discos."""
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

import psutil

_SIN_TEMPERATURAS = {"cpu": None, "gpu": None, "discos": {}, "reciente": False}
_red_anterior = {"t": None, "rx": 0, "tx": 0}
_salud_cache = {"t": 0.0, "valor": []}
SEGUNDOS_SALUD = 600


def leer_temperaturas(ruta: Path, ahora: datetime, minutos_max: float = 3) -> dict:
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
        hora = datetime.strptime(datos["hora"], "%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError, KeyError, TypeError):
        return dict(_SIN_TEMPERATURAS, discos={})
    discos = {}
    for nombre, valor in (datos.get("sensores") or {}).items():
        if nombre.endswith("/ Temperature"):
            discos[nombre[: -len("/ Temperature")].strip()] = valor
    return {
        "cpu": datos.get("cpu"),
        "gpu": datos.get("grafica"),
        "discos": discos,
        "reciente": abs((ahora - hora).total_seconds()) <= minutos_max * 60,
    }


def _discos() -> list:
    lista = []
    for p in psutil.disk_partitions(all=False):
        if "cdrom" in p.opts or not p.fstype:
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
        except OSError:
            continue
        lista.append({
            "letra": p.mountpoint[0].upper(),
            "total_gb": round(u.total / 1e9, 1),
            "libre_gb": round(u.free / 1e9, 1),
            "pct_libre": round(100 - u.percent, 1),
        })
    return lista


def _red() -> dict:
    c = psutil.net_io_counters()
    ahora = time.monotonic()
    ant = _red_anterior
    if ant["t"] is None:
        bajada = subida = 0.0
    else:
        dt = max(ahora - ant["t"], 0.001)
        bajada = (c.bytes_recv - ant["rx"]) / dt / 1024
        subida = (c.bytes_sent - ant["tx"]) / dt / 1024
    ant.update(t=ahora, rx=c.bytes_recv, tx=c.bytes_sent)
    return {"bajada_kbs": round(max(bajada, 0), 1), "subida_kbs": round(max(subida, 0), 1)}


def salud_discos() -> list:
    """Get-PhysicalDisk cada 10 min (lento: ~1 s)."""
    if time.monotonic() - _salud_cache["t"] < SEGUNDOS_SALUD and _salud_cache["t"]:
        return _salud_cache["valor"]
    try:
        salida = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-PhysicalDisk | Select-Object FriendlyName,HealthStatus | ConvertTo-Json"],
            capture_output=True, text=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW,
        ).stdout
        datos = json.loads(salida or "[]")
        if isinstance(datos, dict):
            datos = [datos]
        valor = [{"nombre": d.get("FriendlyName", "?"), "salud": d.get("HealthStatus", "?")} for d in datos]
    except (OSError, ValueError, subprocess.SubprocessError):
        valor = []
    _salud_cache.update(t=time.monotonic(), valor=valor)
    return valor


def _procesos(n: int = 5) -> list:
    lista = []
    for p in psutil.process_iter(["name", "memory_info"]):
        mi = p.info.get("memory_info")
        if mi:
            lista.append({"nombre": p.info["name"], "ram_mb": round(mi.rss / 1e6)})
    return sorted(lista, key=lambda x: x["ram_mb"], reverse=True)[:n]


def tomar_datos(cfg: dict) -> dict:
    ram = psutil.virtual_memory()
    return {
        "cpu_uso": psutil.cpu_percent(interval=None),
        "ram_uso": ram.percent,
        "ram_total_gb": round(ram.total / 1e9, 1),
        "discos": _discos(),
        "red": _red(),
        "dias_encendido": round((time.time() - psutil.boot_time()) / 86400, 1),
        "temperaturas": leer_temperaturas(
            Path(cfg["vigilante_estado"]), datetime.now(), cfg["umbrales"]["minutos_vigilante"]),
        "salud_discos": salud_discos(),
        "procesos": _procesos(),
    }
