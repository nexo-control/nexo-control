"""WhatsApp de NexoControl: lo que el cliente pide «por WhatsApp» le llega desde el número de NexoControl.

El cliente se une mandando un código desde su WhatsApp; el servidor solo escribe a ese número."""
import base64
import json

import pytest
from aiohttp.test_utils import TestClient, TestServer

from pro import licencias as lic, servidor, whatsapp as wa

ID = "a" * 32
SECRETO = "s" * 40


def evento(numero, texto, de_mi=False, lid=False):
    clave = {"remoteJid": (f"99{numero}@lid" if lid else f"{numero}@s.whatsapp.net"), "fromMe": de_mi, "id": "M1"}
    if lid:
        clave["senderPn"] = f"{numero}@s.whatsapp.net"
    return {"event": "messages.upsert", "instance": "nexo", "data": {"key": clave, "message": {"conversation": texto}}}


# --- la tabla de uniones ------------------------------------------------------------------------------------------

def test_codigo_y_union(tmp_path):
    e = wa.Enlaces(tmp_path / "wa.sqlite")
    codigo = e.pedir_codigo(ID, SECRETO, "es")
    assert codigo.startswith("NEXO-") and len(codigo) == 11
    assert e.numero(ID, SECRETO) is None
    assert e.unir("5584999990000", f"Conectar NexoControl: {codigo}") == (ID, "es")
    assert e.numero(ID, SECRETO) == "5584999990000"
    assert e.unir("5584999990000", f"otra vez {codigo}") is None  # el código vale una sola vez


def test_otro_secreto_no_puede_usar_esa_instalacion(tmp_path):
    e = wa.Enlaces(tmp_path / "wa.sqlite")
    e.unir("5584999990000", e.pedir_codigo(ID, SECRETO, "es"))
    with pytest.raises(wa.NoEsTuyo):
        e.pedir_codigo(ID, "otro" * 10, "es")
    assert e.numero(ID, "otro" * 10) is None


def test_codigo_caducado_o_inventado(tmp_path):
    ahora = [1000.0]
    e = wa.Enlaces(tmp_path / "wa.sqlite", reloj=lambda: ahora[0])
    codigo = e.pedir_codigo(ID, SECRETO, "pt")
    assert e.unir("5584999990000", "NEXO-ZZZZZZ") is None
    ahora[0] += wa.CADUCA + 1
    assert e.unir("5584999990000", codigo) is None


def test_datos_raros(tmp_path):
    e = wa.Enlaces(tmp_path / "wa.sqlite")
    for i, s in (("corto", SECRETO), (ID, "corto"), (ID, None)):
        with pytest.raises(ValueError):
            e.pedir_codigo(i, s, "es")


def test_soltar(tmp_path):
    e = wa.Enlaces(tmp_path / "wa.sqlite")
    e.unir("5584999990000", e.pedir_codigo(ID, SECRETO, "es"))
    e.soltar(ID, SECRETO)
    assert e.numero(ID, SECRETO) is None


def test_mensaje_del_aviso_de_evolution():
    assert wa.del_aviso(evento("5584999990000", "hola")) == ("5584999990000", "hola")
    assert wa.del_aviso(evento("5584999990000", "hola", lid=True)) == ("5584999990000", "hola")
    assert wa.del_aviso(evento("5584999990000", "hola", de_mi=True)) is None
    grupo = evento("1", "hola")
    grupo["data"]["key"]["remoteJid"] = "12036@g.us"
    assert wa.del_aviso(grupo) is None
    largo = evento("5584999990000", "x")
    largo["data"]["message"] = {"extendedTextMessage": {"text": "con enlace"}}
    assert wa.del_aviso(largo) == ("5584999990000", "con enlace")
    assert wa.del_aviso({"event": "connection.update", "data": {}}) is None
    assert wa.del_aviso("basura") is None


def test_evolution_manda_texto_y_archivos():
    pedidas = []
    ev = wa.Evolution("http://127.0.0.1:8080", "clave", "nexo", pedir=lambda url, cuerpo, cab: pedidas.append((url, cuerpo, cab)) or {})
    ev.enviar_texto("5584999990000", "hola")
    ev.enviar_archivo("5584999990000", b"\x89PNGdatos", "foto.png", "pie")
    ev.enviar_archivo("5584999990000", b"%PDF", "factura.pdf", "")
    assert pedidas[0] == ("http://127.0.0.1:8080/message/sendText/nexo", {"number": "5584999990000", "text": "hola"}, {"apikey": "clave"})
    url, cuerpo, _ = pedidas[1]
    assert url.endswith("/message/sendMedia/nexo") and cuerpo["mediatype"] == "image" and cuerpo["mimetype"] == "image/png"
    assert base64.b64decode(cuerpo["media"]) == b"\x89PNGdatos" and cuerpo["caption"] == "pie" and cuerpo["fileName"] == "foto.png"
    assert pedidas[2][1]["mediatype"] == "document"


# --- por la web -----------------------------------------------------------------------------------------------------

class Cobros:
    def activar(self, clave, nombre):
        raise lic.ClaveNoValida("no")

    def validar(self, clave, instancia):
        return "active"


class PuenteFalso:
    def __init__(self):
        self.textos, self.archivos = [], []

    def enviar_texto(self, numero, texto):
        self.textos.append((numero, texto))

    def enviar_archivo(self, numero, datos, nombre, pie):
        self.archivos.append((numero, datos, nombre, pie))


@pytest.fixture
async def cliente(tmp_path):
    alm = lic.Almacen(tmp_path / "pro.sqlite", base="r.ejemplo.com")
    puente = PuenteFalso()
    central = wa.Central(wa.Enlaces(tmp_path / "wa.sqlite"), puente, numero="5584000000000", llave_aviso="L" * 32)
    app = servidor.crear_app(alm, Cobros(), tmp_path / "llaves", ssh_host="s", usuario="u", whatsapp=central)
    c = TestClient(TestServer(app))
    await c.start_server()
    c.puente = puente
    yield c
    await c.close()


async def _unir(c, numero="5584999990000"):
    d = await (await c.post("/whatsapp/codigo", json={"instalacion": ID, "secreto": SECRETO, "idioma": "es"})).json()
    assert d["enlace"].startswith("https://wa.me/5584000000000?text=") and d["codigo"] in d["texto"]
    r = await c.post(f"/whatsapp/aviso/{'L' * 32}", json=evento(numero, d["texto"]))
    assert r.status == 200
    return d


async def test_unirse_y_recibir_desde_el_numero_de_nexo(cliente):
    d = await (await cliente.post("/whatsapp/estado", json={"instalacion": ID, "secreto": SECRETO})).json()
    assert d == {"disponible": True, "unido": False}
    await _unir(cliente)
    assert cliente.puente.textos and cliente.puente.textos[0][0] == "5584999990000"  # le confirma que ya está
    d = await (await cliente.post("/whatsapp/estado", json={"instalacion": ID, "secreto": SECRETO})).json()
    assert d == {"disponible": True, "unido": True}
    r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "nombre": "foto.png",
                                                     "archivo": base64.b64encode(b"\x89PNG").decode(), "pie": ""})
    assert (await r.json()) == {"ok": True}
    assert cliente.puente.archivos == [("5584999990000", b"\x89PNG", "foto.png", "")]
    r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "texto": "hola"})
    assert (await r.json()) == {"ok": True} and cliente.puente.textos[-1] == ("5584999990000", "hola")


async def test_sin_unir_no_se_manda_nada(cliente):
    r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "texto": "hola"})
    assert r.status == 409 and not cliente.puente.textos


async def test_no_se_puede_elegir_otro_numero(cliente):
    await _unir(cliente)
    r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "texto": "hola",
                                                     "numero": "34600000000"})
    await r.json()
    assert all(n == "5584999990000" for n, _ in cliente.puente.textos)


async def test_aviso_con_llave_mala_no_vale(cliente):
    d = await (await cliente.post("/whatsapp/codigo", json={"instalacion": ID, "secreto": SECRETO, "idioma": "es"})).json()
    r = await cliente.post(f"/whatsapp/aviso/{'X' * 32}", json=evento("5584999990000", d["texto"]))
    assert r.status == 404
    d = await (await cliente.post("/whatsapp/estado", json={"instalacion": ID, "secreto": SECRETO})).json()
    assert d["unido"] is False


async def test_tope_de_envios(cliente, monkeypatch):
    monkeypatch.setattr(wa, "ENVIOS_HORA", 3)
    await _unir(cliente)
    codigos = []
    for _ in range(5):
        r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "texto": "x"})
        codigos.append(r.status)
    assert codigos == [200, 200, 200, 429, 429]


async def test_archivo_grande_o_tipo_raro(cliente):
    await _unir(cliente)
    r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "nombre": "virus.exe",
                                                     "archivo": base64.b64encode(b"MZ").decode()})
    assert r.status == 400
    grande = base64.b64encode(b"0" * (wa.MAX_ARCHIVO + 1)).decode()
    r = await cliente.post("/whatsapp/enviar", json={"instalacion": ID, "secreto": SECRETO, "nombre": "a.png", "archivo": grande})
    assert r.status in (400, 413)


async def test_sin_numero_central_no_esta_disponible(tmp_path):
    alm = lic.Almacen(tmp_path / "pro.sqlite", base="r.ejemplo.com")
    central = wa.Central(wa.Enlaces(tmp_path / "wa.sqlite"), None, numero="", llave_aviso="")
    app = servidor.crear_app(alm, Cobros(), tmp_path / "llaves", ssh_host="s", usuario="u", whatsapp=central)
    async with TestClient(TestServer(app)) as c:
        d = await (await c.post("/whatsapp/estado", json={"instalacion": ID, "secreto": SECRETO})).json()
        assert d == {"disponible": False, "unido": False}
        assert (await c.post("/whatsapp/codigo", json={"instalacion": ID, "secreto": SECRETO})).status == 409


async def test_las_demas_rutas_siguen_con_su_limite_pequeno(cliente):
    r = await cliente.post("/activar", data=json.dumps({"x": "0" * 40000}), headers={"Content-Type": "application/json"})
    assert r.status == 413
