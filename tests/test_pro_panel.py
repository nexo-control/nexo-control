"""Servidor: lo que mandan los programas (latido, errores, reportes) y el panel del dueño (solo con su llave)."""
import pytest
from aiohttp.test_utils import TestClient, TestServer

from pro import instalaciones as ins, licencias as lic, servidor

ID1 = "a" * 32
TOKEN = "t" * 40


class Cobros:
    def validar(self, clave, instancia):
        return "active"


async def _cliente(tmp_path, token=TOKEN):
    alm = lic.Almacen(tmp_path / "pro.sqlite", base="r.ejemplo.com")
    app = servidor.crear_app(alm, Cobros(), tmp_path / "llaves", ssh_host="1.2.3.4", usuario="nexopro",
                             instalaciones=ins.Instalaciones(tmp_path / "i.sqlite"), panel_token=token)
    c = TestClient(TestServer(app))
    await c.start_server()
    return c


def _llave(t=TOKEN):
    return {"Authorization": f"Bearer {t}"}


@pytest.mark.asyncio
async def test_latido_error_y_reporte_del_programa(tmp_path):
    c = await _cliente(tmp_path)
    try:
        r = await c.post("/latido", json={"instalacion": ID1, "clave": "I-ABC123456", "version": "1.0.0", "so": "Windows 11", "idioma": "es"})
        assert r.status == 200 and (await r.json())["licencia"] == "active"
        assert (await c.post("/error", json={"instalacion": ID1, "version": "1.0.0", "texto": "fallo"})).status == 200
        r = await c.post("/reporte", json={"instalacion": ID1, "caso": 1, "tema": "voz", "tipo": "fallo", "resuelto": False,
                                           "resumen": "No le oye el micrófono"})
        assert r.status == 200
        assert (await c.get(f"/chat?instalacion={ID1}")).status in (404, 405)  # ya no hay chat con el dueño
    finally:
        await c.close()


@pytest.mark.asyncio
async def test_peticiones_malas_del_programa(tmp_path):
    c = await _cliente(tmp_path)
    try:
        assert (await c.post("/latido", json={"instalacion": "malo"})).status == 400
        assert (await c.post("/latido", data=b"no es json")).status == 400
        assert (await c.post("/error", json={"instalacion": ID1, "texto": "x"})).status == 400  # no ha avisado nunca
        assert (await c.post("/reporte", json={"instalacion": "malo", "caso": 1, "resumen": "x"})).status == 400
    finally:
        await c.close()


@pytest.mark.asyncio
async def test_demasiados_latidos_seguidos(tmp_path):
    c = await _cliente(tmp_path)
    try:
        codigos = [(await c.post("/latido", json={"instalacion": ID1})).status for _ in range(servidor.LIMITE_PROGRAMA + 2)]
        assert codigos[0] == 200 and codigos[-1] == 429
    finally:
        await c.close()


@pytest.mark.asyncio
async def test_panel_sin_llave_o_con_llave_mala_no_da_nada(tmp_path):
    c = await _cliente(tmp_path)
    try:
        for ruta in ("/panel/datos", "/panel/errores", "/panel/reportes"):
            assert (await c.get(ruta)).status == 401
            assert (await c.get(ruta, headers=_llave("x" * 40))).status == 401
    finally:
        await c.close()


@pytest.mark.asyncio
async def test_sin_llave_configurada_el_panel_no_existe(tmp_path):
    c = await _cliente(tmp_path, token="")
    try:
        assert (await c.get("/panel/datos", headers=_llave(""))).status == 404
    finally:
        await c.close()


@pytest.mark.asyncio
async def test_panel_con_llave(tmp_path):
    c = await _cliente(tmp_path)
    try:
        await c.post("/latido", json={"instalacion": ID1, "version": "1.0.0", "idioma": "es"})
        await c.post("/error", json={"instalacion": ID1, "version": "1.0.0", "texto": "fallo"})
        await c.post("/reporte", json={"instalacion": ID1, "caso": 1, "tema": "voz", "tipo": "queja", "resumen": "No le entiende"})
        d = await (await c.get("/panel/datos", headers=_llave())).json()
        assert d["estadisticas"]["total"] == 1 and d["instalaciones"][0]["id"] == ID1
        assert d["estadisticas"]["casos_sin_resolver"] == 1 and d["instalaciones"][0]["casos"] == 1
        err = (await (await c.get("/panel/errores", headers=_llave())).json())["errores"]
        assert err[0]["texto"] == "fallo"
        assert (await c.post("/panel/error_visto", json={"id": err[0]["id"]}, headers=_llave())).status == 200
        rep = await (await c.get("/panel/reportes?dias=7", headers=_llave())).json()
        assert rep["dias"] == 7 and rep["por_tema"]["voz"]["quejas"] == 1 and rep["casos"][0]["resumen"] == "No le entiende"
    finally:
        await c.close()


@pytest.mark.asyncio
async def test_pagina_del_panel_se_sirve_sin_datos(tmp_path):
    c = await _cliente(tmp_path)
    try:
        r = await c.get("/panel")
        html = await r.text()
        assert r.status == 200 and "<html" in html.lower() and ID1 not in html
        assert r.headers.get("X-Frame-Options") == "DENY" and "no-store" in r.headers.get("Cache-Control", "")
    finally:
        await c.close()


def test_ip_es_la_ultima_de_x_forwarded_for():
    class R:
        headers = {"X-Forwarded-For": "6.6.6.6, 1.2.3.4"}
        remote = "127.0.0.1"
    assert servidor._ip(R()) == "1.2.3.4"  # la primera la puede inventar cualquiera; la última la pone Caddy


@pytest.mark.asyncio
async def test_pocas_instalaciones_nuevas_por_ip(tmp_path):
    """Nadie puede llenar el panel de instalaciones falsas: como mucho unas pocas nuevas por IP y hora."""
    c = await _cliente(tmp_path)
    try:
        ids = [f"{i:032x}" for i in range(servidor.LIMITE_NUEVAS + 2)]
        codigos = [(await c.post("/latido", json={"instalacion": i})).status for i in ids]
        assert codigos[:servidor.LIMITE_NUEVAS] == [200] * servidor.LIMITE_NUEVAS and codigos[-1] == 429
        assert (await c.post("/latido", json={"instalacion": ids[0]})).status == 200  # las que ya existen siguen
    finally:
        await c.close()


class PaisesFalsos:
    def de(self, ip):
        return {"1.2.3.4": "ES"}.get(ip, "")


@pytest.mark.asyncio
async def test_el_pais_sale_de_la_ip_y_no_de_lo_que_mande_el_programa(tmp_path):
    alm = lic.Almacen(tmp_path / "pro.sqlite", base="r.ejemplo.com")
    i = ins.Instalaciones(tmp_path / "i.sqlite")
    app = servidor.crear_app(alm, Cobros(), tmp_path / "llaves", ssh_host="1.2.3.4", usuario="nexopro",
                             instalaciones=i, panel_token=TOKEN, paises=PaisesFalsos())
    c = TestClient(TestServer(app))
    await c.start_server()
    try:
        r = await c.post("/latido", json={"instalacion": ID1, "pais": "US"},
                         headers={"X-Forwarded-For": "9.9.9.9, 1.2.3.4", "CF-IPCountry": "FR"})
        assert r.status == 200
        assert i.lista()[0]["pais"] == "ES"
    finally:
        await c.close()


def test_sin_base_de_paises_no_hay_pais(tmp_path):
    from pro import paises
    assert paises.Paises(tmp_path / "no.mmdb").de("1.2.3.4") == ""
