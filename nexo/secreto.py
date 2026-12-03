"""Secretos del cliente (por ejemplo la contraseña de su Gmail para las altas), cifrados con su cuenta de Windows (DPAPI).

Nunca se muestran: se copian al portapapeles, se pegan con Ctrl+V y se vacía el portapapeles.
  python -m nexo.secreto estado          (solo nombres y longitud)
  python -m nexo.secreto copiar NOMBRE
  python -m nexo.secreto vaciar
Fichero: ~/.jarvis/secretos.dat (solo lo puede leer este usuario de Windows).
"""
import ctypes
import json
import sys
from ctypes import wintypes
from pathlib import Path

FICHERO = Path.home() / ".jarvis" / "secretos.dat"
MARCA = b"NEXO-DPAPI1\n"  # así empiezan los ficheros de claves cifrados (apis.env, correo.env, movil.env…)


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob(datos: bytes) -> _Blob:
    buf = ctypes.create_string_buffer(datos, len(datos))
    b = _Blob(len(datos), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    b._buf = buf  # que no se libere antes de tiempo
    return b


def dpapi(datos: bytes, cifrar: bool) -> bytes:
    """Cifra o descifra con la cuenta de Windows: otro usuario u otro ordenador no pueden leerlo."""
    c32, k32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    entrada, salida = _blob(datos), _Blob()
    f = c32.CryptProtectData if cifrar else c32.CryptUnprotectData
    if not f(ctypes.byref(entrada), None, None, None, None, 0, ctypes.byref(salida)):
        raise OSError("DPAPI no ha podido " + ("cifrar" if cifrar else "descifrar"))
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        k32.LocalFree(salida.pbData)


def portapapeles(texto: str) -> None:
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    if not u.OpenClipboard(None):
        raise OSError("portapapeles ocupado")
    try:
        u.EmptyClipboard()
        if texto:
            datos = texto.encode("utf-16-le") + b"\0\0"
            h = k.GlobalAlloc(0x0002, len(datos))
            p = k.GlobalLock(h)
            ctypes.memmove(p, datos, len(datos))
            k.GlobalUnlock(h)
            u.SetClipboardData(13, h)
    finally:
        u.CloseClipboard()


NO_CIFRAR = "no-cifrar"  # si este fichero está en la carpeta, sus claves se quedan en claro (el PC del dueño: las
#                           usan sus otros programas, que no saben descifrar). Los clientes no lo tienen.


def _en_claro(ruta: Path) -> bool:
    return (Path(ruta).parent / NO_CIFRAR).exists()


def escribir_texto(ruta: Path, texto: str) -> None:
    """Guarda un fichero de claves cifrado con la cuenta de Windows (de una vez: nunca queda a medias)."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_bytes(texto.encode("utf-8") if _en_claro(ruta) else MARCA + dpapi(texto.encode("utf-8"), True))
    tmp.replace(ruta)


def leer_texto(ruta: Path) -> str:
    """Lee un fichero de claves. Si aún estaba sin cifrar (de una versión anterior), lo cifra en ese momento.
    Lanza OSError si no existe o no se puede descifrar."""
    ruta = Path(ruta)
    datos = ruta.read_bytes()
    if datos.startswith(MARCA):
        return dpapi(datos[len(MARCA):], False).decode("utf-8")
    texto = datos.decode("utf-8-sig")
    if _en_claro(ruta):
        return texto
    try:
        escribir_texto(ruta, texto)
    except OSError:
        pass  # se sigue leyendo; la próxima vez se vuelve a intentar
    return texto


def _todos(fichero: Path = None) -> dict:
    f = Path(fichero or FICHERO)
    return json.loads(dpapi(f.read_bytes(), False)) if f.exists() else {}


def guardar(nombre: str, valor: str, fichero: Path = None) -> None:
    f = Path(fichero or FICHERO)
    d = _todos(f)
    if valor:
        d[nombre] = valor
    else:
        d.pop(nombre, None)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(dpapi(json.dumps(d).encode(), True))


def hay(nombre: str, fichero: Path = None) -> bool:
    return bool(_todos(fichero).get(nombre))


def leer(nombre: str, fichero: Path = None) -> str:
    """Solo para código que lo usa sin enseñarlo (nunca se imprime ni se registra)."""
    return _todos(fichero).get(nombre, "")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a or a[0] == "estado":
        print("saved: " + (", ".join(f"{k} ({len(v)} chars)" for k, v in _todos().items()) or "none"))
    elif a[0] == "copiar" and len(a) > 1 and hay(a[1]):
        portapapeles(leer(a[1]))
        print(f"{a[1]} copied: paste it with Ctrl+V, then run «vaciar»")
    elif a[0] == "vaciar":
        portapapeles("")
        print("clipboard empty")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
