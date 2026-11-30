"""Plan Pro: la plataforma de cobros (Creem) y el servidor web que consultan Caddy y los ordenadores."""
import io
import json
import urllib.error

import pytest
from aiohttp.test_utils import TestClient, TestServer

from pro import creem, licencias as lic, servidor

PUB = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGq0xRZmW1bVtE7m0yDk7sJbF2c0nT0b4q9mJ1o3dXyZ pc-casa"


# --- Creem ---------------------------------------------------------------------------------------------------------

class Respuesta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _falso(monkeypatch, codigo=200, cuerpo=None):
    pedidas = []

    def abrir(req, timeout=None):
        pedidas.append(req)
        datos = json.dumps(cuerpo or {}).encode()
        if codigo >= 400:
            raise urllib.error.HTTPError(req.full_url, codigo, "error", {}, io.BytesIO(datos))
        return Respuesta(datos)

    monkeypatch.setattr(creem.urllib.request, "urlopen", abrir)
    return pedidas


def test_creem_activar_manda_la_clave_con_la_clave_de_api(monkeypatch):
    pedidas = _falso(monkeypatch, cuerpo={"status": "active", "instance": [{"id": "ins_1"}]})
    c = creem.Creem("api-key-de-prueba", "https://test-api.creem.io")
    assert c.activar("K-1", "PC de casa") == {"estado": "active", "instancia": "ins_1"}
    req = pedidas[0]
    assert req.full_url == "https://test-api.creem.io/v1/licenses/activate"
    assert req.get_header("X-api-key") == "api-key-de-prueba"
    assert json.loads(req.data) == {"key": "K-1", "instance_name": "PC de casa"}


def test_creem_instancia_como_objeto_tambien_vale(monkeypatch):
    _falso(monkeypatch, cuerpo={"status": "active", "instance": {"id": "ins_9"}})
    assert creem.Creem("k").activar("K", "PC")["instancia"] == "ins_9"


def test_creem_clave_mala_o_sin_huecos(monkeypatch):
    for codigo in (400, 403, 404, 410):
        _falso(monkeypatch, codigo, {"message": "no"})
        with pytest.raises(lic.ClaveNoValida):
            creem.Creem("k").activar("K", "PC")


def test_creem_validar(monkeypatch):
    pedidas = _falso(monkeypatch, cuerpo={"status": "expired"})
    assert creem.Creem("k").validar("K", "ins_1") == "expired"
    assert json.loads(pedidas[0].data) == {"key": "K", "instance_id": "ins_1"}
    _falso(monkeypatch, 410, {})
    assert creem.Creem("k").validar("K", "ins_1") == "expired"


def test_creem_caido_no_es_lo_mismo_que_clave_mala(monkeypatch):
    _falso(monkeypatch, 503, {})
    with pytest.raises(OSError):
        creem.Creem("k").validar("K", "ins_1")


def test_creem_sin_clave_de_api_no_arranca():
    with pytest.raises(RuntimeError):
        creem.Creem("")


# --- servidor web --------------------------------------------------------------------------------------------------

class Cobros:
    def __init__(self):
        self.estado = "active"

    def activar(self, clave, nombre):
        if clave != "BUENA":
            raise lic.ClaveNoValida("no")
        return {"estado": self.estado, "instancia": "i1"}

    def validar(self, clave, instancia):
        return self.estado


@pytest.fixture
async def cliente(tmp_path):
    alm = lic.Almacen(tmp_path / "pro.sqlite", base="r.ejemplo.com")
    cobros = Cobros()
    app = servidor.crear_app(alm, cobros, tmp_path / "llaves", ssh_host="ssh.ejemplo.com", usuario="nexopro")
    c = TestClient(TestServer(app))
    await c.start_server()
    c.alm, c.cobros, c.llaves = alm, cobros, tmp_path / "llaves"
    yield c
    await c.close()


async def test_activar_por_la_web(cliente):
    r = await cliente.post("/activar", json={"clave": "BUENA", "nombre": "PC", "llave": PUB})
    assert r.status == 200
    d = await r.json()
    assert d["dominio"].endswith(".r.ejemplo.com") and d["servidor"] == "ssh.ejemplo.com" and d["usuario"] == "nexopro"
    assert f'permitlisten="127.0.0.1:{d["puerto"]}" {PUB}' in cliente.llaves.read_text()


async def test_activar_con_clave_mala_o_datos_raros(cliente):
    r = await cliente.post("/activar", json={"clave": "MALA", "nombre": "PC", "llave": PUB})
    assert r.status == 402 and "error" in await r.json()
    r = await cliente.post("/activar", json={"clave": "BUENA", "llave": "nada"})
    assert r.status == 400
    r = await cliente.post("/activar", data="no es json")
    assert r.status == 400


async def test_caddy_pregunta_el_certificado_y_el_puerto(cliente):
    d = await (await cliente.post("/activar", json={"clave": "BUENA", "nombre": "PC", "llave": PUB})).json()
    assert (await cliente.get("/tls", params={"domain": d["dominio"]})).status == 200
    assert (await cliente.get("/tls", params={"domain": "otro.r.ejemplo.com"})).status == 404
    r = await cliente.get("/auth", headers={"X-Forwarded-Host": d["dominio"]})
    assert r.status == 200 and r.headers["X-Nexo-Puerto"] == str(d["puerto"])
    r = await cliente.get("/auth", headers={"X-Forwarded-Host": "otro.r.ejemplo.com"})
    assert r.status == 402 and "X-Nexo-Puerto" not in r.headers


async def test_revisar_corta_y_rehace_las_llaves(cliente):
    d = await (await cliente.post("/activar", json={"clave": "BUENA", "nombre": "PC", "llave": PUB})).json()
    cliente.cobros.estado = "expired"
    servidor.revisar_ahora(cliente.app)
    assert cliente.llaves.read_text() == ""
    r = await cliente.get("/auth", headers={"X-Forwarded-Host": d["dominio"]})
    assert r.status == 402
