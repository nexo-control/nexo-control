"""Vídeos con IA usando varios servicios a la vez: siempre el de mejor calidad que tenga créditos y, si a mitad se
queda sin saldo, salta solo al siguiente. Nunca gasta sin `confirmado`.

Las claves de cada servicio van en ~/.jarvis/apis.env (una por línea: NOMBRE = clave). Nunca se enseñan.
Orden (decisión del dueño, nov-2026): el MÁS BARATO primero entre los buenos: MAGI-2 (Higgsfield, 0,08 $/s), Wan 3.0 y
Kling 4.0 (KIE). Runway y fal.ai solo de reserva, al final. Si uno falla o no tiene saldo, salta al siguiente.
Precios en dólares, orientativos (cambian): KIE de kie.ai/wan3.0-video y kie.ai/kling-4-0, 1 crédito = 0,005 $.
Fuera a propósito: Seedance y Veo. MAGI-2 daba 403 «model_unavailable» el 28-nov-2026 (cuenta sin acceso: «contact sales»).
"""
import json
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

FICHERO = Path.home() / ".jarvis" / "apis.env"
ESPERA_MAX = 15 * 60


class SinSaldo(Exception):
    """El servicio dice que no quedan créditos: se pasa al siguiente."""


class FalloServicio(Exception):
    """Otro error del servicio (parámetros, caída…): también se prueba el siguiente."""


@dataclass
class Peticion:
    prompt: str
    imagen: str | None = None     # URL pública de la foto de partida (foto a vídeo)
    duracion: int = 5
    formato: str = "16:9"         # 16:9, 9:16 o 1:1
    calidad_min: int = 0          # no usar modelos por debajo de esta calidad (0-100)


@dataclass
class Modelo:
    id: str
    nombre: str
    calidad: int                  # 0-100, para ordenar (orientativo)
    precio: float                 # créditos del servicio (por vídeo o por segundo)
    por_segundo: bool = False
    extra: dict = field(default_factory=dict)

    def coste(self, segundos: int) -> float:
        return self.precio * segundos if self.por_segundo else self.precio


class Proveedor:
    nombre = "?"
    etiqueta = "?"
    clave = ""
    modelos: list = []

    def __init__(self, claves: dict | None = None):
        self._clave = (claves or {}).get(self.clave, "")

    def __repr__(self):  # nunca la clave
        return f"<{self.etiqueta}: {'configurado' if self.configurado() else 'sin clave'}>"

    def configurado(self) -> bool:
        return bool(self._clave)

    def saldo(self) -> float | None:
        """Créditos que quedan, o None si el servicio no lo dice."""
        return None

    def generar(self, modelo: Modelo, peticion: Peticion) -> str:
        """Devuelve la URL del vídeo terminado."""
        raise NotImplementedError

    # --- ayuda ---
    def _http(self, metodo: str, url: str, cuerpo: dict | None = None, cabeceras: dict | None = None) -> dict:
        datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
        pet = urllib.request.Request(url, data=datos, method=metodo,
                                     headers={"Content-Type": "application/json", "User-Agent": "nexo", **(cabeceras or {})})
        try:
            with urllib.request.urlopen(pet, timeout=60) as r:
                return json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            if e.code in (402, 403) or "credit" in (e.read().decode("utf-8", "replace").lower()):
                raise SinSaldo(self.nombre) from None
            raise FalloServicio(f"{self.nombre}: HTTP {e.code}") from None
        except (OSError, ValueError) as e:
            raise FalloServicio(f"{self.nombre}: {type(e).__name__}") from None


class Higgsfield(Proveedor):
    """MAGI-2 (Sand.ai) en Higgsfield: hasta 30 s, 1080p, con sonido. Clave HF_KEY = «KEY_ID:KEY_SECRET».
    SIN PROBAR con un vídeo real: su documentación no detalla la consulta de estado; se prueban las formas habituales
    (respuesta directa con «video», o «status_url»/«response_url»). Ajustar en el primer uso."""
    nombre, etiqueta, clave = "higgsfield", "Higgsfield (MAGI-2)", "HF_KEY"
    modelos = [Modelo("magi-2", "MAGI-2 1080p con sonido", 96, 0.08, por_segundo=True)]
    URL = "https://api.higgsfield.ai/sand/magi-2"

    def generar(self, modelo, p):
        cab = {"Authorization": f"Key {self._clave}"}
        cuerpo = {"prompt": p.prompt, "duration": max(4, min(30, p.duracion)), "resolution": "1080p",
                  "aspect_ratio": p.formato, "generate_audio": True}
        ruta = "text-to-video"
        if p.imagen:
            ruta, cuerpo["image_url"] = "image-to-video", p.imagen
        d = self._http("POST", f"{self.URL}/{ruta}", cuerpo, cab)
        fin = time.time() + ESPERA_MAX
        while True:
            video = d.get("video")
            if isinstance(video, dict) and video.get("url"):
                return video["url"]
            if isinstance(video, str):
                return video
            if str(d.get("status", "")).upper() in ("FAILED", "ERROR", "CANCELLED"):
                raise FalloServicio(f"higgsfield: {str(d.get('error'))[:80]}")
            if time.time() > fin or not (d.get("status_url") or d.get("response_url")):
                raise FalloServicio("higgsfield: respuesta sin vídeo (revisar la API en el primer uso)")
            time.sleep(8)
            e = self._http("GET", d.get("status_url") or d["response_url"], cabeceras=cab)
            if str(e.get("status", "")).upper() == "COMPLETED" and d.get("response_url"):
                e = self._http("GET", d["response_url"], cabeceras=cab)
            d = {**d, **e}


class Kie(Proveedor):
    nombre, etiqueta, clave = "kie", "KIE (Wan 3.0, Kling 4.0)", "KIE_API_KEY"
    CREDITO = 0.005  # dólares por crédito
    modelos = [  # créditos por segundo sin vídeo de referencia
        Modelo("wan3_720", "Wan 3.0 720p", 90, 16 * 0.005, por_segundo=True, extra={"familia": "wan", "resolution": "720P"}),
        Modelo("kling4_720", "Kling 4.0 720p", 90, 28.5 * 0.005, por_segundo=True,
               extra={"familia": "kling4", "resolution": "720p"}),
        Modelo("wan3_1080", "Wan 3.0 1080p", 93, 32 * 0.005, por_segundo=True, extra={"familia": "wan", "resolution": "1080P"}),
        Modelo("kling4_1080", "Kling 4.0 1080p", 95, 42.5 * 0.005, por_segundo=True,
               extra={"familia": "kling4", "resolution": "1080p"}),
    ]
    URL = "https://api.kie.ai/api/v1"

    def _cab(self):
        return {"Authorization": f"Bearer {self._clave}"}

    def saldo(self):
        d = self._http("GET", f"{self.URL}/chat/credit", cabeceras=self._cab())
        return float(d.get("data") or 0) * self.CREDITO if d.get("code") == 200 else None  # en dólares

    def generar(self, modelo, p):
        if modelo.extra["familia"] == "wan":  # docs.kie.ai/market/wan/3-0-video
            entrada = {"prompt": p.prompt, "resolution": modelo.extra["resolution"], "duration": max(2, min(30, p.duracion)),
                       "aspect_ratio": p.formato if p.formato in ("16:9", "4:3", "1:1", "3:4", "9:16") else "adaptive",
                       "audio": True}
            if p.imagen:
                entrada["first_frame_url"] = p.imagen
            cuerpo = {"model": "wan/3-0-video", "input": entrada}
        else:  # Kling 4.0 (referencias opcionales). Campos sin probar con un vídeo real: revisar en el primer uso
            entrada = {"prompt": p.prompt, "duration": str(max(3, min(30, p.duracion))), "aspect_ratio": p.formato,
                       "resolution": modelo.extra["resolution"], "sound": True}
            cuerpo = {"model": "kling-4.0/reference-to-video", "input": entrada}
            if p.imagen:
                entrada["image_urls"] = [p.imagen]
        return self._tarea(cuerpo, 12)

    def imagen(self, prompt: str, formato: str = "1:1", resolucion: str = "2K", referencias: list | None = None) -> str:
        """Nano Banana 2.1 (kie.ai/nano-banana-2-1): 1K 0,02 $, 2K 0,03 $, 4K 0,045 $. Referencias: URLs públicas."""
        entrada = {"prompt": prompt, "aspect_ratio": formato, "resolution": resolucion, "output_format": "png"}
        if referencias:
            entrada["image_input"] = list(referencias)[:10]
        return self._tarea({"model": "nano-banana-2-1", "input": entrada}, 4)

    def _tarea(self, cuerpo: dict, cada: int) -> str:
        d = self._http("POST", f"{self.URL}/jobs/createTask", cuerpo, self._cab())
        if d.get("code") == 402:
            raise SinSaldo(self.nombre)
        if d.get("code") != 200:
            raise FalloServicio(f"kie: {d.get('code')} {d.get('msg', '')[:80]}")
        tarea = d["data"]["taskId"]
        fin = time.time() + ESPERA_MAX
        while time.time() < fin:
            time.sleep(cada)
            e = self._http("GET", f"{self.URL}/jobs/recordInfo?taskId={tarea}", cabeceras=self._cab()).get("data") or {}
            if e.get("state") == "success":
                return json.loads(e["resultJson"])["resultUrls"][0]
            if e.get("state") == "fail":
                raise FalloServicio(f"kie: {e.get('failCode')} {str(e.get('failMsg'))[:80]}")
        raise FalloServicio("kie: tardó demasiado")


class Runway(Proveedor):
    nombre, etiqueta, clave = "runway", "Runway (Gen-4)", "RUNWAYML_API_SECRET"
    modelos = [Modelo("gen4_turbo", "Runway Gen-4 Turbo", 70, 0.05, por_segundo=True, extra={"reserva": True})]
    URL = "https://api.dev.runwayml.com/v1"

    def _cab(self):
        return {"Authorization": f"Bearer {self._clave}", "X-Runway-Version": "2024-11-06"}

    def saldo(self):  # 1 crédito de Runway = 0,01 $
        return float(self._http("GET", f"{self.URL}/organization", cabeceras=self._cab()).get("creditBalance", 0)) * 0.01

    def generar(self, modelo, p):
        if not p.imagen:
            raise FalloServicio("runway: necesita una foto de partida")
        ratio = {"16:9": "1280:720", "9:16": "720:1280", "1:1": "960:960"}.get(p.formato, "1280:720")
        d = self._http("POST", f"{self.URL}/image_to_video", {"model": modelo.id, "promptImage": p.imagen,
                                                              "promptText": p.prompt[:1000], "ratio": ratio,
                                                              "duration": 10 if p.duracion > 7 else 5}, self._cab())
        fin = time.time() + ESPERA_MAX
        while time.time() < fin:
            time.sleep(10)
            e = self._http("GET", f"{self.URL}/tasks/{d['id']}", cabeceras=self._cab())
            if e.get("status") == "SUCCEEDED":
                return e["output"][0]
            if e.get("status") in ("FAILED", "CANCELLED"):
                raise FalloServicio(f"runway: {str(e.get('failure'))[:80]}")
        raise FalloServicio("runway: tardó demasiado")


class Fal(Proveedor):
    """fal.ai: el modelo se elige en apis.env con FAL_MODELO (p. ej. un Kling o MiniMax de su catálogo)."""
    nombre, etiqueta, clave = "fal", "fal.ai", "FAL_KEY"
    modelos = [Modelo("fal", "fal.ai (modelo de FAL_MODELO)", 60, 0, extra={"reserva": True})]

    def __init__(self, claves=None):
        super().__init__(claves)
        self.modelo_id = (claves or {}).get("FAL_MODELO", "")

    def configurado(self):
        return bool(self._clave and self.modelo_id)

    def generar(self, modelo, p):
        cab = {"Authorization": f"Key {self._clave}"}
        cuerpo = {"prompt": p.prompt, "duration": str(p.duracion), "aspect_ratio": p.formato}
        if p.imagen:
            cuerpo["image_url"] = p.imagen
        d = self._http("POST", f"https://queue.fal.run/{self.modelo_id}", cuerpo, cab)
        fin = time.time() + ESPERA_MAX
        while time.time() < fin:
            time.sleep(8)
            e = self._http("GET", d["status_url"], cabeceras=cab)
            if e.get("status") == "COMPLETED":
                r = self._http("GET", d["response_url"], cabeceras=cab)
                return (r.get("video") or {}).get("url") or r["videos"][0]["url"]
        raise FalloServicio("fal: tardó demasiado")


SERVICIOS = [Higgsfield, Kie, Runway, Fal]


def cargar_claves(ruta: Path | None = None) -> dict:
    claves = {}
    try:
        from . import secreto
        for linea in secreto.leer_texto(Path(ruta or FICHERO)).splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = (x.strip() for x in linea.split("=", 1))
                if v:
                    claves[k] = v
    except OSError:
        pass
    return claves


def proveedores(claves: dict | None = None) -> list:
    claves = cargar_claves() if claves is None else claves
    return [c(claves) for c in SERVICIOS]


def servicios_estado(lista: list) -> list:
    salida = []
    for p in lista:
        s = None
        if p.configurado():
            try:
                s = p.saldo()
            except (SinSaldo, FalloServicio):
                s = 0
        salida.append({"servicio": p.etiqueta, "configurado": p.configurado(), "saldo": s,
                       "modelos": [m.nombre for m in p.modelos]})
    return salida


def planear(peticion: Peticion, lista: list) -> list:
    """(proveedor, modelo) posibles: primero el más barato (a igual precio, el de más calidad) y las reservas al final;
    solo con clave y con saldo suficiente (o desconocido)."""
    opciones = []
    for p in lista:
        if not p.configurado():
            continue
        try:
            saldo = p.saldo()
        except (SinSaldo, FalloServicio):
            continue
        for m in p.modelos:
            if m.calidad < peticion.calidad_min:
                continue
            if saldo is not None and saldo < m.coste(peticion.duracion):
                continue
            opciones.append((p, m))
    return sorted(opciones, key=lambda o: (bool(o[1].extra.get("reserva")), round(o[1].coste(peticion.duracion), 4),
                                           -o[1].calidad))


def generar(peticion: Peticion, lista: list, confirmado: bool = False) -> dict:
    plan = planear(peticion, lista)
    if not plan:
        return {"error": "No hay ningún servicio de vídeo con clave y créditos. Añade claves en ~/.jarvis/apis.env."}
    p, m = plan[0]
    if not confirmado:
        return {"confirmar": True, "servicio": p.nombre, "modelo": m.nombre, "coste": m.coste(peticion.duracion),
                "aviso": "No generado. Di el coste a la persona y, si dice que sí, repite con --confirmado."}
    saltados = []
    for p, m in plan:
        if p.nombre in saltados:
            continue
        try:
            url = p.generar(m, peticion)
            return {"servicio": p.nombre, "modelo": m.nombre, "url": url, "coste": m.coste(peticion.duracion),
                    "saltados": saltados}
        except (SinSaldo, FalloServicio):
            saltados.append(p.nombre)  # sin créditos o fallo: al siguiente servicio
    return {"error": "Todos los servicios fallaron o se quedaron sin créditos.", "saltados": saltados}


PRECIOS_IMAGEN = {"1K": 0.02, "2K": 0.03, "4K": 0.045}  # Nano Banana 2.1 en KIE, dólares por imagen


def generar_imagen(prompt: str, formato: str = "1:1", resolucion: str = "2K", referencias: list | None = None,
                   claves: dict | None = None, confirmado: bool = False) -> dict:
    """Imágenes con Nano Banana 2.1 (KIE). Sin confirmar no gasta: devuelve el coste para decírselo a la persona."""
    k = Kie(cargar_claves() if claves is None else claves)
    if not k.configurado():
        return {"error": "Falta la clave de KIE (KIE_API_KEY en ~/.jarvis/apis.env)."}
    resolucion = resolucion if resolucion in PRECIOS_IMAGEN else "2K"
    r = {"servicio": "kie", "modelo": f"Nano Banana 2.1 {resolucion}", "coste": PRECIOS_IMAGEN[resolucion]}
    if not confirmado:
        return {**r, "confirmar": True, "aviso": "No generada. Di el coste a la persona y, si dice que sí, repite con --confirmado."}
    try:
        return {**r, "url": k.imagen(prompt, formato, resolucion, referencias)}
    except SinSaldo:
        return {"error": "KIE no tiene créditos suficientes."}
    except FalloServicio as e:
        return {"error": str(e)}


def nombre_fichero(servicio: str, modelo: str, cuando) -> str:
    """Nombre del vídeo con la IA y el modelo que lo hicieron, para comparar cuál va mejor para cada cosa."""
    import re
    limpio = re.sub(r"[^a-z0-9.]+", "-", modelo.lower()).strip("-")
    return f"{cuando:%Y-%m-%d_%H-%M-%S}_{servicio}_{limpio}.mp4"


def apuntar(registro: Path, r: dict, prompt: str) -> None:
    """Una línea por vídeo en un CSV (se abre con Excel): fecha, IA, modelo, coste, fichero y lo que se pidió."""
    import csv
    from datetime import datetime
    nuevo = not Path(registro).exists()
    with open(registro, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if nuevo:
            w.writerow(["fecha", "servicio", "modelo", "coste", "fichero", "prompt"])
        w.writerow([f"{datetime.now():%Y-%m-%d %H:%M}", r.get("servicio"), r.get("modelo"), r.get("coste"),
                    r.get("fichero"), prompt])
