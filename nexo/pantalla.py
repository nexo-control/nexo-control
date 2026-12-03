"""Ver y manejar la pantalla del ordenador desde el móvil (como TeamViewer, sin programas de fuera).

Se fotografía la pantalla principal (mss), se reduce y se manda en JPEG; los toques del móvil llegan como
posiciones relativas (0 a 1) y se convierten en clics del ratón en esa pantalla.
"""
import ctypes
import io

import mss
from PIL import Image

user32 = ctypes.windll.user32
try:
    user32.SetProcessDPIAware()  # píxeles reales, también con la pantalla escalada
except (AttributeError, OSError):
    pass

_MSS = getattr(mss, "MSS", None) or mss.mss  # el nombre cambia en las versiones nuevas

TECLAS = {"enter", "backspace", "esc", "tab", "space", "up", "down", "left", "right", "delete", "home", "end",
          "page up", "page down", "alt+tab", "alt+f4", "ctrl+c", "ctrl+v", "ctrl+z", "ctrl+a", "windows", "f5",
          "volume up", "volume down", "volume mute", "play/pause media"}
_IZQ = (0x0002, 0x0004)
_DER = (0x0008, 0x0010)
_MED = (0x0020, 0x0040)
_RUEDA = 0x0800
_BOTONES = {"izquierdo": _IZQ, "derecho": _DER, "medio": _MED}

# Escritorio remoto: cualquier tecla normal con modificadores (Ctrl, Alt, Mayús, Windows), nada raro
_MODIFICADORES = {"ctrl", "alt", "shift", "windows"}
_NOMBRES = ({chr(c) for c in range(ord("a"), ord("z") + 1)} | {str(d) for d in range(10)} | {f"f{i}" for i in range(1, 13)}
            | {"enter", "esc", "tab", "space", "backspace", "delete", "insert", "home", "end", "page up", "page down",
               "up", "down", "left", "right", "windows", "caps lock", "print screen", "menu", "volume up", "volume down",
               "volume mute", "play/pause media", "next track", "previous track"}
            | set(",.-;'[]/\\=`"))


def tecla_libre_valida(t: str) -> bool:
    partes = [p.strip() for p in str(t).lower().split("+")] if t else []
    if not partes or len(partes) > 4 or any(not p for p in partes):
        return False
    *mods, final = partes
    if final in ("delete",) and {"ctrl", "alt"} <= set(mods):
        return False  # Ctrl+Alt+Supr no se puede mandar (Windows no lo deja y confunde)
    return all(m in _MODIFICADORES for m in mods) and (final in _NOMBRES or final in _MODIFICADORES)


def tecla_libre(t: str) -> None:
    if tecla_libre_valida(t):
        import keyboard
        keyboard.send(t.lower())


def boton_valido(b: str) -> bool:
    return b in _BOTONES


def boton(nombre: str, apretado: bool) -> None:
    """Apretar o soltar un botón del ratón donde esté el puntero (para clic, doble clic y arrastrar)."""
    if boton_valido(nombre):
        user32.mouse_event(_BOTONES[nombre][0 if apretado else 1], 0, 0, 0, 0)


def mover_a(x: float, y: float) -> None:
    """Escritorio remoto: lleva el puntero a una posición relativa (0 a 1) de la pantalla."""
    user32.SetCursorPos(*a_pixeles(x, y, monitor()))


_ELEGIDA = {"n": 1}  # qué pantalla se ve y se maneja cuando el ordenador tiene varias (1 = la principal)


def monitores() -> int:
    with _MSS() as s:
        return max(1, len(s.monitors) - 1)


def elegida() -> int:
    return _ELEGIDA["n"]


def elegir(n: int) -> None:
    """Cambia de pantalla; un número que no existe deja la principal."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        n = 1
    _ELEGIDA["n"] = n if 1 <= n <= monitores() else 1


def _de(s) -> dict:
    n = _ELEGIDA["n"] if _ELEGIDA["n"] < len(s.monitors) else 1
    return dict(s.monitors[n])


def monitor() -> dict:
    with _MSS() as s:
        return _de(s)


def posicion_raton() -> tuple[int, int]:
    from ctypes import wintypes
    p = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def dibujar_puntero(img, punto: tuple[int, int], escala: float = 1.0) -> None:
    """Las capturas de Windows no llevan el puntero: se dibuja una flecha blanca con borde negro."""
    from PIL import ImageDraw
    x, y = punto
    s = max(0.6, escala) * 1.6
    forma = [(0, 0), (0, 17), (4.5, 13), (7.5, 20), (10, 19), (7, 12.5), (12.5, 12.5)]
    puntos = [(x + px * s, y + py * s) for px, py in forma]
    ImageDraw.Draw(img).polygon(puntos, fill="white", outline="black", width=max(1, round(s)))


def capturar(ancho: int = 1280, calidad: int = 60, cursor: tuple[int, int] | None | bool = None) -> tuple[bytes, int, int]:
    """cursor: posición del puntero en la pantalla (o True para la actual) para dibujarlo en la imagen."""
    with _MSS() as s:
        m = _de(s)
        crudo = s.grab(m)
    img = Image.frombytes("RGB", crudo.size, crudo.bgra, "raw", "BGRX")
    if cursor is True:
        cursor = posicion_raton()
    if cursor:
        dibujar_puntero(img, (cursor[0] - m["left"], cursor[1] - m["top"]), escala=img.width / 1280)
    if img.width > ancho:
        img = img.resize((ancho, round(img.height * ancho / img.width)), Image.BILINEAR)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=calidad, optimize=False)
    return b.getvalue(), img.width, img.height


def a_pixeles(x: float, y: float, m: dict) -> tuple[int, int]:
    x = min(max(float(x), 0.0), 1.0)
    y = min(max(float(y), 0.0), 1.0)
    return (m["left"] + min(round(x * m["width"]), m["width"] - 1),
            m["top"] + min(round(y * m["height"]), m["height"] - 1))


def clic(x: float, y: float, boton: str = "izquierdo") -> None:
    px, py = a_pixeles(x, y, monitor())
    user32.SetCursorPos(px, py)
    abajo, arriba = _DER if boton == "derecho" else _IZQ
    for _ in range(2 if boton == "doble" else 1):
        user32.mouse_event(abajo, 0, 0, 0, 0)
        user32.mouse_event(arriba, 0, 0, 0, 0)


def nueva_posicion(actual: tuple[int, int], dx: float, dy: float, m: dict) -> tuple[int, int]:
    x = min(max(round(actual[0] + dx), m["left"]), m["left"] + m["width"] - 1)
    y = min(max(round(actual[1] + dy), m["top"]), m["top"] + m["height"] - 1)
    return x, y


def mover(dx: float, dy: float) -> None:
    """Trackpad: mueve el puntero desde donde está (dx, dy en píxeles de la pantalla)."""
    user32.SetCursorPos(*nueva_posicion(posicion_raton(), dx, dy, monitor()))


def clic_aqui(boton: str = "izquierdo") -> None:
    """Clic donde está el puntero (trackpad)."""
    abajo, arriba = _DER if boton == "derecho" else _IZQ
    for _ in range(2 if boton == "doble" else 1):
        user32.mouse_event(abajo, 0, 0, 0, 0)
        user32.mouse_event(arriba, 0, 0, 0, 0)


def boton_izquierdo(apretado: bool) -> None:
    """Para arrastrar: apretar, mover y soltar."""
    user32.mouse_event(_IZQ[0] if apretado else _IZQ[1], 0, 0, 0, 0)


def rueda(pasos: int) -> None:
    pasos = max(-20, min(20, int(pasos)))
    user32.mouse_event(_RUEDA, 0, 0, ctypes.c_uint32(120 * pasos & 0xFFFFFFFF).value, 0)


def tecla_valida(t: str) -> bool:
    return t in TECLAS


def tecla(t: str) -> None:
    if tecla_valida(t):
        import keyboard
        keyboard.send(t)


def escribir(texto: str) -> None:
    import keyboard
    keyboard.write(str(texto)[:2000], delay=0.005)
