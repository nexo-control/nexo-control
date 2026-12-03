"""Actualizaciones firmadas: solo se instala lo que firma la llave de NexoControl, con la huella justa y sin salir de la
carpeta del programa; si algo falla a mitad, todo vuelve a como estaba."""
import base64
import hashlib
import io
import json
import zipfile

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from nexo import actualizar

PRIVADA = Ed25519PrivateKey.generate()
PUBLICA = base64.b64encode(PRIVADA.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()
URL = "https://web.ejemplo/actualizaciones/ultima.json"


def hacer_zip(ficheros: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, t in ficheros.items():
            z.writestr(n, t)
    return b.getvalue()


def anuncio(ver: str, datos: bytes, privada=PRIVADA, **cambios) -> dict:
    a = {"version": ver, "fichero": f"nexocontrol-{ver}.zip", "sha256": hashlib.sha256(datos).hexdigest(),
         "tamano": len(datos), "notas": {"es": "Arreglos", "en": "Fixes", "pt": "Correções"}}
    a["firma"] = actualizar.firmar(a, privada)
    a.update(cambios)
    return a


def montar(tmp_path, ficheros_zip, version_nueva="1.0.1", **cambios):
    carpeta = tmp_path / "programa"
    (carpeta / "nexo").mkdir(parents=True)
    (carpeta / "nexo" / "viejo.py").write_text("VIEJO", encoding="utf-8")
    (carpeta / "requirements.txt").write_text("aiohttp==1\n", encoding="utf-8")
    (carpeta / "config.json").write_text('{"mio": 1}', encoding="utf-8")
    datos = hacer_zip(ficheros_zip)
    a = anuncio(version_nueva, datos, **cambios)
    pedidos = []

    def bajar(url):
        pedidos.append(url)
        if url == URL:
            return json.dumps(a).encode()
        assert url == "https://web.ejemplo/actualizaciones/" + a["fichero"]
        return datos

    pip = []
    act = actualizar.Actualizador({"actualizaciones_url": URL, "actualizaciones_clave": PUBLICA}, carpeta=carpeta,
                                  datos=tmp_path / "datos", bajar=bajar, version="1.0.0",
                                  instalar_requisitos=lambda: pip.append(1) or True)
    return act, carpeta, pip


def test_mas_nueva():
    assert actualizar.mas_nueva("1.0.10", "1.0.9") and not actualizar.mas_nueva("1.0.0", "1.0.0")
    assert not actualizar.mas_nueva("raro", "1.0.0")


def test_comprueba_y_ve_la_version_nueva(tmp_path):
    act, _, _ = montar(tmp_path, {"nexo/viejo.py": "NUEVO"})
    e = act.comprobar()
    assert e["version"] == "1.0.0" and e["nueva"] == "1.0.1" and e["notas"]["es"] == "Arreglos"


def test_instala_cambia_solo_lo_del_programa_y_guarda_copia(tmp_path):
    act, carpeta, pip = montar(tmp_path, {"nexo/viejo.py": "NUEVO", "nexo/otro.py": "OTRO", "web/a.js": "A"})
    r = act.instalar()
    assert r == {"ok": True, "version": "1.0.1", "reiniciar": True}
    assert (carpeta / "nexo" / "viejo.py").read_text(encoding="utf-8") == "NUEVO"
    assert (carpeta / "web" / "a.js").read_text(encoding="utf-8") == "A"
    assert (carpeta / "config.json").read_text(encoding="utf-8") == '{"mio": 1}'
    assert (tmp_path / "datos" / "actualizaciones" / "antes-1.0.0" / "nexo" / "viejo.py").read_text(encoding="utf-8") == "VIEJO"
    assert pip == []  # requirements.txt no cambió: no se toca pip


def test_si_cambian_los_requisitos_se_instalan(tmp_path):
    act, carpeta, pip = montar(tmp_path, {"requirements.txt": "aiohttp==2\n"})
    assert act.instalar()["ok"] and pip == [1]


@pytest.mark.parametrize("cambio", [
    {"firma": base64.b64encode(b"x" * 64).decode()},   # firma falsa
    {"version": "9.9.9"},                               # cambiaron la versión después de firmar
    {"sha256": "0" * 64},                               # cambiaron la huella después de firmar
])
def test_sin_firma_buena_no_se_instala_nada(tmp_path, cambio):
    act, carpeta, _ = montar(tmp_path, {"nexo/viejo.py": "MALO"}, **cambio)
    assert act.comprobar()["nueva"] is None
    assert "error" in act.instalar()
    assert (carpeta / "nexo" / "viejo.py").read_text(encoding="utf-8") == "VIEJO"


def test_firmado_por_otra_llave_no_vale(tmp_path):
    act, carpeta, _ = montar(tmp_path, {"nexo/viejo.py": "MALO"}, privada=Ed25519PrivateKey.generate())
    assert "error" in act.instalar()
    assert (carpeta / "nexo" / "viejo.py").read_text(encoding="utf-8") == "VIEJO"


@pytest.mark.parametrize("nombre", ["../fuera.py", "config.json", "datos/x.json", ".venv/Lib/x.py", "C:/Windows/x.py",
                                    "/etc/x", "otra_cosa/x.py"])
def test_el_zip_no_puede_salir_del_programa(tmp_path, nombre):
    act, carpeta, _ = montar(tmp_path, {"nexo/viejo.py": "NUEVO", nombre: "MALO"})
    assert "error" in act.instalar()
    assert (carpeta / "nexo" / "viejo.py").read_text(encoding="utf-8") == "VIEJO"
    assert (carpeta / "config.json").read_text(encoding="utf-8") == '{"mio": 1}'


def test_si_fallan_los_requisitos_todo_vuelve_como_estaba(tmp_path):
    act, carpeta, _ = montar(tmp_path, {"nexo/viejo.py": "NUEVO", "nexo/nuevo.py": "N", "requirements.txt": "x==1\n"})
    act._instalar_requisitos = lambda: False
    assert "error" in act.instalar()
    assert (carpeta / "nexo" / "viejo.py").read_text(encoding="utf-8") == "VIEJO"
    assert not (carpeta / "nexo" / "nuevo.py").exists()
    assert (carpeta / "requirements.txt").read_text(encoding="utf-8") == "aiohttp==1\n"


def test_sin_version_nueva_no_hace_nada(tmp_path):
    act, carpeta, _ = montar(tmp_path, {"nexo/viejo.py": "NUEVO"}, version_nueva="1.0.0")
    assert act.comprobar()["nueva"] is None
    assert act.instalar() == {"error": "sin_novedad"}


def test_sin_internet_no_rompe(tmp_path):
    def bajar(url):
        raise OSError("sin red")

    act = actualizar.Actualizador({"actualizaciones_url": URL, "actualizaciones_clave": PUBLICA}, carpeta=tmp_path,
                                  datos=tmp_path / "d", bajar=bajar, version="1.0.0")
    assert act.comprobar() == {"version": "1.0.0", "nueva": None, "notas": {}}


def test_las_piezas_son_las_mismas_que_lleva_el_instalador():
    import ast
    from pathlib import Path
    arbol = ast.parse((Path(__file__).resolve().parent.parent / "instalador" / "construir.py").read_text(encoding="utf-8"))
    dentro = next(ast.literal_eval(n.value) for n in arbol.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "DENTRO")
    assert tuple(dentro) == actualizar.PIEZAS


def test_la_llave_publica_de_la_configuracion_es_valida():
    from nexo import config
    clave = config.POR_DEFECTO["actualizaciones_clave"] if hasattr(config, "POR_DEFECTO") else config.cargar(None)["actualizaciones_clave"]
    assert len(base64.b64decode(clave)) == 32
