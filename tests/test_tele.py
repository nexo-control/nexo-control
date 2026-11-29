import asyncio

import pytest

from nexo import tele


def test_orden_para_abrir_la_pagina_en_la_tele():
    o = tele.orden_abrir("adb.exe", "192.168.1.50:5555", "http://192.168.1.144:47402/tv?t=abc")
    assert o == ["adb.exe", "-s", "192.168.1.50:5555", "shell", "am", "start", "-a", "android.intent.action.VIEW",
                 "-d", "http://192.168.1.144:47402/tv?t=abc"]
    o = tele.orden_abrir("adb.exe", "x:5555", "http://u", navegador="com.tvbro")
    assert o[-2:] == ["-p", "com.tvbro"] or "com.tvbro" in o


class PantallaFalsa:
    def capturar(self, ancho=1280, calidad=60, cursor=None):
        self.cursor = cursor
        return b"\xff\xd8JPEG", 10, 5


def app_tele(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "tv.html").write_text("<title>Nexo TV</title>", encoding="utf-8")
    ejecutadas, vistos = [], []

    def ejecutar(orden):
        ejecutadas.append(orden)
        return 0, "connected to 192.168.1.50:5555" if "connect" in orden else ""

    t = tele.Tele({"idioma": "es", "ip": "192.168.1.50", "puerto_adb": 5555, "navegador": None, "puerto_pagina": 47402,
                   "ip_pc": "192.168.1.144", "adb": "adb.exe"}, ejecutar=ejecutar)
    p = PantallaFalsa()
    a = tele.crear_app_tele(t, p, web, viendo=vistos.append)
    return a, t, ejecutadas, vistos, p


async def test_compartir_abre_la_pagina_en_la_tele_con_clave_nueva(tmp_path):
    _, t, ejecutadas, _, _ = app_tele(tmp_path)
    r = t.compartir()
    assert r["ok"] is True
    assert ["adb.exe", "connect", "192.168.1.50:5555"] in ejecutadas
    abrir = ejecutadas[-1]
    assert abrir[-1] == f"http://192.168.1.144:47402/tv?t={t.clave}" and len(t.clave) >= 20
    clave1 = t.clave
    t.parar()
    assert t.clave is None
    t.compartir()
    assert t.clave != clave1


async def test_sin_ip_de_la_tele_lo_dice(tmp_path):
    t = tele.Tele({"idioma": "es", "ip": None, "puerto_adb": 5555, "navegador": None, "puerto_pagina": 47402, "ip_pc": "1.2.3.4",
                   "adb": "adb.exe"}, ejecutar=lambda o: (0, ""), buscar=lambda: [])
    r = t.compartir()
    assert r["ok"] is False and "tele" in r["error"].lower()


async def test_pagina_de_la_tele_solo_con_la_clave(aiohttp_client, tmp_path):
    a, t, _, vistos, p = app_tele(tmp_path)
    c = await aiohttp_client(a)
    assert (await c.get("/tv")).status == 403
    t.compartir()
    assert (await c.get("/tv?t=mala")).status == 403
    assert (await c.get(f"/tv?t={t.clave}")).status == 200
    ws = await c.ws_connect(f"/tv/ws?t={t.clave}")
    m = await asyncio.wait_for(ws.receive(), 5)
    assert m.data == b"\xff\xd8JPEG" and p.cursor is True  # en la tele se ve el puntero
    await ws.close()
    await asyncio.sleep(0.2)
    assert vistos == [True, False]


async def test_al_dejar_de_compartir_la_tele_se_corta(aiohttp_client, tmp_path):
    a, t, _, _, _ = app_tele(tmp_path)
    c = await aiohttp_client(a)
    t.compartir()
    clave = t.clave
    t.parar()
    assert (await c.get(f"/tv?t={clave}")).status == 403


def test_lista_de_aparatos_con_su_nombre():
    def ejecutar(orden):
        destino = orden[2] if orden[1] == "-s" else orden[-1]
        if orden[1] == "connect":
            return (0, "connected") if destino.startswith("192.168.1.50") else (0, "failed to authenticate")
        if "device_name" in orden:
            return 0, "Sala TV"
        return 0, ""

    t = tele.Tele({"idioma": "es", "ip": None, "puerto_adb": 5555, "navegador": None, "puerto_pagina": 47402, "ip_pc": "1.2.3.4",
                   "adb": "adb.exe"}, ejecutar=ejecutar, buscar=lambda: ["192.168.1.50", "192.168.1.77"])
    a = t.aparatos()
    assert a[0] == {"ip": "192.168.1.50", "nombre": "Sala TV", "listo": True}
    assert a[1]["ip"] == "192.168.1.77" and a[1]["listo"] is False


def test_compartir_en_el_aparato_elegido_y_lo_recuerda(tmp_path):
    ordenes = []
    t = tele.Tele({"idioma": "es", "ip": None, "puerto_adb": 5555, "navegador": None, "puerto_pagina": 47402, "ip_pc": "1.2.3.4",
                   "adb": "adb.exe"}, ejecutar=lambda o: (ordenes.append(o), (0, "connected"))[1],
                  buscar=lambda: [], recuerdo=tmp_path / "tele.json")
    assert t.compartir("192.168.1.60")["ok"]
    assert ["adb.exe", "connect", "192.168.1.60:5555"] in ordenes
    t2 = tele.Tele(dict(t.cfg, ip=None), ejecutar=lambda o: (0, "connected"), buscar=lambda: [],
                   recuerdo=tmp_path / "tele.json")
    assert t2.cfg["ip"] == "192.168.1.60"


def test_codigo_de_la_tele_vale_una_vez():
    t = tele.Tele({"ip": None, "puerto_adb": 5555, "navegador": None, "puerto_pagina": 47402, "ip_pc": "1.2.3.4",
                   "adb": "adb"}, ejecutar=lambda o: (0, ""), buscar=lambda: [])
    c = tele.CodigosTele(t)
    espera, codigo = c.nuevo()
    assert len(codigo) == 6 and codigo.isdigit() and c.estado(espera) is None
    assert c.vincular("000000" if codigo != "000000" else "111111") is False
    assert c.vincular(codigo) is True
    clave = c.estado(espera)
    assert clave and t.clave_valida(clave)  # con esa clave la tele ve la pantalla
    assert c.vincular(codigo) is False      # no se puede usar dos veces

def test_codigo_de_la_tele_caduca():
    ahora = [1000.0]
    t = tele.Tele({"ip": None, "adb": "adb"}, ejecutar=lambda o: (0, ""), buscar=lambda: [])
    c = tele.CodigosTele(t, reloj=lambda: ahora[0])
    espera, codigo = c.nuevo()
    ahora[0] += 11 * 60
    assert c.vincular(codigo) is False and c.estado(espera) is None

def test_demasiados_fallos_bloquean_los_codigos():
    t = tele.Tele({"ip": None, "adb": "adb"}, ejecutar=lambda o: (0, ""), buscar=lambda: [])
    c = tele.CodigosTele(t)
    _, codigo = c.nuevo()
    malo = "000000" if codigo != "000000" else "111111"
    for _ in range(20):
        c.vincular(malo)
    assert c.vincular(codigo) is False

async def test_por_internet_manda_varias_imagenes_sin_esperar_cada_listo():
    import asyncio

    class WsFalso:
        def __init__(self):
            self.closed, self.enviadas = False, 0
            self.cola = asyncio.Queue()

        async def send_bytes(self, b):
            self.enviadas += 1

        async def close(self):
            self.closed = True
            await self.cola.put(None)

        def __aiter__(self):
            return self

        async def __anext__(self):
            m = await self.cola.get()
            if m is None:
                raise StopAsyncIteration
            return m

    class PantallaFalsa:
        def capturar(self, *a, **k):
            return b"jpg", 1, 1
    t = tele.Tele({"ip": None, "adb": "adb"}, ejecutar=lambda o: (0, ""), buscar=lambda: [])
    t.clave = "k"
    ws = WsFalso()
    tarea = asyncio.ensure_future(tele.emitir(ws, t, "k", PantallaFalsa(), pausa=0, en_vuelo=3))
    await asyncio.sleep(0.3)
    assert ws.enviadas == 3  # tres en camino sin que la tele haya contestado aún
    t.clave = None
    await ws.close()
    await asyncio.wait_for(tarea, 2)
