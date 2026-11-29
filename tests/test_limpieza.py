import os
import subprocess
import time
from pathlib import Path

import pytest

from nexo import config, limpieza


def _viejo(f: Path, horas=48, tambien_creacion=True):
    """Envejece el archivo. Con tambien_creacion, también su fecha de creación (como un temporal de verdad)."""
    t = time.time() - horas * 3600
    os.utime(f, (t, t))
    if tambien_creacion:
        poner_creacion(f, t)


def poner_creacion(f: Path, t: float):
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = wintypes.HANDLE
    h = k.CreateFileW(str(f), 0x100, 0x7, None, 3, 0x02000000, None)  # FILE_WRITE_ATTRIBUTES, abrir existente
    ft = int((t + 11644473600) * 10_000_000)
    creado = wintypes.FILETIME(ft & 0xFFFFFFFF, ft >> 32)
    assert k.SetFileTime(wintypes.HANDLE(h), ctypes.byref(creado), None, None)
    k.CloseHandle(wintypes.HANDLE(h))


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    temp = tmp_path / "Temp"
    temp.mkdir()
    sagrado = tmp_path / "Sagrado"
    sagrado.mkdir()
    (sagrado / "importante.txt").write_text("no borrar")
    _viejo(sagrado / "importante.txt")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["intocables"] = [str(sagrado)]
    monkeypatch.setenv("TEMP", str(temp))
    return cfg, temp, sagrado


def test_viejo_cuenta_y_nuevo_no(entorno):
    cfg, temp, _ = entorno
    (temp / "viejo.tmp").write_bytes(b"x" * 1000)
    _viejo(temp / "viejo.tmp")
    (temp / "nuevo.tmp").write_bytes(b"y" * 500)
    s = limpieza.simular("temporales", cfg)
    assert s == {"tipo": "temporales", "bytes": 1000, "ficheros": 1}
    assert (temp / "viejo.tmp").exists()  # simular no borra


def test_ejecutar_borra_solo_lo_viejo(entorno):
    cfg, temp, _ = entorno
    sub = temp / "carpeta"
    sub.mkdir()
    (sub / "viejo.log").write_bytes(b"x" * 300)
    _viejo(sub / "viejo.log")
    (temp / "nuevo.tmp").write_bytes(b"y")
    r = limpieza.ejecutar("temporales", cfg)
    assert r["bytes_liberados"] == 300 and r["errores"] == 0
    assert not (sub / "viejo.log").exists()
    assert (temp / "nuevo.tmp").exists()


def test_ruta_dentro_de_intocable(entorno):
    cfg, _, sagrado = entorno
    intoc = [Path(p) for p in cfg["intocables"]]
    assert limpieza.es_intocable(sagrado / "a" / "b.txt", intoc)
    assert limpieza.es_intocable(sagrado, intoc)
    assert not limpieza.es_intocable(sagrado.parent / "Otro", intoc)


def test_enlace_dentro_de_temp_hacia_intocable_no_se_sigue(entorno):
    cfg, temp, sagrado = entorno
    enlace = temp / "enlace"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(enlace), str(sagrado)], check=True, capture_output=True)
    s = limpieza.simular("temporales", cfg)
    assert s["ficheros"] == 0
    limpieza.ejecutar("temporales", cfg)
    assert (sagrado / "importante.txt").exists()


def test_temp_dentro_de_intocable_no_limpia_nada(entorno):
    cfg, temp, _ = entorno
    (temp / "viejo.tmp").write_bytes(b"x")
    _viejo(temp / "viejo.tmp")
    cfg["intocables"].append(str(temp))
    assert limpieza.simular("temporales", cfg)["ficheros"] == 0


def test_fichero_en_uso_cuenta_como_error(entorno, monkeypatch):
    cfg, temp, _ = entorno
    (temp / "bloqueado.tmp").write_bytes(b"x")
    _viejo(temp / "bloqueado.tmp")

    def falla(self, *a, **k):
        raise PermissionError("en uso")

    monkeypatch.setattr(Path, "unlink", falla)
    r = limpieza.ejecutar("temporales", cfg)
    assert r["errores"] == 1 and r["bytes_liberados"] == 0


def test_tipo_desconocido_da_error(entorno):
    cfg, _, _ = entorno
    with pytest.raises(ValueError):
        limpieza.simular("windows", cfg)


def test_recien_descomprimido_con_fecha_vieja_no_se_borra(entorno):
    # Al extraer un zip el archivo conserva su fecha de modificación antigua, pero se acaba de crear
    cfg, temp, _ = entorno
    (temp / "Temp1_fotos.zip").mkdir()
    f = temp / "Temp1_fotos.zip" / "documento.txt"
    f.write_text("lo estoy editando")
    _viejo(f, horas=24 * 400, tambien_creacion=False)
    assert limpieza.simular("temporales", cfg)["ficheros"] == 0
    limpieza.ejecutar("temporales", cfg)
    assert f.exists()


def test_intocable_aunque_la_ruta_venga_con_nombres_cortos(tmp_path):
    import ctypes
    larga = tmp_path / "Carpeta con nombre largo de verdad"
    larga.mkdir()
    (larga / "dentro.txt").write_text("x")
    buf = ctypes.create_unicode_buffer(1024)
    ctypes.windll.kernel32.GetShortPathNameW(str(larga / "dentro.txt"), buf, 1024)
    corta = buf.value
    if "~" not in corta:
        import pytest
        pytest.skip("este disco no guarda nombres cortos")
    assert limpieza.es_intocable(corta, [str(larga)])
    assert limpieza.es_intocable(larga / "dentro.txt", [corta.rsplit("\\", 1)[0]])
