"""Limpiezas seguras en dos pasos: simular() dice cuánto liberaría; ejecutar() borra.

Solo hay dos tipos: «temporales» (ficheros de %TEMP% con más de 24 h) y «papelera».
Nunca se siguen enlaces (junction o simbólicos) y nunca se toca nada dentro de las rutas intocables.
"""
import ctypes
import functools
import os
import stat
import time
from ctypes import wintypes
from pathlib import Path

TIPOS = ("temporales", "papelera")
HORAS_MINIMAS = 24


def _norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p))).rstrip("\\/")


def _larga(p) -> str:
    """La misma ruta con nombres largos (Windows puede escribirla con nombres cortos tipo DESKTO~1)."""
    buf = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.kernel32.GetLongPathNameW(str(p), buf, 32768):
        return buf.value
    return str(p)


@functools.lru_cache(maxsize=16)
def _bases(intocables: tuple) -> tuple:
    return tuple({f for i in intocables for f in (_norm(i), _norm(_larga(i)))})


def es_intocable(ruta: Path, intocables: list) -> bool:
    """Protegida si cae dentro de una carpeta intocable, la escriba Windows con nombres cortos o largos."""
    r = _norm(ruta)
    formas = {r, _norm(_larga(ruta))} if "~" in r else {r}  # solo hace falta mirar si hay nombres cortos
    for base in _bases(tuple(str(i) for i in intocables)):
        if any(x == base or x.startswith(base + os.sep) for x in formas):
            return True
    return False


def _es_enlace(ruta: str) -> bool:
    try:
        st = os.lstat(ruta)
    except OSError:
        return True  # si no se puede mirar, no se toca
    return bool(getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT) or stat.S_ISLNK(st.st_mode)


def _temporales_viejos(cfg: dict):
    """Devuelve (ruta, tamaño) de cada fichero borrable. Sin seguir enlaces."""
    raiz = os.environ.get("TEMP") or os.environ.get("TMP")
    intoc = cfg["intocables"]
    if not raiz or es_intocable(Path(raiz), intoc) or _es_enlace(raiz):
        return
    limite = time.time() - HORAS_MINIMAS * 3600
    for carpeta, subcarpetas, ficheros in os.walk(raiz, followlinks=False):
        subcarpetas[:] = [d for d in subcarpetas
                          if not _es_enlace(os.path.join(carpeta, d))
                          and not es_intocable(Path(carpeta, d), intoc)]
        for nombre in ficheros:
            ruta = os.path.join(carpeta, nombre)
            if _es_enlace(ruta) or es_intocable(Path(ruta), intoc):
                continue
            try:
                st = os.lstat(ruta)
            except OSError:
                continue
            # En Windows st_ctime es la fecha de creación: un archivo recién extraído de un zip conserva
            # su fecha de modificación antigua pero se acaba de crear
            if max(st.st_mtime, st.st_ctime) < limite:
                yield Path(ruta), st.st_size


class _SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


def _papelera() -> tuple:
    info = _SHQUERYRBINFO()
    info.cbSize = ctypes.sizeof(info)
    if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) != 0:
        return 0, 0
    return int(info.i64Size), int(info.i64NumItems)


def simular(tipo: str, cfg: dict) -> dict:
    if tipo == "temporales":
        lista = list(_temporales_viejos(cfg))
        return {"tipo": tipo, "bytes": sum(t for _, t in lista), "ficheros": len(lista)}
    if tipo == "papelera":
        tam, num = _papelera()
        return {"tipo": tipo, "bytes": tam, "ficheros": num}
    raise ValueError(f"Tipo de limpieza desconocido: {tipo}")


def ejecutar(tipo: str, cfg: dict) -> dict:
    if tipo == "temporales":
        liberados = errores = 0
        for ruta, tam in list(_temporales_viejos(cfg)):
            try:
                ruta.unlink()
                liberados += tam
            except OSError:
                errores += 1
        return {"tipo": tipo, "bytes_liberados": liberados, "errores": errores}
    if tipo == "papelera":
        tam, _ = _papelera()
        # SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
        r = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x1 | 0x2 | 0x4)
        ok = r == 0 or tam == 0
        return {"tipo": tipo, "bytes_liberados": tam if ok else 0, "errores": 0 if ok else 1}
    raise ValueError(f"Tipo de limpieza desconocido: {tipo}")
