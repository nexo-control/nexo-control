"""Lo que gastan las APIs y servicios conectados, para la pestaña Gastos del móvil. Nada inventado.

- Servicios con saldo por API: se lee el saldo real. Cada hora (o cuando cambia) se apunta en datos/gastos.json y lo
  gastado en 7 y 30 días sale de las bajadas del saldo (las recargas no cuentan como gasto).
- Si la clave guardada no deja leer el saldo, sale «sin_permiso». Los planes gratis sin contador, «sin_contador».
- Gastos fijos (servidor, suscripciones): solo los que estén escritos en ~/.jarvis/gastos.json
  {"fijos": [{"nombre": "Servidor", "importe": 5.5, "moneda": "EUR", "periodo": "mes"}]}
  (moneda EUR, USD o BRL; periodo mes o año; «eur_mes» antiguo también vale); sin cifra, «sin dato».
Las claves salen de ~/.jarvis/apis.env y nunca se devuelven ni se escriben en el registro.
"""
import json
import logging
import threading
import time
from pathlib import Path

import requests

APIS = Path.home() / ".jarvis" / "apis.env"
FIJOS = Path.home() / ".jarvis" / "gastos.json"
CADA = 15 * 60   # segundos entre lecturas de saldos
HORA = 3600


class SinPermiso(Exception):
    """La clave existe pero no deja leer el saldo o el uso."""


def _get(url: str, cabeceras: dict) -> dict:
    r = requests.get(url, headers=cabeceras, timeout=20)
    if r.status_code in (401, 403):
        raise SinPermiso()
    r.raise_for_status()
    return r.json()


def _kie(k):
    return {"saldo": float(_get("https://api.kie.ai/api/v1/chat/credit", {"Authorization": f"Bearer {k}"})["data"]),
            "unidad": "creditos"}


def _openrouter(k):
    d = _get("https://openrouter.ai/api/v1/credits", {"Authorization": f"Bearer {k}"})["data"]
    return {"saldo": round(float(d["total_credits"]) - float(d["total_usage"]), 4), "unidad": "usd",
            "usado_total": float(d["total_usage"])}


def _runway(k):
    d = _get("https://api.dev.runwayml.com/v1/organization",
             {"Authorization": f"Bearer {k}", "X-Runway-Version": "2024-11-06"})
    return {"saldo": float(d["creditBalance"]), "unidad": "creditos"}


def _deepgram(k):
    cab = {"Authorization": f"Token {k}"}
    total = 0.0
    for p in _get("https://api.deepgram.com/v1/projects", cab).get("projects", []):
        for b in _get(f"https://api.deepgram.com/v1/projects/{p['project_id']}/balances", cab).get("balances", []):
            total += float(b.get("amount") or 0)
    return {"saldo": round(total, 4), "unidad": "usd"}


def _elevenlabs(k):
    d = _get("https://api.elevenlabs.io/v1/user/subscription", {"xi-api-key": k})
    return {"saldo": float(d["character_limit"] - d["character_count"]), "unidad": "caracteres",
            "usado": d["character_count"], "limite": d["character_limit"], "renueva": d.get("next_character_count_reset_unix")}


def _brevo(k):
    plan = _get("https://api.brevo.com/v3/account", {"api-key": k, "accept": "application/json"}).get("plan", [])
    return {"saldo": float(sum(p.get("credits") or 0 for p in plan)), "unidad": "correos"}


def _fal(k):
    d = _get("https://api.fal.ai/v1/account/billing?expand=credits", {"Authorization": f"Key {k}"})
    return {"saldo": float(d["credits"]["current_balance"]), "unidad": "usd"}


# (id, nombre, para qué, claves posibles en apis.env, lector o None si no tiene contador por API)
SERVICIOS = [
    ("kie", "kie.ai", "imagenes_video", ["KIE_API_KEY"], _kie),
    ("openrouter", "OpenRouter", "modelos_ia", ["OPENROUTER_API_KEY"], _openrouter),
    ("runway", "Runway", "video", ["RUNWAYML_API_SECRET"], _runway),
    ("deepgram", "Deepgram", "voz_texto", ["DEEPGRAM_API_KEY"], _deepgram),
    ("elevenlabs", "ElevenLabs", "voces", ["ELEVENLABS_API_KEY"], _elevenlabs),
    ("fal", "fal.ai", "imagenes_video", ["FAL_KEY"], _fal),
    ("brevo", "Brevo", "correos", ["BREVO_API_KEY"], _brevo),
    ("gemini", "Gemini", "modelos_ia", ["GEMINI_API_KEY"], None),
    ("groq", "Groq", "modelos_ia", ["GROQ_API_KEY"], None),
    ("cerebras", "Cerebras", "modelos_ia", ["CEREBRAS_API_KEY"], None),
    ("mistral", "Mistral", "modelos_ia", ["MISTRAL_API_KEY"], None),
    ("nvidia", "NVIDIA", "modelos_ia", ["NVIDIA_API_KEY"], None),
    ("huggingface", "Hugging Face", "modelos_ia", ["HF_KEY", "HUGGINGFACE_TOKEN"], None),
    ("cloudflare", "Cloudflare AI", "modelos_ia", ["CLOUDFLARE_AI_TOKEN"], None),
    ("zep", "Zep", "memoria", ["ZEP_API_KEY"], None),
    ("postiz", "Postiz", "redes", ["POSTIZ_API_KEY"], None),
]
_ORDEN = {"medido": 0, "sin_permiso": 1, "error": 2, "sin_contador": 3}


def cargar_claves(ruta: Path = APIS) -> dict:
    claves = {}
    try:
        from . import secreto
        for linea in secreto.leer_texto(Path(ruta)).splitlines():
            linea = linea.strip()
            if linea.startswith("export "):
                linea = linea[7:]
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = (x.strip().strip('"') for x in linea.split("=", 1))
                if v:
                    claves[k] = v
    except OSError:
        pass
    return claves


def leer_todo(claves: dict, lectores: dict | None = None) -> list:
    """Un registro por servicio con clave guardada; lo medido primero."""
    salida = []
    for i, nombre, para, nombres_clave, lector in SERVICIOS:
        clave = next((claves[n] for n in nombres_clave if claves.get(n)), None)
        if not clave:
            continue
        lector = (lectores or {}).get(i, lector) if lectores is not None else lector
        d = {"id": i, "nombre": nombre, "para": para}
        if lector is None:
            d["estado"] = "sin_contador"
        else:
            try:
                d.update(lector(clave))
                d["estado"] = "medido"
            except SinPermiso:
                d["estado"] = "sin_permiso"
            except Exception as e:  # noqa: BLE001 - un servicio caído no para a los demás
                logging.info("Gastos: no se pudo leer %s (%s)", i, type(e).__name__)
                d["estado"] = "error"
        salida.append(d)
    return sorted(salida, key=lambda x: _ORDEN[x["estado"]])


def apuntar(ruta: Path, saldos: dict, ahora: float | None = None, maximo: int = 2000) -> dict:
    """Guarda el saldo de cada servicio si cambió o si ha pasado una hora desde el último."""
    ahora = ahora or time.time()
    try:
        hist = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = {}
    for i, s in saldos.items():
        h = hist.setdefault(i, [])
        if not h or h[-1][1] != s or ahora - h[-1][0] >= HORA:
            h.append([int(ahora), s])
            del h[:-maximo]
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_text(json.dumps(hist), encoding="utf-8")
    return hist


def gastado(hist: list, dias: int, ahora: float | None = None) -> float | None:
    """Suma de las bajadas del saldo en los últimos días (las subidas son recargas). None si no hay con qué medir."""
    ahora = ahora or time.time()
    if len(hist) < 2:
        return None
    desde = ahora - dias * 86400
    total = 0.0
    for (t0, a), (t1, b) in zip(hist, hist[1:]):
        if t1 >= desde and b < a:
            total += a - b
    return round(total, 4)


def fijos(ruta: Path = FIJOS) -> list:
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    salida = []
    for f in datos.get("fijos", []):
        if isinstance(f, dict) and f.get("nombre"):
            v = f.get("importe", f.get("eur_mes"))
            moneda = str(f.get("moneda") or "EUR").upper()
            periodo = "año" if f.get("periodo") in ("año", "ano", "year") else "mes"
            salida.append({"nombre": str(f["nombre"]), "importe": float(v) if isinstance(v, (int, float)) else None,
                           "moneda": moneda, "periodo": periodo, "nota": str(f.get("nota") or "")})
    return salida


class Gastos:
    """Lee los saldos cada 15 min en segundo plano y guarda su historial."""

    def __init__(self, historial: Path, apis: Path = APIS, ruta_fijos: Path = FIJOS):
        self.historial, self.apis, self.ruta_fijos = Path(historial), Path(apis), Path(ruta_fijos)
        self.ultimo: list = []
        self.momento = 0.0
        self._cerrojo = threading.Lock()

    def leer(self) -> None:
        lista = leer_todo(cargar_claves(self.apis))
        hist = apuntar(self.historial, {x["id"]: x["saldo"] for x in lista if x["estado"] == "medido"})
        ahora = time.time()
        for x in lista:
            h = hist.get(x["id"], [])
            x["gastado_7"], x["gastado_30"] = gastado(h, 7, ahora), gastado(h, 30, ahora)
            x["desde"] = h[0][0] if h else None
        with self._cerrojo:
            self.ultimo, self.momento = lista, ahora

    def arrancar(self) -> None:
        def bucle():
            while True:
                try:
                    self.leer()
                except Exception:  # noqa: BLE001
                    logging.exception("Gastos: fallo al leer")
                time.sleep(CADA)
        threading.Thread(target=bucle, daemon=True, name="gastos").start()

    def resumen(self) -> dict:
        with self._cerrojo:
            return {"servicios": list(self.ultimo), "momento": self.momento, "fijos": fijos(self.ruta_fijos)}
