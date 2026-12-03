"""Vista rápida de la pantalla para que Nexo maneje el ratón: la misma captura de la pestaña Pantalla (mss + JPEG),
mucho más rápida que las capturas de Windows-MCP. Cada orden puede hacer algo y mirar a la vez (un paso en vez de dos).

Las coordenadas que da Nexo son las de la última imagen que ha mirado; aquí se pasan a puntos de la pantalla.
Solo se guardan las MAXIMO últimas imágenes (en la carpeta temporal) y `limpiar` las borra al terminar la tarea.
"""
import ctypes
import io
import json
import os
import time
from pathlib import Path

from PIL import Image

from nexo import pantalla

CARPETA = Path(os.environ.get("TEMP", Path.home())) / "nexo-vistas"
MAXIMO = 3
ANCHO = 1280
ESPERA_MAX = 4.0  # tras un clic se espera a que la pantalla cambie y se quede quieta, como mucho esto


def mapa(mon: dict, zona: tuple | None, ancho: int = ANCHO) -> dict:
    """Cómo se pasa de la imagen a la pantalla. zona = (x, y, ancho, alto) en puntos de la pantalla, sin reducir."""
    if zona:
        x, y, w, h = (int(v) for v in zona)
        x, y = max(0, x), max(0, y)
        w, h = max(1, min(w, mon["width"] - x)), max(1, min(h, mon["height"] - y))
        return {"left": mon["left"] + x, "top": mon["top"] + y, "escala": 1.0, "ancho": w, "alto": h,
                "pantalla": [mon["left"], mon["top"], mon["width"], mon["height"]]}
    escala = min(1.0, ancho / mon["width"])
    return {"left": mon["left"], "top": mon["top"], "escala": escala, "ancho": round(mon["width"] * escala),
            "alto": round(mon["height"] * escala), "pantalla": [mon["left"], mon["top"], mon["width"], mon["height"]]}


def a_pantalla(x: float, y: float, info: dict) -> tuple[int, int]:
    l, t, w, h = info["pantalla"]
    px = info["left"] + round(float(x) / info["escala"])
    py = info["top"] + round(float(y) / info["escala"])
    return min(max(px, l), l + w - 1), min(max(py, t), t + h - 1)


def guardar(jpg: bytes, info: dict, carpeta: Path = CARPETA) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"vista-{time.time_ns()}.jpg"
    ruta.write_bytes(jpg)
    (carpeta / "ultima.json").write_text(json.dumps(info), encoding="utf-8")
    for viejo in sorted(carpeta.glob("vista-*.jpg"))[:-MAXIMO]:
        viejo.unlink(missing_ok=True)
    return ruta


def ultima(carpeta: Path = CARPETA) -> dict | None:
    try:
        return json.loads((carpeta / "ultima.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def limpiar(carpeta: Path = CARPETA) -> int:
    n = 0
    for f in carpeta.glob("vista-*.jpg"):
        f.unlink(missing_ok=True)
        n += 1
    (carpeta / "ultima.json").unlink(missing_ok=True)
    return n


def miniatura():
    """Captura diminuta en grises (para saber si la pantalla ha cambiado): unos milisegundos."""
    import numpy as np
    with pantalla._MSS() as s:
        crudo = s.grab(s.monitors[1])
    img = Image.frombytes("RGB", crudo.size, crudo.bgra, "raw", "BGRX").convert("L").resize((320, 180), Image.BILINEAR)
    return np.asarray(img, dtype=np.int16)


def _distinta(a, b, umbral: float) -> bool:
    """Ha cambiado si al menos un 0,2 % de los puntos cambia de verdad (un mensaje nuevo es una zona pequeña)."""
    import numpy as np
    d = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b, dtype=np.int16))
    return float((d > 12).mean()) * 100 > umbral


def esperar_cambio(antes, captura=None, reloj=time.monotonic, dormir=time.sleep, maximo: float = ESPERA_MAX,
                   quieto: float = 0.3, umbral: float = 0.2) -> dict:
    """Espera a que la pantalla cambie respecto a «antes» y luego se quede quieta «quieto» segundos (lo justo, no
    segundos fijos). Si no cambia nada, se rinde a los «maximo» segundos."""
    captura = captura or miniatura
    inicio = reloj()
    ultimo, desde, cambio = antes, None, False
    while True:
        ahora = reloj()
        if ahora - inicio >= maximo:
            return {"cambio": cambio, "segundos": round(ahora - inicio, 2)}
        dormir(0.1)
        c = captura()
        if not cambio and _distinta(c, antes, umbral):
            cambio, desde = True, reloj()
        elif cambio:
            if _distinta(c, ultimo, umbral):
                desde = reloj()
            elif reloj() - desde >= quieto:
                return {"cambio": True, "segundos": round(reloj() - inicio, 2)}
        ultimo = c


def mirar(zona: tuple | None = None, carpeta: Path = CARPETA, calidad: int = 70) -> dict:
    with pantalla._MSS() as s:
        mon = dict(s.monitors[1])
        info = mapa(mon, zona)
        crudo = s.grab({"left": info["left"], "top": info["top"],
                        "width": round(info["ancho"] / info["escala"]), "height": round(info["alto"] / info["escala"])})
    img = Image.frombytes("RGB", crudo.size, crudo.bgra, "raw", "BGRX")
    raton = pantalla.posicion_raton()
    pantalla.dibujar_puntero(img, (raton[0] - info["left"], raton[1] - info["top"]), escala=1 / info["escala"])
    if info["escala"] < 1:
        img = img.resize((info["ancho"], info["alto"]), Image.BILINEAR)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=calidad)
    ruta = guardar(b.getvalue(), info, carpeta)
    from . import visor
    visor.enviar(ruta, visor.titulo("claude_mira"))  # lo que mira Claude sale en el Visualizador del móvil
    return {"imagen": str(ruta), "ancho": info["ancho"], "alto": info["alto"],
            "nota": "Lee la imagen con Read; los números de clic son puntos de ESTA imagen."}


def texto(carpeta: Path = CARPETA, conf: dict | None = None) -> dict:
    """Como mirar(), pero devuelve el TEXTO de la pantalla con el punto de cada línea (leído en otro ordenador, gasta
    mucho menos que leer la imagen). Los puntos sirven igual para «pantalla clic X Y». Si no hay lector configurado o
    no responde, devuelve la imagen como mirar() para que nada deje de funcionar."""
    from nexo import config, ocr_remoto
    r = mirar(carpeta=carpeta)
    leido = ocr_remoto.leer(Path(r["imagen"]).read_bytes(), conf if conf is not None else config.cargar())
    if not leido:
        return r
    return {"texto": leido, "imagen": r["imagen"], "ancho": r["ancho"], "alto": r["alto"],
            "nota": "Texto de la pantalla y su punto (@x,y en ESTA imagen; valen para «pantalla clic X Y»). "
                    "Lee la imagen solo si necesitas ver algo sin letras (iconos, colores, fotos)."}


def _clic_en(x: int, y: int, boton: str) -> None:
    pantalla.user32.SetCursorPos(x, y)
    abajo, arriba = pantalla._DER if boton == "derecho" else pantalla._IZQ
    for _ in range(2 if boton == "doble" else 1):
        pantalla.user32.mouse_event(abajo, 0, 0, 0, 0)
        pantalla.user32.mouse_event(arriba, 0, 0, 0, 0)
        time.sleep(0.05)


def accion(args: list, carpeta: Path = CARPETA, mirar: bool = True) -> dict:
    """clic X Y [doble|derecho] | mover X Y | escribir <texto> | tecla <combinación> | rueda <pasos>."""
    orden = args[0] if args else ""
    antes = miniatura() if mirar else None
    if orden in ("clic", "mover"):
        info = ultima(carpeta)
        if not info:
            return {"error": "Primero mira la pantalla (nexo_cli pantalla mirar)."}
        try:
            x, y = a_pantalla(args[1], args[2], info)
        except (IndexError, ValueError):
            return {"error": "Uso: clic X Y [doble|derecho]"}
        if orden == "mover":
            pantalla.user32.SetCursorPos(x, y)
            hecho = f"puntero en {x},{y}"
        else:
            boton = args[3] if len(args) > 3 and args[3] in ("doble", "derecho") else "izquierdo"
            _clic_en(x, y, boton)
            hecho = f"clic {boton} en {x},{y}"
    elif orden == "escribir" and len(args) > 1:
        pantalla.escribir(" ".join(args[1:]))
        hecho = "escrito"
    elif orden == "tecla" and len(args) == 2 and pantalla.tecla_libre_valida(args[1]):
        pantalla.tecla_libre(args[1])
        hecho = f"tecla {args[1]}"
    elif orden == "rueda" and len(args) == 2 and args[1].lstrip("-").isdigit():
        pantalla.rueda(int(args[1]))
        hecho = f"rueda {args[1]}"
    else:
        return {"error": "Uso: pantalla mirar [x y ancho alto] | clic X Y [doble|derecho] | mover X Y | "
                         "escribir <texto> | tecla <ctrl+l…> | rueda <±pasos> | limpiar  (añade --mirar para ver después)"}
    r = {"hecho": hecho}
    if mirar:
        r["espera"] = esperar_cambio(antes)["segundos"]
        r.update(globals()["mirar"](carpeta=carpeta))
    return r
