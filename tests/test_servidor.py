import asyncio

import pytest

from nexo import config, servidor


class CerebroFalso:
    def __init__(self):
        self.preguntas = []

    async def preguntar(self, texto):
        self.preguntas.append(texto)
        return f"Hecho: {texto}"

    async def olvidar(self):
        self.preguntas.clear()


async def conectar(c):
    return await c.ws_connect("/ws", headers={"Origin": f"http://{c.host}:{c.port}"})


async def recibir_hasta(ws, condicion, max_msgs=40):
    for _ in range(max_msgs):
        m = await asyncio.wait_for(ws.receive_json(), 10)
        if condicion(m):
            return m
    raise AssertionError("no llegó el mensaje esperado")


@pytest.fixture
def app(tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Nexo</title>", encoding="utf-8")
    monkeypatch.setenv("TEMP", str(tmp_path / "Temp"))
    (tmp_path / "Temp").mkdir()
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    dichos = []

    async def decir(texto, cfg):
        dichos.append(texto)
        return True

    (tmp_path / "config.json").write_text("{}", encoding="utf-8")  # ya configurado
    a = servidor.crear_app(cfg, CerebroFalso(), oido=None, decir=decir, carpeta_web=web, segundos_datos=0.2,
                           ruta_config=tmp_path / "config.json")
    a["dichos"] = dichos
    return a


async def test_pagina_principal(aiohttp_client, app):
    c = await aiohttp_client(app)
    r = await c.get("/")
    assert r.status == 200 and "Nexo" in await r.text()


async def test_llegan_datos_por_websocket(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "datos")
    assert "cpu_uso" in m["datos"]


async def test_al_conectar_dice_si_hay_microfono(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "inicio")
    assert m["microfono"] is False and m["historial"] == []


async def test_texto_va_al_cerebro_y_vuelve_hablado(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "texto", "texto": "abre la calculadora"})
    tu = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "tu")
    assert tu["texto"] == "abre la calculadora"
    await recibir_hasta(ws, lambda m: m["tipo"] == "estado" and m["valor"] == "pensando")
    nexo = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert nexo["texto"] == "Hecho: abre la calculadora"
    assert app["dichos"] == ["Hecho: abre la calculadora"]


async def test_arreglar_solo_simula_y_pide_confirmar(aiohttp_client, app, tmp_path):
    import os, time
    f = tmp_path / "Temp" / "viejo.tmp"
    f.write_bytes(b"x" * 2_000_000)
    t = time.time() - 72 * 3600
    os.utime(f, (t, t))
    from test_limpieza import poner_creacion
    poner_creacion(f, t)
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "arreglar", "arreglo": "temporales"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "confirmar")
    assert m["arreglo"] == "temporales" and "2,0 MB" in m["texto"]
    assert f.exists()
    await ws.send_json({"tipo": "confirmar", "arreglo": "temporales"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and "Listo" in m["texto"])
    assert not f.exists()


async def test_arreglo_desconocido_no_hace_nada(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "confirmar", "arreglo": "windows"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert "No sé" in m["texto"]


async def test_hablar_sin_microfono_lo_dice(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "hablar"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert "micrófono" in m["texto"]


async def test_pregunta_de_estado_no_pasa_por_claude(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await recibir_hasta(ws, lambda m: m["tipo"] == "datos")
    await ws.send_json({"tipo": "texto", "texto": "¿Cuánta memoria estoy usando?"})
    nexo = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert "memoria está al" in nexo["texto"]
    assert app["cerebro"].preguntas == []


async def test_pagina_ajena_no_puede_mandar_ordenes(aiohttp_client, app):
    import aiohttp
    c = await aiohttp_client(app)
    with pytest.raises(aiohttp.WSServerHandshakeError):
        await c.ws_connect("/ws", headers={"Origin": "https://malvada.example"})
    assert app["cerebro"].preguntas == []


async def test_sin_origin_tampoco(aiohttp_client, app):
    import aiohttp
    c = await aiohttp_client(app)
    with pytest.raises(aiohttp.WSServerHandshakeError):
        await c.ws_connect("/ws")


async def test_host_ajeno_rechazado(aiohttp_client, app):
    import aiohttp
    c = await aiohttp_client(app)
    with pytest.raises(aiohttp.WSServerHandshakeError):
        await c.ws_connect("/ws", headers={"Origin": "http://malvada.example", "Host": "malvada.example"})


async def test_si_el_cerebro_falla_lo_dice_y_vuelve_a_reposo(aiohttp_client, app):
    from nexo import cerebro as cer_mod

    async def roto(texto):
        raise RuntimeError("se rompió")

    app["cerebro"].preguntar = roto
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "texto", "texto": "abre Kodi"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert m["texto"] == cer_mod.FRASES["otro"]
    await recibir_hasta(ws, lambda m: m["tipo"] == "estado" and m["valor"] == "reposo", max_msgs=80)


async def test_lo_del_movil_se_ve_en_pantalla_pero_no_suena_en_el_pc(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await recibir_hasta(ws, lambda m: m["tipo"] == "inicio")
    r = await app["preguntar_externo"]("abre Kodi")
    assert r == "Hecho: abre Kodi"
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "tu")
    assert m["texto"] == "abre Kodi" and m.get("origen") == "movil"
    await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert app["dichos"] == []


async def test_vincular_sin_movil_configurado_lo_dice(aiohttp_client, app):
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "vincular"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] in ("qr", "mensaje"))
    assert m["tipo"] == "mensaje" and "móvil" in m["texto"]


async def test_vincular_da_un_qr_con_el_enlace(aiohttp_client, tmp_path, monkeypatch):
    from nexo import config, servidor as srv
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("x", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    a = srv.crear_app(cfg, CerebroFalso(), carpeta_web=web, enlace_movil="https://nexo.ejemplo/entrar?llave=abc")
    c = await aiohttp_client(a)
    ws = await conectar(c)
    await ws.send_json({"tipo": "vincular"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "qr")
    assert m["svg"].lstrip().startswith("<") and "svg" in m["svg"][:200]
    assert m["direccion"] == "https://nexo.ejemplo" and "abc" not in m["direccion"]


async def test_temporizador_suena_a_su_hora(aiohttp_client, tmp_path, monkeypatch):
    from datetime import datetime, timedelta
    from nexo import agenda, config as cfgmod, servidor as srv
    monkeypatch.setattr(cfgmod, "DATOS", tmp_path / "datos")
    (tmp_path / "datos").mkdir()
    agenda.Agenda(tmp_path / "datos" / "agenda.json").anadir(
        "temporizador", datetime.now() + timedelta(seconds=1), "la pasta")
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("x", encoding="utf-8")
    cfg = cfgmod.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    dichos = []

    async def decir(texto, cfg):
        dichos.append(texto)
        return True

    a = srv.crear_app(cfg, CerebroFalso(), decir=decir, carpeta_web=web)
    c = await aiohttp_client(a)
    ws = await conectar(c)
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and "pasta" in m["texto"], max_msgs=200)
    assert m["texto"] == "Se acabó el temporizador: la pasta."
    assert dichos == ["Se acabó el temporizador: la pasta."]
    assert [s["texto"] for s in a["sonados"]()] == ["Se acabó el temporizador: la pasta."]


async def test_vincular_muestra_el_codigo_de_6_cifras(aiohttp_client, tmp_path):
    from nexo import config, movil, servidor as srv
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("x", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    v = movil.Vinculacion()
    a = srv.crear_app(cfg, CerebroFalso(), carpeta_web=web, enlace_movil="https://nexo.ejemplo/entrar?llave=abc",
                      vinculacion=v)
    c = await aiohttp_client(a)
    ws = await conectar(c)
    await ws.send_json({"tipo": "vincular"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "qr")
    assert len(m["codigo"]) == 6 and v.comprobar(m["codigo"]) is True


class PuenteFalso:
    def __init__(self):
        self.enviados = []
        self.pendientes = [{"tipo": "titulo", "texto": "Web"}, {"tipo": "tu", "texto": "hola"}]
        self.historia = list(self.pendientes)

    def leer(self):
        ev, self.pendientes = self.pendientes, []
        return {"nueva": False, "eventos": ev}

    def todo(self):
        return list(self.historia)

    def modelo(self):
        return "claude-opus-5-5"

    def enviar(self, texto):
        self.enviados.append(texto)
        self.pendientes.append({"tipo": "tu", "texto": texto})
        self.historia.append({"tipo": "tu", "texto": texto})
        return None

    callados = []

    def callar_lector(self, texto):
        self.callados.append(texto)

    def cuenta(self):
        return {"metodo": "Claude AI", "correo": "a@b.c", "nombre": "A", "organizacion": "O", "plan": "Claude Pro"}

    def uso(self):
        return {"sesion": {"pct": 4, "renueva": "hoy a las 19:40"}, "semana": {"pct": 0, "renueva": "el sábado"}}


@pytest.fixture
def app_vs(tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Nexo</title>", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español

    async def decir(texto, cfg):
        return True

    p = PuenteFalso()
    avisos = []
    a = servidor.crear_app(cfg, CerebroFalso(), oido=None, decir=decir, carpeta_web=web, segundos_datos=0.2,
                           puente=p, segundos_vscode=0.1, notificar=lambda titulo, texto: avisos.append((titulo, texto)))
    a["puente"] = p
    a["avisos_push"] = avisos
    return a


async def test_pestana_vscode_ensena_chat_cuenta_y_uso(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    await ws.send_json({"tipo": "vista", "valor": "vscode"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "vscode_inicio")
    assert m["eventos"][-1] == {"tipo": "tu", "texto": "hola"} and m["modelo"] == "claude-opus-5-5"
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "cuenta")
    assert m["cuenta"]["plan"] == "Claude Pro" and m["uso"]["sesion"]["pct"] == 4


async def test_en_la_pestana_vscode_lo_escrito_va_a_vscode(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    await ws.send_json({"tipo": "vista", "valor": "vscode"})
    await ws.send_json({"tipo": "texto", "texto": "arregla la web"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["eventos"])
    assert app_vs["puente"].enviados == ["arregla la web"]
    assert m["eventos"][-1]["texto"] == "arregla la web" and m["trabajando"] is True


async def test_en_la_pestana_nexo_lo_escrito_va_a_nexo(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    await ws.send_json({"tipo": "vista", "valor": "vscode"})
    await ws.send_json({"tipo": "vista", "valor": "nexo"})
    await ws.send_json({"tipo": "texto", "texto": "hola"})
    await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert app_vs["puente"].enviados == []


async def test_orden_a_vscode_desde_el_movil_calla_al_lector_y_desde_el_pc_no(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    p = app_vs["puente"]
    p.callados = []
    assert await app_vs["vscode_externo"]("arregla la web") == "Hecho, me pongo a ello."
    assert p.callados == ["arregla la web"] and p.enviados == ["arregla la web"]
    ws = await conectar(c)
    await ws.send_json({"tipo": "vista", "valor": "vscode"})
    await ws.send_json({"tipo": "texto", "texto": "desde el pc"})
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["eventos"] and m["eventos"][-1]["texto"] == "desde el pc")
    assert p.callados == ["arregla la web"]


async def test_el_movil_recibe_lo_ultimo_que_hace_vscode(aiohttp_client, app_vs):
    p = app_vs["puente"]
    p.historia += [{"tipo": "herramienta", "texto": "Pasar pruebas"}, {"tipo": "codigo", "fichero": "a.py", "texto": "x = 1"}]
    v = app_vs["estado_pc"]()["vscode"]
    assert v["actividad"][-1] == {"tipo": "codigo", "fichero": "a.py", "texto": "x = 1"}
    assert v["actividad"][-2]["texto"] == "Pasar pruebas"


async def test_al_terminar_una_orden_del_movil_avisa_al_movil(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    p = app_vs["puente"]
    await app_vs["vscode_externo"]("arregla la web")
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["trabajando"])
    fin = {"tipo": "claude", "texto": "Ya está arreglada."}
    p.historia.append(fin); p.pendientes.append(fin)
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and not m["trabajando"])
    for _ in range(20):
        if app_vs["avisos_push"]:
            break
        await asyncio.sleep(0.1)
    assert app_vs["avisos_push"] == [("VS Code ha terminado", "Ya está arreglada.")]


async def test_el_movil_lee_todos_los_mensajes_de_claude_no_solo_el_final(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    p = app_vs["puente"]
    await app_vs["vscode_externo"]("arregla la web")
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["trabajando"])
    # el texto y el paso siguiente llegan en la misma lectura, como pasa de verdad
    juntos = [{"tipo": "claude", "texto": "Buenas noticias: ya va."}, {"tipo": "herramienta", "texto": "Pruebas"}]
    p.historia += juntos; p.pendientes += juntos
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["eventos"] == juntos)
    fin = {"tipo": "claude", "texto": "Ya está arreglada."}
    p.historia.append(fin); p.pendientes.append(fin)
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["eventos"] == [fin])
    textos = [x["texto"] for x in app_vs["vscode_respuestas"]()]
    assert textos == ["Buenas noticias: ya va.", "Ya está arreglada."]


async def test_si_la_orden_es_del_pc_no_avisa_al_movil(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    p = app_vs["puente"]
    await ws.send_json({"tipo": "vista", "valor": "vscode"})
    await ws.send_json({"tipo": "texto", "texto": "desde el pc"})
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["trabajando"])
    fin = {"tipo": "claude", "texto": "Hecho."}
    p.historia.append(fin); p.pendientes.append(fin)
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and not m["trabajando"])
    await asyncio.sleep(0.3)
    assert app_vs["avisos_push"] == []


async def test_fase_de_vscode_para_el_movil(aiohttp_client, app_vs):
    c = await aiohttp_client(app_vs)
    ws = await conectar(c)
    p = app_vs["puente"]
    await app_vs["vscode_externo"]("arregla la web")
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["trabajando"])
    assert app_vs["estado_pc"]()["vscode"]["fase"] == "pensando"
    paso = {"tipo": "herramienta", "texto": "Pasar pruebas"}
    p.historia.append(paso); p.pendientes.append(paso)
    await recibir_hasta(ws, lambda m: m["tipo"] == "vscode" and m["eventos"] == [paso])
    assert app_vs["estado_pc"]()["vscode"]["fase"] == "trabajando"


async def test_confirmar_sin_haberlo_ofrecido_antes_no_borra(aiohttp_client, app, tmp_path):
    import os
    viejo = tmp_path / "Temp" / "viejo.tmp"
    viejo.write_text("x" * 100)
    hace_dias = __import__("time").time() - 3 * 86400
    os.utime(viejo, (hace_dias, hace_dias))
    from test_limpieza import poner_creacion
    poner_creacion(viejo, hace_dias)
    c = await aiohttp_client(app)
    ws = await conectar(c)
    await ws.send_json({"tipo": "confirmar", "arreglo": "temporales"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "confirmar")  # vuelve a ofrecerlo en vez de borrar
    assert "¿Lo hago?" in m["texto"] and viejo.exists()


async def test_correos_nuevos_se_contesta_sin_el_cerebro(aiohttp_client, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Nexo</title>", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    cer = CerebroFalso()

    async def decir(texto, cfg):
        return True

    a = servidor.crear_app(cfg, cer, oido=None, decir=decir, carpeta_web=web,
                           correos_sin_leer=lambda: "Tienes 2 correos sin leer.")
    c = await aiohttp_client(a)
    ws = await conectar(c)
    await ws.send_json({"tipo": "texto", "texto": "¿Tengo correos nuevos?"})
    m = await recibir_hasta(ws, lambda m: m["tipo"] == "mensaje" and m["quien"] == "nexo")
    assert m["texto"] == "Tienes 2 correos sin leer." and cer.preguntas == []


async def test_con_el_movil_abierto_nexo_calla_al_lector(aiohttp_client, tmp_path):
    import json as _json
    import time as _time
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Nexo</title>", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    marca = tmp_path / "silencio_movil.json"
    cfg["lector_silencio_movil"] = str(marca)

    async def decir(texto, cfg):
        return True

    a = servidor.crear_app(cfg, CerebroFalso(), oido=None, decir=decir, carpeta_web=web, segundos_presencia=0.1)
    await aiohttp_client(a)
    a["movil_presente"]()
    for _ in range(30):
        if marca.exists():
            break
        await asyncio.sleep(0.1)
    assert _json.loads(marca.read_text(encoding="utf-8"))["hasta"] > _time.time()


def app_config(tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Nexo</title>", encoding="utf-8")
    (web / "configurar.html").write_text("<title>Configurar Nexo</title>", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    cfg["idioma"] = "es"  # las pruebas hablan en español
    monkeypatch.setattr(config, "DATOS", tmp_path / "datos")

    async def decir(texto, cfg):
        return True

    from nexo import correo
    monkeypatch.setattr(correo, "FICHERO", tmp_path / "correo.env")
    a = servidor.crear_app(cfg, CerebroFalso(), oido=None, decir=decir, carpeta_web=web,
                           ruta_config=tmp_path / "config.json", buscar_ciudad=lambda q, i: [{"nombre": q, "lugar": "X",
                                                                                              "lat": 1.0, "lon": 2.0}])
    return a


async def test_primera_vez_va_al_asistente_y_guarda_la_configuracion(aiohttp_client, tmp_path, monkeypatch):
    import json as _json
    a = app_config(tmp_path, monkeypatch)
    c = await aiohttp_client(a)
    r = await c.get("/", allow_redirects=False)
    assert r.status in (302, 303) and r.headers["Location"] == "/configurar"
    d = await (await c.get("/api/configuracion")).json()
    assert "carpetas" in d and "idioma" in d and "clave" not in _json.dumps(d)
    assert (await (await c.get("/api/ciudades?q=Sevilla")).json())[0]["nombre"] == "Sevilla"
    o = {"Origin": f"http://{c.host}:{c.port}"}
    nueva = {"idioma": "es", "nombre": "Ana", "palabra": "jarvis", "ciudad": {"nombre": "Sevilla", "lat": 1.0, "lon": 2.0},
             "carpetas": {"escritorio": "C:/x"}, "correo": {"direccion": "ana@gmail.com", "clave": "abcd efgh ijkl mnop"}}
    assert (await c.post("/api/configuracion", json=nueva)).status == 403  # solo desde la pantalla de Nexo
    r = await c.post("/api/configuracion", json=nueva, headers=o)
    assert r.status == 200
    guardada = _json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert guardada["idioma"] == "es" and guardada["palabra"] == "jarvis" and guardada["ciudad"]["nombre"] == "Sevilla"
    assert "correo" not in guardada and "clave" not in (tmp_path / "config.json").read_text(encoding="utf-8")
    from nexo import secreto
    assert b"abcdefghijklmnop" not in (tmp_path / "correo.env").read_bytes()  # cifrada en el disco
    assert "ana@gmail.com = abcdefghijklmnop" in secreto.leer_texto(tmp_path / "correo.env")
    r = await c.get("/", allow_redirects=False)
    assert r.status == 200  # ya configurado: la pantalla normal


async def test_activar_pro_desde_la_pantalla_de_configuracion(aiohttp_client, tmp_path, monkeypatch):
    from nexo import pro
    llamadas = []

    def activar_falso(clave, servidor_url, ruta_config, llave=None, nombre=None, pedir=None):
        llamadas.append((clave, servidor_url, str(ruta_config)))
        if clave != "I-BUENA123":
            raise pro.ErrorPro("Esa clave no es una suscripción activa")
        return {"dominio": "abc123defg.r.ejemplo.com", "nota": "Reinicia NexoControl"}

    monkeypatch.setattr(pro, "activar", activar_falso)
    a = app_config(tmp_path, monkeypatch)
    c = await aiohttp_client(a)
    o = {"Origin": f"http://{c.host}:{c.port}"}
    assert (await (await c.get("/api/pro")).json()) == {"activo": False, "dominio": ""}
    assert (await c.post("/api/pro/activar", json={"clave": "I-BUENA123"})).status == 403  # solo desde la pantalla de Nexo
    r = await c.post("/api/pro/activar", json={"clave": "I-MALA"}, headers=o)
    assert r.status == 400 and "suscripción" in (await r.json())["error"]
    r = await c.post("/api/pro/activar", json={"clave": " I-BUENA123 "}, headers=o)
    assert r.status == 200 and (await r.json())["dominio"] == "abc123defg.r.ejemplo.com"
    assert llamadas[-1][0] == "I-BUENA123" and llamadas[-1][2] == str(tmp_path / "config.json")


async def test_la_portada_no_contesta_a_otro_nombre_de_web(aiohttp_client, app):
    """DNS rebinding: una web de fuera que apunta a 127.0.0.1 no puede leer la portada (redirige con la llave)."""
    c = await aiohttp_client(app)
    for ruta in ("/", "/clasico"):
        r = await c.get(ruta, headers={"Host": "malo.example:47400"})
        assert r.status == 403


async def test_host_ajeno_no_lee_nada(aiohttp_client, app):
    """DNS rebinding: ninguna ruta (tampoco las de leer) contesta a un nombre que no sea 127.0.0.1 o localhost."""
    c = await aiohttp_client(app)
    for ruta in ("/configurar", "/api/configuracion", "/api/ciudades?q=Madrid", "/api/pro"):
        r = await c.get(ruta, headers={"Host": "malo.example:47400"})
        assert r.status == 403, ruta
    r = await c.get("/api/pro")
    assert r.status == 200  # desde el propio ordenador sí


def test_cada_respuesta_de_vscode_dice_quien_la_lee():
    """Un solo sitio: lo que llega con el móvil abierto lo lee el móvil; si no, el ordenador."""
    ev = [{"tipo": "claude", "texto": "hola"}, {"tipo": "usuario", "texto": "x"}, {"tipo": "claude", "texto": "adios"}]
    assert servidor.marcar_respuestas(ev, True, 5.0) == [{"momento": 5.0, "texto": "hola", "movil": True},
                                                         {"momento": 5.0, "texto": "adios", "movil": True}]
    assert all(not x["movil"] for x in servidor.marcar_respuestas(ev, False, 5.0))


async def test_la_marca_del_lector_dura_lo_mismo_que_la_presencia(aiohttp_client, tmp_path):
    """La marca que calla al Lector caduca justo cuando el móvil deja de contar como abierto (misma cuenta)."""
    import json as _json
    import time as _time
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Nexo</title>", encoding="utf-8")
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    marca = tmp_path / "silencio_movil.json"
    cfg["lector_silencio_movil"] = str(marca)

    async def decir(texto, cfg):
        return True

    a = servidor.crear_app(cfg, CerebroFalso(), oido=None, decir=decir, carpeta_web=web, segundos_presencia=0.1)
    await aiohttp_client(a)
    antes = _time.time()
    a["movil_presente"]()
    for _ in range(30):
        if marca.exists():
            break
        await asyncio.sleep(0.1)
    hasta = _json.loads(marca.read_text(encoding="utf-8"))["hasta"]
    assert antes + servidor.VENTANA_MOVIL - 1 < hasta <= _time.time() + servidor.VENTANA_MOVIL
