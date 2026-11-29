import subprocess
import time

import pytest

from nexo import ventanas


def test_listar_da_titulo_y_programa():
    lista = ventanas.listar()
    assert lista and all({"hwnd", "titulo", "proceso", "pid", "minimizada"} <= set(v) for v in lista)


def test_buscar_por_nombre_de_programa_o_titulo():
    lista = [{"hwnd": 1, "titulo": "YouTube - Brave", "proceso": "brave.exe", "pid": 1, "minimizada": False},
             {"hwnd": 2, "titulo": "Kodi", "proceso": "kodi.exe", "pid": 2, "minimizada": False}]
    assert ventanas.buscar("kodi", lista)["hwnd"] == 2
    assert ventanas.buscar("Brave", lista)["hwnd"] == 1
    assert ventanas.buscar("youtube", lista)["hwnd"] == 1
    assert ventanas.buscar("photoshop", lista) is None


@pytest.fixture
def bloc():
    p = subprocess.Popen(["notepad.exe"])
    for _ in range(50):
        time.sleep(0.1)
        if any(v["pid"] == p.pid for v in ventanas.listar()):
            break
    yield p
    p.kill()


def test_traer_delante_pone_la_ventana_en_primer_plano(bloc):
    import ctypes
    otra = subprocess.Popen(["notepad.exe"])  # otra ventana encima
    time.sleep(1.5)
    try:
        v = ventanas.traer_delante(str(bloc.pid))
        assert v is not None
        time.sleep(0.3)
        assert ctypes.windll.user32.GetForegroundWindow() == v["hwnd"]
    finally:
        otra.kill()
