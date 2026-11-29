"""Otros ordenadores en el móvil: una pestaña por cada PC con Nexo, a través de este PC (que hace de puente)."""
import json

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from nexo import equipos, movil

LLAVE = "llave-de-prueba-larga-0123456789"
LLAVE_SALON = "llave-del-pc-del-salon-9876543210"


def test_anadir_desde_el_enlace_de_vincular(tmp_path):
    ruta = tmp_path / "equipos.json"
    e = equipos.anadir("PC del salón", "https://nexo2.1-2-3-4.sslip.io/entrar?llave=" + LLAVE_SALON, ruta)
    assert e["id"] == "pc-del-salon" and e["url"] == "https://nexo2.1-2-3-4.sslip.io" and e["llave"] == LLAVE_SALON
    assert equipos.cargar(ruta) == [e]
    # el mismo nombre otra vez lo actualiza, no lo duplica
    equipos.anadir("PC del salón", "https://otra.example/entrar?llave=" + LLAVE_SALON, ruta)
    assert [x["url"] for x in equipos.cargar(ruta)] == ["https://otra.example"]


def test_enlace_sin_llave_no_vale(tmp_path):
    with pytest.raises(ValueError):
        equipos.anadir("Portátil", "https://nexo.example/", tmp_path / "e.json")


def test_quitar_y_fichero_que_no_existe(tmp_path):
    ruta = tmp_path / "e.json"
    assert equipos.cargar(ruta) == []
    equipos.anadir("Portátil", "https://p.example/entrar?llave=" + LLAVE_SALON, ruta)
    assert equipos.quitar("portatil", ruta) is True and equipos.cargar(ruta) == []
    assert equipos.quitar("portatil", ruta) is False


def test_lo_publico_no_lleva_la_llave():
    lista = [{"id": "salon", "nombre": "Salón", "url": "https://x", "llave": LLAVE_SALON}]
    assert equipos.publico(lista) == [{"id": "salon", "nombre": "Salón"}]


@pytest.fixture
async def pc_salon(tmp_path):
    """Otro PC con Nexo de verdad (su propia aplicación del móvil, con su llave)."""
    web_dir = tmp_path / "web2"
    web_dir.mkdir()
    (web_dir / "movil.html").write_text("x", encoding="utf-8")
    preguntas = []

    async def preguntar(t):
        preguntas.append(t)
        return f"Salón: {t}"

    vinc = movil.Vinculacion()
    app = movil.crear_app_movil(LLAVE_SALON, preguntar, transcribir=lambda p: "", carpeta_web=web_dir,
                                estado_pc=lambda: {"datos": {"cpu_temp": 47}, "avisos": [], "historial": []},
                                vinculacion=vinc)
    servidor = TestServer(app)
    servidor.vinc = vinc
    await servidor.start_server()
    servidor.preguntas = preguntas
    yield servidor
    await servidor.close()


@pytest.fixture
def app_principal(tmp_path):
    def crear(lista):
        web_dir = tmp_path / "web"
        web_dir.mkdir(exist_ok=True)
        (web_dir / "movil.html").write_text("x", encoding="utf-8")

        async def preguntar(t):
            return f"Aquí: {t}"

        return movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web_dir,
                                     equipos=lambda: lista)
    return crear


async def entrar(c):
    assert (await c.get(f"/entrar?llave={LLAVE}", allow_redirects=False)).status == 303


async def test_el_movil_ve_la_lista_de_ordenadores(aiohttp_client, app_principal):
    c = await aiohttp_client(app_principal([{"id": "salon", "nombre": "Salón", "url": "https://x", "llave": "k"}]))
    assert (await c.get("/equipos")).status == 403  # sin vincular, nada
    await entrar(c)
    assert await (await c.get("/equipos")).json() == [{"id": "salon", "nombre": "Salón"}]


async def test_estado_del_otro_pc_a_traves_de_este(aiohttp_client, app_principal, pc_salon):
    url = str(pc_salon.make_url("")).rstrip("/")
    c = await aiohttp_client(app_principal([{"id": "salon", "nombre": "Salón", "url": url, "llave": LLAVE_SALON}]))
    await entrar(c)
    d = await (await c.get("/equipo/salon/estado")).json()
    assert d["datos"]["cpu_temp"] == 47


async def test_hablar_con_el_otro_pc(aiohttp_client, app_principal, pc_salon):
    url = str(pc_salon.make_url("")).rstrip("/")
    c = await aiohttp_client(app_principal([{"id": "salon", "nombre": "Salón", "url": url, "llave": LLAVE_SALON}]))
    await entrar(c)
    r = await c.post("/equipo/salon/texto", json={"texto": "abre Kodi"}, headers={"Origin": f"http://{c.host}:{c.port}"})
    assert (await r.json())["respuesta"] == "Salón: abre Kodi" and pc_salon.preguntas == ["abre Kodi"]


async def test_otra_web_no_puede_mandar_al_otro_pc(aiohttp_client, app_principal, pc_salon):
    url = str(pc_salon.make_url("")).rstrip("/")
    c = await aiohttp_client(app_principal([{"id": "salon", "nombre": "Salón", "url": url, "llave": LLAVE_SALON}]))
    await entrar(c)
    r = await c.post("/equipo/salon/texto", json={"texto": "borra todo"}, headers={"Origin": "https://malvada.example"})
    assert r.status == 403 and pc_salon.preguntas == []


async def test_solo_las_rutas_permitidas_y_equipos_conocidos(aiohttp_client, app_principal, pc_salon):
    url = str(pc_salon.make_url("")).rstrip("/")
    c = await aiohttp_client(app_principal([{"id": "salon", "nombre": "Salón", "url": url, "llave": LLAVE_SALON}]))
    await entrar(c)
    assert (await c.get("/equipo/otro/estado")).status == 404
    assert (await c.get("/equipo/salon/pantalla/ws")).status == 404


async def test_otro_pc_apagado_da_aviso_claro(aiohttp_client, app_principal):
    c = await aiohttp_client(app_principal([{"id": "salon", "nombre": "Salón", "url": "http://127.0.0.1:9", "llave": "k"}]))
    await entrar(c)
    r = await c.get("/equipo/salon/estado")
    assert r.status == 502 and "desconectado" in (await r.json())["error"]


def test_rutas_permitidas_incluyen_el_audio_de_la_respuesta():
    assert equipos.permitida("GET", "audio/abc123")
    assert equipos.permitida("POST", "texto") and equipos.permitida("GET", "estado")
    assert not equipos.permitida("GET", "audio/../vscode/ajuste")
    assert not equipos.permitida("POST", "vscode/ajuste") and not equipos.permitida("GET", "pantalla/ws")


@pytest.fixture
def app_con_alta(tmp_path):
    web_dir = tmp_path / "web"
    web_dir.mkdir(exist_ok=True)
    (web_dir / "movil.html").write_text("x", encoding="utf-8")
    ruta = tmp_path / "equipos.json"

    async def preguntar(t):
        return t

    app = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web_dir,
                                equipos=lambda: equipos.cargar(ruta), equipos_ruta=ruta)
    app["ruta"] = ruta
    return app


async def test_anadir_ordenador_desde_el_movil(aiohttp_client, app_con_alta, pc_salon):
    c = await aiohttp_client(app_con_alta)
    await entrar(c)
    origen = {"Origin": f"http://{c.host}:{c.port}"}
    enlace = str(pc_salon.make_url(f"/entrar?llave={LLAVE_SALON}"))
    r = await c.post("/equipos/anadir", json={"nombre": "PC del salón", "enlace": enlace}, headers=origen)
    assert r.status == 200 and (await r.json())["id"] == "pc-del-salon"
    assert await (await c.get("/equipos")).json() == [{"id": "pc-del-salon", "nombre": "PC del salón"}]
    r = await c.post("/equipos/quitar", json={"id": "pc-del-salon"}, headers=origen)
    assert r.status == 200 and equipos.cargar(app_con_alta["ruta"]) == []


async def test_no_se_anade_si_la_llave_no_vale(aiohttp_client, app_con_alta, pc_salon):
    c = await aiohttp_client(app_con_alta)
    await entrar(c)
    enlace = str(pc_salon.make_url("/entrar?llave=una-llave-equivocada-0000"))
    r = await c.post("/equipos/anadir", json={"nombre": "Salón", "enlace": enlace},
                     headers={"Origin": f"http://{c.host}:{c.port}"})
    assert r.status == 400 and "llave" in (await r.json())["error"].lower()
    assert equipos.cargar(app_con_alta["ruta"]) == []


async def test_no_se_anade_si_no_contesta(aiohttp_client, app_con_alta):
    c = await aiohttp_client(app_con_alta)
    await entrar(c)
    r = await c.post("/equipos/anadir", json={"nombre": "Salón", "enlace": "http://127.0.0.1:9/entrar?llave=" + LLAVE_SALON},
                     headers={"Origin": f"http://{c.host}:{c.port}"})
    assert r.status == 400 and equipos.cargar(app_con_alta["ruta"]) == []


async def test_otra_web_no_puede_anadir_ordenadores(aiohttp_client, app_con_alta):
    c = await aiohttp_client(app_con_alta)
    await entrar(c)
    r = await c.post("/equipos/anadir", json={"nombre": "x", "enlace": "https://malo.example/entrar?llave=" + LLAVE_SALON},
                     headers={"Origin": "https://malvada.example"})
    assert r.status == 403 and equipos.cargar(app_con_alta["ruta"]) == []


async def test_anadir_con_la_direccion_y_el_codigo_de_6_cifras(aiohttp_client, app_con_alta, pc_salon):
    """Lo que de verdad enseña la pantalla del otro PC al pulsar «Vincular móvil»: su dirección y un código."""
    c = await aiohttp_client(app_con_alta)
    await entrar(c)
    codigo = pc_salon.vinc.nuevo_codigo()
    direccion = str(pc_salon.make_url("")).rstrip("/").replace("http://", "")  # sin «https://», como en la pantalla
    r = await c.post("/equipos/anadir", json={"nombre": "Salón", "direccion": "http://" + direccion, "codigo": codigo},
                     headers={"Origin": f"http://{c.host}:{c.port}"})
    assert r.status == 200, await r.text()
    guardado = equipos.cargar(app_con_alta["ruta"])[0]
    assert "llave" not in guardado or not guardado["llave"]  # no hace falta la llave del otro PC
    d = await (await c.get("/equipo/salon/estado")).json()
    assert d["datos"]["cpu_temp"] == 47


async def test_codigo_equivocado_no_anade(aiohttp_client, app_con_alta, pc_salon):
    c = await aiohttp_client(app_con_alta)
    await entrar(c)
    pc_salon.vinc.nuevo_codigo()
    r = await c.post("/equipos/anadir", json={"nombre": "Salón", "direccion": str(pc_salon.make_url("")), "codigo": "000000x"},
                     headers={"Origin": f"http://{c.host}:{c.port}"})
    assert r.status == 400 and "código" in (await r.json())["error"].lower()
    assert equipos.cargar(app_con_alta["ruta"]) == []
