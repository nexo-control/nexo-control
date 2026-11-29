"""Lo que hay en el ordenador de cada persona: sus carpetas de Windows, su navegador y su ciudad (para el tiempo)."""
import ctypes
import json
import urllib.parse
import urllib.request
import uuid
from ctypes import wintypes

# Carpetas conocidas de Windows (KNOWNFOLDERID): funcionan aunque la persona las haya movido a otro disco
_CARPETAS = {
    "escritorio": "B4BFCC3A-DB2C-424C-B029-7FE99A87C641",
    "documentos": "FDD39AD0-238F-46AF-ADB4-6C85480369C7",
    "descargas": "374DE290-123F-4565-9164-39C4925E467B",
    "imagenes": "33E28130-4E1E-4676-835A-98395C3BC3BB",
    "musica": "4BD8D571-6D19-48D3-BE97-422220080E43",
    "videos": "18989B1D-99B5-455B-841C-AB7C74E4DDFC",
}
_NAVEGADORES = [("brave", "Brave"), ("chrome", "Google Chrome"), ("msedge", "Microsoft Edge"), ("firefox", "Firefox"),
                ("opera", "Opera"), ("vivaldi", "Vivaldi")]


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8)]


def _carpeta(guid: str) -> str | None:
    u = uuid.UUID(guid)
    g = _GUID(u.fields[0], u.fields[1], u.fields[2], (ctypes.c_ubyte * 8)(*u.bytes[8:]))
    ruta = ctypes.c_wchar_p()
    if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(ruta)) != 0:
        return None
    try:
        return ruta.value
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ruta)


def carpetas() -> dict:
    return {clave: c for clave, guid in _CARPETAS.items() if (c := _carpeta(guid))}


def nombre_navegador(progid: str) -> str | None:
    p = (progid or "").lower()
    if p.startswith("msedge"):
        return "Microsoft Edge"
    return next((nombre for clave, nombre in _NAVEGADORES if p.startswith(clave)), None)


def navegador() -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as k:
            return nombre_navegador(winreg.QueryValueEx(k, "ProgId")[0])
    except OSError:
        return None


def ciudades(datos: dict) -> list:
    salida = []
    for r in (datos or {}).get("results") or []:
        lugar = ", ".join(x for x in (r.get("admin1"), r.get("country")) if x)
        salida.append({"nombre": r["name"], "lugar": lugar, "lat": r["latitude"], "lon": r["longitude"]})
    return salida


def buscar_ciudad(nombre: str, idioma: str = "es") -> list:
    """Ciudades con ese nombre (Open-Meteo, gratis y sin cuenta)."""
    q = urllib.parse.urlencode({"name": nombre, "count": 5, "language": idioma, "format": "json"})
    try:
        with urllib.request.urlopen(f"https://geocoding-api.open-meteo.com/v1/search?{q}", timeout=10) as r:
            return ciudades(json.loads(r.read().decode("utf-8")))
    except (OSError, ValueError):
        return []
