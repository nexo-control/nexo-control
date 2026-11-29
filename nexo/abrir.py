"""Abrir cualquier programa en un paso, sin Windows-MCP: si ya tiene ventana, la trae delante; si no, lo abre por el
menú Inicio (Get-StartApps, que incluye las apps de la Tienda como WhatsApp) y espera a que salga su ventana."""
import json
import subprocess
import time
import unicodedata

_CACHE = {"apps": None, "hora": 0.0}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn" and (c.isalnum() or c == " ")).strip()


def apps() -> list:
    if _CACHE["apps"] is None or time.time() - _CACHE["hora"] > 600:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-StartApps | ConvertTo-Json -Compress"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        try:
            datos = json.loads(r.stdout or "[]")
        except ValueError:
            datos = []
        _CACHE["apps"], _CACHE["hora"] = (datos if isinstance(datos, list) else [datos]), time.time()
    return _CACHE["apps"]


_ALIAS = {"vs code": "visual studio code", "vscode": "visual studio code", "code": "visual studio code",
          "calculator": "calculadora", "word": "word", "excel": "excel", "explorador": "explorador de archivos"}


def elegir(nombre: str, lista: list) -> dict | None:
    q = _ALIAS.get(_norm(nombre), _norm(nombre))
    if not q:
        return None
    exactos = [a for a in lista if _norm(a.get("Name")) == q]
    if exactos:
        return exactos[0]
    empiezan = sorted((a for a in lista if _norm(a.get("Name")).startswith(q)), key=lambda a: len(a["Name"]))
    if empiezan:
        return empiezan[0]
    contienen = sorted((a for a in lista if q in _norm(a.get("Name"))), key=lambda a: len(a["Name"]))
    return contienen[0] if contienen else None


def abrir(nombre: str, espera: float = 12) -> dict:
    from . import ventanas
    ya = ventanas.traer_delante(nombre)  # ya abierto: delante y listo
    if ya:
        return {"delante": ya["titulo"], "ya_estaba": True}
    a = elegir(nombre, apps())
    if not a:
        return {"error": f"No encuentro «{nombre}» en el menú Inicio."}
    antes = {v["hwnd"] for v in ventanas.listar()}
    subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{a['AppID']}"])
    fin = time.time() + espera
    while time.time() < fin:
        nuevas = [v for v in ventanas.listar() if v["hwnd"] not in antes]
        if nuevas:
            v = nuevas[0]
            ventanas._primer_plano(v["hwnd"])
            return {"abierto": a["Name"], "ventana": v["titulo"]}
        time.sleep(0.25)
    v = ventanas.traer_delante(a["Name"].split()[0])
    return {"abierto": a["Name"], "ventana": v["titulo"] if v else None,
            "aviso": None if v else "Se mandó abrir, pero no veo su ventana todavía: mira la pantalla."}
