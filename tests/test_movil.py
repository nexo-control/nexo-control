import asyncio
from pathlib import Path

import pytest

from nexo import audio, movil

AUDIO = Path(__file__).parent / "audio"
LLAVE = "llave-de-prueba-larga-0123456789"


def test_decodificar_webm_del_movil():
    a = audio.decodificar((AUDIO / "orden.webm").read_bytes())
    assert a.dtype.name == "float32" and 1.0 < len(a) / 16000 < 4.0


def test_decodificar_basura_da_vacio():
    assert len(audio.decodificar(b"esto no es audio")) == 0


@pytest.fixture
def app(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("<title>Nexo móvil</title>", encoding="utf-8")
    preguntas = []

    async def preguntar(texto):
        preguntas.append(texto)
        return f"Hecho: {texto}"

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda pcm: "abre la calculadora", carpeta_web=web)
    a["preguntas"] = preguntas
    return a


async def entrar(c):
    r = await c.get(f"/entrar?llave={LLAVE}", allow_redirects=False)
    assert r.status == 303
    return r


async def test_sin_llave_no_se_ve_nada(aiohttp_client, app):
    c = await aiohttp_client(app)
    r = await c.get("/", allow_redirects=False)
    assert r.status == 303 and r.headers["Location"] == "/entrar"  # a la página del código
    assert (await c.get("/movil.html")).status == 403
    assert (await c.post("/texto", json={"texto": "borra todo"})).status == 403
    assert app["preguntas"] == []


async def test_llave_equivocada_no_entra(aiohttp_client, app):
    c = await aiohttp_client(app)
    r = await c.get("/entrar?llave=otra-cosa", allow_redirects=False)
    assert r.status == 403
    assert (await c.get("/", allow_redirects=False)).status == 303


async def test_con_la_llave_queda_recordado(aiohttp_client, app):
    c = await aiohttp_client(app)
    await entrar(c)
    r = await c.get("/")
    assert r.status == 200 and "Nexo" in await r.text()


async def test_texto_llega_a_nexo(aiohttp_client, app):
    c = await aiohttp_client(app)
    await entrar(c)
    r = await c.post("/texto", json={"texto": "abre Kodi"}, headers={"Origin": f"http://{c.host}:{c.port}"})
    assert (await r.json())["respuesta"] == "Hecho: abre Kodi"


async def test_voz_se_transcribe_y_llega(aiohttp_client, app):
    c = await aiohttp_client(app)
    await entrar(c)
    r = await c.post("/voz", data=(AUDIO / "orden.webm").read_bytes(),
                     headers={"Origin": f"http://{c.host}:{c.port}", "Content-Type": "audio/webm"})
    d = await r.json()
    assert d["oido"] == "abre la calculadora" and d["respuesta"] == "Hecho: abre la calculadora"


async def test_otra_web_no_puede_mandar_con_la_cookie(aiohttp_client, app):
    c = await aiohttp_client(app)
    await entrar(c)
    r = await c.post("/texto", json={"texto": "abre Kodi"}, headers={"Origin": "https://malvada.example"})
    assert r.status == 403 and app["preguntas"] == []


async def test_demasiados_intentos_bloquean(aiohttp_client, app):
    c = await aiohttp_client(app)
    for _ in range(movil.MAX_FALLOS):
        await c.get("/entrar?llave=mal", allow_redirects=False)
    r = await c.get(f"/entrar?llave={LLAVE}", allow_redirects=False)
    assert r.status == 429


def test_llave_se_crea_una_vez_y_se_guarda(tmp_path):
    f = tmp_path / "movil.env"
    a = movil.cargar_llave(f)
    assert len(a) >= 40 and movil.cargar_llave(f) == a


async def test_el_movil_recoge_los_avisos_que_han_sonado(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")

    async def preguntar(t):
        return t

    sonados = lambda: [{"momento": 100.0, "texto": "Te recuerdo: regar."}, {"momento": 200.0, "texto": "Otro."}]
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, sonados=sonados)
    c = await aiohttp_client(a)
    assert (await c.get("/avisos?desde=0")).status == 403
    await entrar(c)
    d = await (await c.get("/avisos?desde=150")).json()
    assert [x["texto"] for x in d["avisos"]] == ["Otro."] and d["ahora"] > 0


async def test_el_movil_ve_lo_mismo_que_la_pantalla(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")

    async def preguntar(t):
        return t

    estado_pc = lambda: {"datos": {"cpu_uso": 12}, "avisos": [{"nivel": "ok", "texto": "Todo en orden"}],
                         "historial": [{"quien": "tu", "texto": "hola"}]}
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, estado_pc=estado_pc)
    c = await aiohttp_client(a)
    assert (await c.get("/estado")).status == 403
    await entrar(c)
    d = await (await c.get("/estado")).json()
    assert d["datos"]["cpu_uso"] == 12 and d["avisos"][0]["texto"] == "Todo en orden" and d["historial"][0]["texto"] == "hola"


def test_codigo_de_vinculacion_sirve_una_vez_y_caduca(monkeypatch):
    v = movil.Vinculacion()
    ahora = [1000.0]
    monkeypatch.setattr(movil.time, "monotonic", lambda: ahora[0])
    c = v.nuevo_codigo()
    assert len(c) == 6 and c.isdigit()
    assert v.comprobar("000000" if c != "000000" else "111111") is False
    assert v.comprobar(c) is True
    assert v.comprobar(c) is False  # una sola vez
    c2 = v.nuevo_codigo()
    ahora[0] += movil.SEGUNDOS_CODIGO + 1
    assert v.comprobar(c2) is False  # caducado


def test_demasiados_fallos_anulan_el_codigo():
    v = movil.Vinculacion()
    c = v.nuevo_codigo()
    malo = "000000" if c != "000000" else "111111"
    for _ in range(movil.MAX_FALLOS_CODIGO):
        v.comprobar(malo)
    assert v.comprobar(c) is False


async def test_vincular_con_el_codigo_de_la_tele(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    (web / "vincular.html").write_text("<title>Vincular</title>", encoding="utf-8")

    async def preguntar(t):
        return t

    v = movil.Vinculacion()
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, vinculacion=v)
    c = await aiohttp_client(a)
    r = await c.get("/entrar")  # sin llave: la página para escribir el código
    assert r.status == 200 and "Vincular" in await r.text()
    origen = {"Origin": f"http://{c.host}:{c.port}"}
    r = await c.post("/vincular", json={"codigo": "123"}, headers=origen)
    assert r.status == 403
    r = await c.post("/vincular", json={"codigo": v.nuevo_codigo()}, headers=origen)
    assert r.status == 200 and (await r.json())["ok"] is True
    assert (await c.get("/")).status == 200  # ya queda recordado


@pytest.fixture
def app_voz(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    preguntas = []

    async def preguntar(t):
        preguntas.append(t)
        return f"Respuesta a {t}"

    async def sintetizar(texto):
        return b"MP3:" + texto.encode("utf-8")

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "abre la calculadora", carpeta_web=web,
                              sintetizar=sintetizar)
    a["preguntas"] = preguntas
    return a


async def test_la_respuesta_llega_hablada_con_audio(aiohttp_client, app_voz):
    c = await aiohttp_client(app_voz)
    await entrar(c)
    d = await (await c.post("/texto", json={"texto": "hola"}, headers={"Origin": f"http://{c.host}:{c.port}"})).json()
    r = await c.get(d["audio"])
    assert r.status == 200 and await r.read() == "MP3:Respuesta a hola".encode()
    assert r.headers["Content-Type"] == "audio/mpeg"


async def test_repite_dice_lo_ultimo_sin_preguntar_otra_vez(aiohttp_client, app_voz):
    c = await aiohttp_client(app_voz)
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}"}
    await c.post("/texto", json={"texto": "¿cómo está el ordenador?"}, headers=o)
    for frase in ("Repite", "¿Qué has dicho?", "repítelo, por favor", "otra vez"):
        d = await (await c.post("/texto", json={"texto": frase}, headers=o)).json()
        assert d["respuesta"] == "Respuesta a ¿cómo está el ordenador?"
    assert app_voz["preguntas"] == ["¿cómo está el ordenador?"]


async def test_el_audio_tambien_pide_permiso(aiohttp_client, app_voz):
    c = await aiohttp_client(app_voz)
    assert (await c.get("/audio/abc")).status == 403


async def test_la_pagina_y_sus_ficheros_no_se_quedan_viejos(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    (web / "movil.js").write_text("// js", encoding="utf-8")

    async def preguntar(t):
        return t

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web)
    c = await aiohttp_client(a)
    await entrar(c)
    r = await c.get("/movil.js")
    assert r.status == 200 and "no-cache" in r.headers.get("Cache-Control", "")



def wav(segundos: float) -> bytes:
    import io
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"\x00\x00" * int(16000 * segundos))
    return b.getvalue()


async def test_audio_de_medio_segundo_no_se_transcribe_ni_se_pregunta(aiohttp_client, app_voz):
    c = await aiohttp_client(app_voz)
    await entrar(c)
    r = await c.post("/voz", data=wav(0.5), headers={"Origin": f"http://{c.host}:{c.port}", "Content-Type": "audio/wav"})
    d = await r.json()
    assert d["respuesta"] == movil.MUY_CORTO and app_voz["preguntas"] == []


async def test_movil_manda_a_vscode_y_recoge_su_respuesta(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    mandados = []

    async def preguntar(t):
        return "no"

    async def a_vscode(t):
        mandados.append(t)
        return "Hecho, me pongo a ello."

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, vscode=a_vscode,
                              vscode_respuestas=lambda: [{"momento": 10.0, "texto": "Listo"}])
    c = await aiohttp_client(a)
    await entrar(c)
    r = await c.post("/texto?destino=vscode", json={"texto": "arregla la web"},
                     headers={"Origin": f"http://{c.host}:{c.port}"})
    assert (await r.json())["respuesta"] == "Hecho, me pongo a ello." and mandados == ["arregla la web"]
    d = await (await c.get("/avisos?desde=5")).json()
    assert d["vscode"] == [{"momento": 10.0, "texto": "Listo", "audio": None}]


async def test_movil_se_apunta_a_los_avisos(aiohttp_client, tmp_path):
    from nexo import push
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    (web / "sw.js").write_text("// sw", encoding="utf-8")

    async def preguntar(t):
        return "no"

    sus = push.Suscripciones(tmp_path / "sus.json")
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web,
                              push_clave=lambda: "CLAVE", push_suscripciones=sus)
    c = await aiohttp_client(a)
    assert (await c.get("/sw.js")).status == 200  # el navegador lo pide sin galleta a veces: es público
    await entrar(c)
    assert (await (await c.get("/push/clave")).json())["clave"] == "CLAVE"
    sub = {"endpoint": "https://fcm.googleapis.com/x", "keys": {"p256dh": "a", "auth": "b"}}
    r = await c.post("/push/alta", json=sub, headers={"Origin": f"http://{c.host}:{c.port}"})
    assert r.status == 200 and sus.lista() == [sub]
    r = await c.post("/push/alta", json=sub, headers={"Origin": "https://otra.web"})
    assert r.status == 403


class PantallaFalsa:
    def __init__(self):
        self.hechos = []

    def capturar(self, ancho=1280, calidad=60, cursor=None):
        self.cursores = getattr(self, "cursores", []) + [cursor]
        return b"\xff\xd8JPEG", 10, 5

    def monitores(self):
        return 2

    def elegida(self):
        return getattr(self, "n", 1)

    def elegir(self, n):
        if 1 <= n <= 2:
            self.n = n

    def clic(self, x, y, boton="izquierdo"):
        self.hechos.append(("clic", x, y, boton))

    def rueda(self, pasos):
        self.hechos.append(("rueda", pasos))

    def tecla(self, t):
        self.hechos.append(("tecla", t))

    def escribir(self, t):
        self.hechos.append(("escribir", t))

    def mover(self, dx, dy):
        self.hechos.append(("mover", dx, dy))

    def clic_aqui(self, boton="izquierdo"):
        self.hechos.append(("clic_aqui", boton))

    def boton_izquierdo(self, apretado):
        self.hechos.append(("boton", apretado))

    def mover_a(self, x, y):
        self.hechos.append(("mover_a", x, y))

    def boton(self, nombre, apretado):
        self.hechos.append(("raton", nombre, apretado))

    def tecla_libre(self, t):
        self.hechos.append(("tecla_libre", t))


@pytest.fixture
def app_pantalla(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    (web / "escritorio.html").write_text("<title>Nexo escritorio</title>", encoding="utf-8")
    viendo = []

    async def preguntar(t):
        return "no"

    p = PantallaFalsa()
    class TeleFalsa:
        def __init__(self):
            self.cfg = {"ip": "192.168.1.50"}
            self.hechos = []

        def aparatos(self):
            return [{"ip": "192.168.1.50", "nombre": "Sala TV", "listo": True}]

        def compartir(self, ip=None):
            self.hechos.append(("compartir", ip))
            return {"ok": True}

        def parar(self):
            self.hechos.append(("parar",))
            return {"ok": True}

    t = TeleFalsa()
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda q: "", carpeta_web=web, pantalla=p,
                              viendo_pantalla=viendo.append, tele=t)
    a["tele_falsa"] = t
    a["pantalla_falsa"], a["viendo"] = p, viendo
    return a


async def test_pantalla_manda_imagenes_y_recibe_toques(aiohttp_client, app_pantalla):
    import asyncio
    c = await aiohttp_client(app_pantalla)
    await entrar(c)
    ws = await c.ws_connect("/pantalla/ws", headers={"Origin": f"http://{c.host}:{c.port}"})
    m = await asyncio.wait_for(ws.receive(), 5)
    assert m.data == b"\xff\xd8JPEG"
    await ws.send_json({"tipo": "clic", "x": 0.5, "y": 0.25, "boton": "derecho"})
    await ws.send_json({"tipo": "tecla", "tecla": "enter"})
    await ws.send_json({"tipo": "escribir", "texto": "hola"})
    await ws.send_json({"tipo": "rueda", "pasos": -3})
    await ws.send_json({"tipo": "listo"})
    m = await asyncio.wait_for(ws.receive(), 5)  # tras «listo» llega la siguiente
    assert m.data[:2] == b"\xff\xd8"
    await ws.close()
    await asyncio.sleep(0.2)
    assert app_pantalla["pantalla_falsa"].hechos == [("clic", 0.5, 0.25, "derecho"), ("tecla", "enter"),
                                                     ("escribir", "hola"), ("rueda", -3)]
    assert app_pantalla["viendo"] == [True, False]


async def test_pantalla_sin_llave_o_desde_otra_web_no(aiohttp_client, app_pantalla):
    import aiohttp
    c = await aiohttp_client(app_pantalla)
    with pytest.raises(aiohttp.WSServerHandshakeError):
        await c.ws_connect("/pantalla/ws", headers={"Origin": f"http://{c.host}:{c.port}"})
    await entrar(c)
    with pytest.raises(aiohttp.WSServerHandshakeError):
        await c.ws_connect("/pantalla/ws", headers={"Origin": "https://otra.web"})


async def test_trackpad_mueve_y_hace_clic_donde_esta_el_puntero(aiohttp_client, app_pantalla):
    import asyncio
    c = await aiohttp_client(app_pantalla)
    await entrar(c)
    ws = await c.ws_connect("/pantalla/ws", headers={"Origin": f"http://{c.host}:{c.port}"})
    await asyncio.wait_for(ws.receive(), 5)
    await ws.send_json({"tipo": "modo", "trackpad": True})
    await ws.send_json({"tipo": "mover", "dx": 12.5, "dy": -3})
    await ws.send_json({"tipo": "clic_aqui", "boton": "doble"})
    await ws.send_json({"tipo": "arrastre", "apretado": True})
    await ws.send_json({"tipo": "arrastre", "apretado": False})
    await ws.send_json({"tipo": "listo"})
    try:
        m = await asyncio.wait_for(ws.receive(), 1)
        assert m.type != 2, "en modo trackpad no se mandan imágenes"  # 2 = BINARY
    except asyncio.TimeoutError:
        pass
    await ws.close()
    await asyncio.sleep(0.2)
    assert app_pantalla["pantalla_falsa"].hechos == [("mover", 12.5, -3.0), ("clic_aqui", "doble"),
                                                     ("boton", True), ("boton", False)]


async def test_elegir_tele_compartir_y_parar(aiohttp_client, app_pantalla):
    c = await aiohttp_client(app_pantalla)
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}"}
    d = await (await c.get("/tele/aparatos")).json()
    assert d["aparatos"][0]["nombre"] == "Sala TV" and d["actual"] == "192.168.1.50"
    assert (await (await c.post("/tele/compartir", json={"ip": "192.168.1.50"}, headers=o)).json())["ok"]
    assert (await (await c.post("/tele/parar", headers=o)).json())["ok"]
    assert app_pantalla["tele_falsa"].hechos == [("compartir", "192.168.1.50"), ("parar",)]
    assert (await c.post("/tele/compartir", json={"ip": "x"}, headers={"Origin": "https://otra.web"})).status == 403


async def test_escritorio_remoto_raton_y_teclado(aiohttp_client, app_pantalla):
    import asyncio
    c = await aiohttp_client(app_pantalla)
    await entrar(c)
    ws = await c.ws_connect("/pantalla/ws?desde=escritorio", headers={"Origin": f"http://{c.host}:{c.port}"})
    await asyncio.wait_for(ws.receive(), 5)
    await ws.send_json({"tipo": "raton", "x": 0.25, "y": 0.75})
    await ws.send_json({"tipo": "boton", "boton": "derecho", "apretado": True})
    await ws.send_json({"tipo": "boton", "boton": "derecho", "apretado": False})
    await ws.send_json({"tipo": "boton", "boton": "cuarto", "apretado": True})
    await ws.send_json({"tipo": "tecla_libre", "tecla": "ctrl+c"})
    await ws.close()
    await asyncio.sleep(0.2)
    assert app_pantalla["pantalla_falsa"].hechos == [("mover_a", 0.25, 0.75), ("raton", "derecho", True),
                                                     ("raton", "derecho", False), ("tecla_libre", "ctrl+c")]
    assert app_pantalla["viendo"][0] in (True, ("ordenador", True))


async def test_pagina_del_escritorio(aiohttp_client, app_pantalla):
    c = await aiohttp_client(app_pantalla)
    r = await c.get("/escritorio", allow_redirects=False)
    assert r.status in (302, 303) and "/entrar" in r.headers["Location"]  # sin vincular: a poner el número
    await entrar(c)
    r = await c.get("/escritorio")
    assert r.status == 200 and "escritorio" in await r.text()


async def test_el_movil_avisa_de_que_esta_abierto(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    avisos = []

    async def preguntar(t):
        return "no"

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web,
                              presente=lambda: avisos.append(1))
    c = await aiohttp_client(a)
    await entrar(c)
    await c.get("/estado")
    assert avisos == []  # sin ?visible=1 (pestaña en segundo plano) no cuenta
    await c.get("/estado?visible=1")
    assert avisos == [1]


async def test_respuesta_que_llega_cuando_el_movil_ya_no_esperaba_se_recoge_luego(aiohttp_client, tmp_path):
    import asyncio
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    puede_seguir = asyncio.Event()

    async def preguntar(t):
        await puede_seguir.wait()  # Nexo trabajando un buen rato
        return f"Hecho: {t}"

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web)
    c = await aiohttp_client(a)
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}", "X-Peticion": "p-123"}
    tarea = asyncio.ensure_future(c.post("/texto", json={"texto": "mira el WhatsApp"}, headers=o))
    await asyncio.sleep(0.2)
    assert (await (await c.get("/estado")).json())["en_curso"] == 1  # al volver se sabe que sigue trabajando
    tarea.cancel()  # el móvil sale de la aplicación: ya nadie espera la respuesta
    await asyncio.sleep(0.1)
    puede_seguir.set()
    for _ in range(30):
        d = await (await c.get("/avisos?desde=0")).json()
        if d.get("respuestas"):
            break
        await asyncio.sleep(0.1)
    r = d["respuestas"][0]
    assert r["id"] == "p-123" and r["texto"] == "Hecho: mira el WhatsApp" and r["pregunta"] == "mira el WhatsApp"
    assert (await (await c.get("/estado")).json())["en_curso"] == 0


async def test_tele_por_internet_con_codigo(aiohttp_client, tmp_path):
    from nexo import tele as tele_mod
    web = tmp_path / "web"; web.mkdir()
    (web / "tv.html").write_text("<title>tv</title>", encoding="utf-8")
    t = tele_mod.Tele({"ip": None, "adb": "adb"}, ejecutar=lambda o: (0, ""), buscar=lambda: [])

    class PantallaFalsa:
        def capturar(self, *a, **k):
            return b"\xff\xd8JPEG", 1, 1
    a = movil.crear_app_movil(LLAVE, lambda t: None, transcribir=lambda q: "", carpeta_web=web, tele=t,
                              pantalla=PantallaFalsa())
    c = await aiohttp_client(a)
    assert (await c.get("/tv")).status == 200                     # la tele no tiene llave: página pública
    d = await (await c.post("/tv/nuevo")).json()
    assert len(d["codigo"]) == 6
    assert (await (await c.get(f"/tv/espera?id={d['id']}")).json()) == {}
    assert (await c.post("/tele/codigo", json={"codigo": d["codigo"]})).status == 403  # el móvil sin vincular, no
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}"}
    assert (await (await c.post("/tele/codigo", json={"codigo": d["codigo"]}, headers=o)).json())["ok"] is True
    clave = (await (await c.get(f"/tv/espera?id={d['id']}")).json())["t"]
    ws = await c.ws_connect(f"/tv/ws?t={clave}")
    import asyncio
    assert (await asyncio.wait_for(ws.receive(), 5)).data == b"\xff\xd8JPEG"
    await ws.close()
    assert (await c.get("/tv/ws?t=mala")).status == 403

async def test_cast_como_youtube_sirve_el_directo_con_clave(aiohttp_client, tmp_path):
    from nexo import directo as directo_mod
    web = tmp_path / "web"; web.mkdir()
    lanzados = []

    class Proc:
        def poll(self):
            return None

        def terminate(self):
            lanzados.append("parado")

        def wait(self, timeout=None):
            pass
    d = directo_mod.Directo("ffmpeg", tmp_path / "hls", lanzar=lambda o, **k: (lanzados.append(o), Proc())[1])
    a = movil.crear_app_movil(LLAVE, lambda t: None, transcribir=lambda q: "", carpeta_web=web, directo=d)
    c = await aiohttp_client(a)
    assert (await c.post("/tele/cast")).status == 403  # sin vincular, no
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}", "X-Forwarded-Proto": "https"}
    url = (await (await c.post("/tele/cast", headers=o)).json())["url"]
    assert url.startswith("https://") and url.endswith("/directo.m3u8") and "/directo/" in url
    (tmp_path / "hls" / "directo.m3u8").write_text("#EXTM3U\n", encoding="utf-8")
    ruta = url.split(c.host, 1)[1].split(":", 1)[-1]
    ruta = ruta[ruta.index("/directo/"):]
    r = await c.get(ruta)  # la tele lo pide SIN galleta
    assert r.status == 200 and (await r.text()).startswith("#EXTM3U")
    assert r.headers["Access-Control-Allow-Origin"] == "*" and "mpegurl" in r.headers["Content-Type"]
    assert (await c.get("/directo/mala/directo.m3u8")).status == 404
    assert (await (await c.post("/tele/cast/parar", headers=o)).json())["ok"] and "parado" in lanzados


async def test_movil_cambia_modelo_y_potencia_de_vscode(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    mandados = []

    async def preguntar(t):
        return "no"

    async def a_vscode(t):
        mandados.append(t)
        return "Hecho, me pongo a ello."

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, vscode=a_vscode)
    c = await aiohttp_client(a)
    await entrar(c)
    origen = {"Origin": f"http://{c.host}:{c.port}"}
    r = await c.post("/vscode/ajuste", json={"tipo": "potencia", "valor": "max"}, headers=origen)
    assert r.status == 200 and mandados == ["/effort max"]
    r = await c.post("/vscode/ajuste", json={"tipo": "modelo", "valor": "borra todo"}, headers=origen)
    assert r.status == 400 and mandados == ["/effort max"]
    r = await c.post("/vscode/ajuste", json={"tipo": "modelo", "valor": "sonnet"}, headers={"Origin": "https://malvada.example"})
    assert r.status == 403 and mandados == ["/effort max"]


async def test_lo_de_vscode_llega_con_la_voz_de_nexo_y_sin_repetir_trabajo(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    hechos = []

    async def preguntar(t):
        return "no"

    async def sintetizar(texto):
        hechos.append(texto)
        return b"MP3:" + texto.encode("utf-8")

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, sintetizar=sintetizar,
                              vscode_respuestas=lambda: [{"momento": 10.0, "texto": "Primero."},
                                                         {"momento": 11.0, "texto": "Segundo."}])
    c = await aiohttp_client(a)
    await entrar(c)
    d = await (await c.get("/avisos?desde=5")).json()
    assert [x["texto"] for x in d["vscode"]] == ["Primero.", "Segundo."]
    assert await (await c.get(d["vscode"][1]["audio"])).read() == "MP3:Segundo.".encode()
    await c.get("/avisos?desde=5")
    assert hechos == ["Primero.", "Segundo."]


async def test_trackpad_sobre_la_imagen_pinta_el_puntero_y_elige_pantalla(aiohttp_client, app_pantalla):
    import asyncio
    import json as _j
    c = await aiohttp_client(app_pantalla)
    await entrar(c)
    ws = await c.ws_connect("/pantalla/ws", headers={"Origin": f"http://{c.host}:{c.port}"})
    await asyncio.wait_for(ws.receive(), 5)
    await ws.send_json({"tipo": "info"})
    m = await asyncio.wait_for(ws.receive(), 5)
    assert _j.loads(m.data) == {"tipo": "info", "pantallas": 2, "actual": 1}
    await ws.send_json({"tipo": "monitor", "n": 2})
    m = await asyncio.wait_for(ws.receive(), 5)
    assert _j.loads(m.data)["actual"] == 2
    await ws.send_json({"tipo": "puntero", "si": True})
    await ws.send_json({"tipo": "listo"})
    while True:
        m = await asyncio.wait_for(ws.receive(), 5)
        if m.type == 2:
            break
    await ws.close()
    p = app_pantalla["pantalla_falsa"]
    assert p.cursores[0] is None and p.cursores[-1] is True


async def test_el_micro_de_pantalla_va_a_las_manos_y_no_a_claude(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    hechos = []

    async def preguntar(t):
        hechos.append(("claude", t))
        return "no"

    async def manos(t):
        hechos.append(("manos", t))
        return "Abro Instagram."

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, manos=manos)
    c = await aiohttp_client(a)
    await entrar(c)
    r = await c.post("/texto?destino=pantalla", json={"texto": "abre Instagram"},
                     headers={"Origin": f"http://{c.host}:{c.port}"})
    assert (await r.json())["respuesta"] == "Abro Instagram." and hechos == [("manos", "abre Instagram")]


async def test_utilidades_piden_llave_y_dan_datos(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()

    class Falsa:
        def datos(self):
            return {"nucleos": [10, 20], "tiempo": None}

        def medir_velocidad(self):
            return {"bajada_mbps": 100.0, "subida_mbps": 20.0, "ping_ms": 12}

    async def preguntar(t):
        return t
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, utilidades=Falsa())
    c = await aiohttp_client(a)
    assert (await c.get("/utilidades/datos")).status == 403
    await entrar(c)
    assert (await (await c.get("/utilidades/datos")).json())["nucleos"] == [10, 20]
    r = await c.post("/utilidades/velocidad", headers={"Origin": f"http://{c.host}:{c.port}"})
    assert (await r.json())["bajada_mbps"] == 100.0


async def test_visualizador_pide_llave_ensena_y_encierra_los_proyectos(aiohttp_client, tmp_path):
    from nexo import visor
    web = tmp_path / "web"
    web.mkdir()
    proyecto = tmp_path / "proyecto"
    proyecto.mkdir()
    (proyecto / "index.html").write_text("<h1>Hola</h1>", encoding="utf-8")
    v = visor.Visor(tmp_path / "visor")
    x = v.mostrar(str(proyecto), "Mi web")

    async def preguntar(t):
        return t
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, visor=v)
    c = await aiohttp_client(a)
    assert (await c.get("/visor")).status == 403
    await entrar(c)
    lista = (await (await c.get("/visor")).json())["lista"]
    ver = lista[0]["ver"]
    assert lista[0]["titulo"] == "Mi web" and ver.startswith(f"visor/ver/{x['id']}/") and ver.endswith("/")
    # lo enseñado va «encerrado» (sin cookie): sus estilos e imágenes valen con la firma de la dirección, sin llave
    c.session.cookie_jar.clear()
    r = await c.get(f"/{ver}")
    assert r.status == 200 and "Hola" in await r.text()
    assert "sandbox" in r.headers.get("Content-Security-Policy", "")  # la web enseñada no ve la llave de Nexo
    assert (await c.get(f"/{ver}..%2F..%2Fsecreto.txt")).status == 404
    assert (await c.get(f"/visor/ver/{x['id']}/{'0' * 32}/")).status == 404  # firma falsa
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}"}
    assert (await c.post("/visor/quitar", json={"id": x["id"]}, headers={"Origin": "https://otra.web"})).status == 403
    assert (await (await c.post("/visor/quitar", json={"id": x["id"]}, headers=o)).json())["ok"]
    assert (await (await c.get("/visor")).json())["lista"] == []


def test_la_ip_de_los_fallos_no_se_puede_falsificar():
    """Caddy añade la dirección real al final de X-Forwarded-For; lo de delante lo pone quien llama."""
    from aiohttp.test_utils import make_mocked_request
    r = make_mocked_request("GET", "/", headers={"X-Forwarded-For": "1.2.3.4, 203.0.113.9"})
    assert movil._ip(r) == "203.0.113.9"
    assert movil._ip(make_mocked_request("GET", "/", headers={"X-Forwarded-For": "203.0.113.9"})) == "203.0.113.9"


async def test_las_respuestas_llevan_cabeceras_de_seguridad(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "sw.js").write_text("//", encoding="utf-8")
    app = movil.crear_app_movil("llave-de-prueba", lambda t: None, lambda a: "", carpeta_web=web)
    c = await aiohttp_client(app)
    for r in (await c.get("/sw.js"), await c.get("/estado")):
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
        assert r.headers.get("X-Frame-Options") == "SAMEORIGIN"
        assert r.headers.get("Referrer-Policy") == "no-referrer"


async def test_la_colocacion_del_pc_se_guarda_en_el_ordenador(aiohttp_client, tmp_path):
    """La colocación de la pantalla del PC no depende del perfil de Chrome: se guarda también en datos/."""
    fichero = tmp_path / "pc_colocacion.json"
    app = movil.crear_app_movil("llave-de-prueba", lambda t: None, lambda a: "", carpeta_web=tmp_path, colocacion=fichero)
    c = await aiohttp_client(app)
    c.session.cookie_jar.update_cookies({movil.COOKIE: movil._firma("llave-de-prueba")})
    origen = {"Origin": f"http://{c.host}:{c.port}"}
    assert (await (await c.get("/pc/colocacion")).json()) == {}
    buena = {"momento": 123, "claves": {"nexo-pc-quitados": "[\"a\"]", "nexo-pc-en": "{}"}}
    assert (await c.post("/pc/colocacion", json=buena, headers=origen)).status == 200
    assert (await (await c.get("/pc/colocacion")).json()) == buena
    # solo claves de la pantalla del PC, nada enorme y nada desde otra web
    assert (await c.post("/pc/colocacion", json={"momento": 1, "claves": {"otra": "x"}}, headers=origen)).status == 400
    assert (await c.post("/pc/colocacion", json={"momento": 1, "claves": {"nexo-pc-x": "a" * 400_000}}, headers=origen)).status == 400
    assert (await c.post("/pc/colocacion", json=buena, headers={"Origin": "https://malo.example"})).status == 403


class SoporteFalso:
    def __init__(self):
        self.contados = []

    def licencia(self):
        return "active"

    def contar(self, tipo):
        self.contados.append(tipo)


class AsistenteFalso:
    def __init__(self):
        self.pensando, self.llamadas, self.lista = False, 0, []

    def mensajes(self):
        return list(self.lista)

    def escribir(self, texto):
        if not texto.strip():
            raise ValueError("vacío")
        self.lista.append({"de": "cliente", "texto": texto})

    def contestar(self):
        self.llamadas += 1


async def _app_soporte(aiohttp_client, tmp_path, **kw):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("<title>Nexo</title>", encoding="utf-8")

    async def preguntar(texto):
        return "ok"

    return await aiohttp_client(movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, **kw))


async def test_servicio_tecnico_lo_atiende_el_asistente_del_pc(aiohttp_client, tmp_path):
    s, a = SoporteFalso(), AsistenteFalso()
    c = await _app_soporte(aiohttp_client, tmp_path, soporte=s, asistente=a)
    origen = {"Origin": str(c.make_url("/")).rstrip("/")}
    assert (await c.get("/soporte/chat")).status == 403  # sin llave, nada
    await entrar(c)
    assert (await (await c.get("/soporte")).json()) == {"licencia": "active"}
    assert (await (await c.get("/soporte/chat")).json()) == {"mensajes": [], "pensando": False}
    r = await c.post("/soporte/chat", json={"texto": "No me oye"}, headers=origen)
    d = await r.json()
    assert d["pensando"] is True and d["mensajes"][0]["texto"] == "No me oye"
    await asyncio.sleep(0.1)
    assert a.llamadas == 1
    assert (await c.post("/soporte/chat", json={"texto": "  "}, headers=origen)).status == 400
    await c.post("/texto", json={"texto": "hola"}, headers=origen)
    assert s.contados == ["movil"]


async def test_sin_asistente_no_hay_servicio_tecnico(aiohttp_client, tmp_path):
    c = await _app_soporte(aiohttp_client, tmp_path)
    await entrar(c)
    assert (await c.get("/soporte")).status == 404 and (await c.get("/soporte/chat")).status == 404


async def test_restablecer_como_estaba_con_la_copia_del_instalador(aiohttp_client, tmp_path, monkeypatch):
    """Servicios → «Dejarlo como estaba»: usa la copia de seguridad que hizo el instalador antes de tocar nada."""
    import json
    from nexo import copia_seguridad
    web = tmp_path / "web"
    web.mkdir()
    copias = tmp_path / "copias"
    hechos = []
    monkeypatch.setattr(copia_seguridad, "restaurar", lambda carpeta: hechos.append(Path(carpeta)) or
                        {"restaurado": Path(carpeta).name, "extensiones_quitadas": ["anthropic.claude-code"]})

    async def preguntar(texto):
        return ""
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, copias=copias)
    c = await aiohttp_client(a)
    origen = {"Origin": f"http://{c.host}:{c.port}"}
    assert (await c.get("/restablecer")).status == 403  # sin llave, nada
    await entrar(c)
    assert await (await c.get("/restablecer")).json() == {"copia": None}
    assert (await c.post("/restablecer", json={"confirmar": True}, headers=origen)).status == 404  # sin copia no hay nada que hacer
    for momento in ("2026-12-01_100000", "2026-12-03_040000"):
        (copias / momento).mkdir(parents=True)
        (copias / momento / "copia.json").write_text(json.dumps({"momento": momento}), encoding="utf-8")
    assert await (await c.get("/restablecer")).json() == {"copia": "2026-12-03_040000"}  # la última
    assert (await c.post("/restablecer", json={}, headers=origen)).status == 400  # hay que confirmarlo
    assert (await c.post("/restablecer", json={"confirmar": True}, headers={"Origin": "https://malvada.example"})).status == 403
    assert not hechos
    r = await c.post("/restablecer", json={"confirmar": True}, headers=origen)
    assert r.status == 200 and (await r.json())["restaurado"] == "2026-12-03_040000"
    assert hechos == [copias / "2026-12-03_040000"]


async def test_sin_carpeta_de_copias_no_hay_restablecer(aiohttp_client, app):
    c = await aiohttp_client(app)
    await entrar(c)
    assert (await c.get("/restablecer")).status == 404


async def test_el_movil_avisa_de_que_esta_abierto_desde_cualquier_pestana(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")
    avisos = []

    async def preguntar(t):
        return "no"

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web,
                              presente=lambda: avisos.append(1))
    c = await aiohttp_client(a)
    assert (await c.get("/presente")).status in (302, 401, 403)  # sin entrar con la llave no cuenta
    await entrar(c)
    assert (await c.get("/presente")).status == 204 and avisos == [1]


def test_el_movil_no_vuelve_a_leer_lo_que_leyo_el_ordenador():
    """movil.js: lo que llegó con el móvil cerrado (movil=false) no se lee al volver, y se avisa desde todas las pestañas."""
    from pathlib import Path
    js = (Path(__file__).resolve().parent.parent / "web" / "movil.js").read_text(encoding="utf-8")
    assert 'a.movil === false || yaLeido(a)' in js
    assert 'fetchOriginal("presente"' in js and "setInterval(avisarPresente, 3000)" in js


async def test_la_pantalla_del_pc_pide_el_codigo_para_vincular_el_movil(tmp_path, aiohttp_client):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")

    async def preguntar(t):
        return t
    enlace = {"v": None}
    v = movil.Vinculacion()
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, vinculacion=v,
                              enlace=lambda: enlace["v"])
    c = await aiohttp_client(a)
    assert (await c.get("/vincular-movil")).status == 403  # sin la llave, nada
    await c.get(f"/entrar?llave={LLAVE}&ir=pc")
    r = await c.get("/vincular-movil")
    assert r.status == 200 and (await r.json()) == {"sin_config": True}  # sin plan de móvil activo todavía
    enlace["v"] = f"https://nexo1.ejemplo.io/entrar?llave={LLAVE}"
    d = await (await c.get("/vincular-movil")).json()
    assert d["svg"].startswith("<") and "svg" in d["svg"] and d["direccion"] == "https://nexo1.ejemplo.io"
    assert len(d["codigo"]) == 6 and v.comprobar(d["codigo"])
    # desde fuera (por el túnel, Caddy pone X-Forwarded-For) no se da: el enlace lleva la llave
    r = await c.get("/vincular-movil", headers={"X-Forwarded-For": "203.0.113.9"})
    assert r.status == 403


def _app_licencia(tmp_path, activadas):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")

    async def preguntar(t):
        return "no"

    def activar(clave):
        activadas.append(clave)
        return {"error": "Esa clave no existe"} if clave == "I-MALA" else {"dominio": "pc1.pro.ejemplo.com"}

    return movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web,
                                 licencia=lambda: {"activo": False, "dominio": "", "precio": {"alta": 20, "mes": 5}},
                                 activar_licencia=activar)


async def test_licencia_se_ve_y_se_activa_desde_el_propio_pc(aiohttp_client, tmp_path):
    activadas = []
    c = await aiohttp_client(_app_licencia(tmp_path, activadas))
    await entrar(c)
    r = await c.get("/licencia")
    assert r.status == 200 and (await r.json())["activo"] is False
    origen = {"Origin": f"http://{c.host}:{c.port}"}
    r = await c.post("/licencia/activar", json={"clave": "  I-BUENA "}, headers=origen)
    assert r.status == 200 and (await r.json())["dominio"] == "pc1.pro.ejemplo.com"
    r = await c.post("/licencia/activar", json={"clave": "I-MALA"}, headers=origen)
    assert r.status == 400 and "no existe" in (await r.json())["error"]
    r = await c.post("/licencia/activar", json={"clave": ""}, headers=origen)
    assert r.status == 400
    assert activadas == ["I-BUENA", "I-MALA"]  # la vacía ni se intenta


async def test_licencia_no_se_toca_desde_fuera(aiohttp_client, tmp_path):
    activadas = []
    c = await aiohttp_client(_app_licencia(tmp_path, activadas))
    await entrar(c)
    fuera = {"X-Forwarded-For": "203.0.113.9", "Origin": f"http://{c.host}:{c.port}"}
    assert (await c.get("/licencia", headers=fuera)).status == 403
    assert (await c.post("/licencia/activar", json={"clave": "I-BUENA"}, headers=fuera)).status == 403
    assert activadas == []


async def test_actualizacion_solo_desde_este_pc_y_reinicia_si_va_bien(aiohttp_client, tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")

    async def preguntar(t):
        return "no"

    class Act:
        def __init__(self):
            self.mirados = []

        def comprobar(self, forzar=True):
            self.mirados.append(forzar)
            return {"version": "1.0.0", "nueva": "1.0.1", "notas": {"es": "Arreglos"}}

        def instalar(self):
            return {"ok": True, "version": "1.0.1", "reiniciar": True}

    reinicios = []
    from nexo import actualizar
    monkeypatch.setattr(actualizar, "reiniciar", lambda: reinicios.append(1))
    act = Act()
    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, actualizador=act)
    c = await aiohttp_client(a)
    await entrar(c)
    assert (await (await c.get("/actualizacion")).json())["nueva"] == "1.0.1"
    await c.get("/actualizacion?mirar=1")
    assert act.mirados == [False, True]
    fuera = {"X-Forwarded-For": "203.0.113.9", "Origin": f"http://{c.host}:{c.port}"}
    assert (await c.post("/actualizacion/instalar", headers=fuera)).status == 403
    assert reinicios == []
    r = await c.post("/actualizacion/instalar", headers={"Origin": f"http://{c.host}:{c.port}"})
    assert r.status == 200 and reinicios == [1]


async def test_privacidad_se_ve_y_se_cambia_solo_desde_este_pc(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "movil.html").write_text("x", encoding="utf-8")

    async def preguntar(t):
        return "no"
    estado = {"v": True}

    def privacidad(valor):
        if valor is not None:
            estado["v"] = valor
        return estado["v"]

    a = movil.crear_app_movil(LLAVE, preguntar, transcribir=lambda p: "", carpeta_web=web, privacidad=privacidad)
    c = await aiohttp_client(a)
    await entrar(c)
    o = {"Origin": f"http://{c.host}:{c.port}"}
    assert (await (await c.get("/privacidad")).json()) == {"datos_anonimos": True}
    assert (await (await c.post("/privacidad", json={"datos_anonimos": False}, headers=o)).json()) == {"datos_anonimos": False}
    assert (await c.post("/privacidad", json={"datos_anonimos": "no"}, headers=o)).status == 400
    fuera = {**o, "X-Forwarded-For": "203.0.113.9"}
    assert (await c.post("/privacidad", json={"datos_anonimos": True}, headers=fuera)).status == 403
    assert estado["v"] is False
