import json
import os
import time

from nexo import vscode


def linea(**d):
    d.setdefault("entrypoint", "claude-vscode")
    return json.dumps(d, ensure_ascii=False)


def usuario(texto, **extra):
    return linea(type="user", message={"role": "user", "content": texto}, **extra)


def asistente(*bloques):
    return linea(type="assistant", message={"role": "assistant", "model": "claude-opus-5-5", "content": list(bloques)})


CONVERSACION = [
    linea(type="ai-title", aiTitle="Arreglar la web"),
    usuario("<ide_selection>algo</ide_selection>Hola, arregla la web"),
    asistente({"type": "thinking", "thinking": "pienso"}),
    asistente({"type": "text", "text": "Voy a mirarlo."}),
    asistente({"type": "tool_use", "name": "Write", "input": {"file_path": "C:/web/index.html", "content": "<h1>Hola</h1>"}}),
    usuario([{"type": "tool_result", "content": "ok"}]),
    asistente({"type": "tool_use", "name": "Edit", "input": {"file_path": "C:/web/a.css", "old_string": "x", "new_string": "body{}"}}),
    asistente({"type": "tool_use", "name": "Bash", "input": {"command": "ls", "description": "Listar ficheros"}}),
    usuario([{"type": "text", "text": "<system-reminder>nada</system-reminder>"}], isMeta=True),
    asistente({"type": "text", "text": "Listo, ya está."}),
]


def test_eventos_de_una_conversacion():
    ev = vscode.eventos(CONVERSACION)
    assert ev == [
        {"tipo": "titulo", "texto": "Arreglar la web"},
        {"tipo": "tu", "texto": "Hola, arregla la web"},
        {"tipo": "claude", "texto": "Voy a mirarlo."},
        {"tipo": "codigo", "fichero": "index.html", "texto": "<h1>Hola</h1>"},
        {"tipo": "codigo", "fichero": "a.css", "texto": "body{}"},
        {"tipo": "herramienta", "texto": "Listar ficheros"},
        {"tipo": "claude", "texto": "Listo, ya está."},
    ]


def test_modelo_en_uso():
    assert vscode.modelo(CONVERSACION) == "claude-opus-5-5"
    assert vscode.modelo(CONVERSACION[:2]) is None


def test_trabajando():
    assert vscode.trabajando(vscode.eventos(CONVERSACION[:5])) is True
    assert vscode.trabajando(vscode.eventos(CONVERSACION)) is False
    assert vscode.trabajando(vscode.eventos(CONVERSACION[:2])) is True


def test_texto_del_usuario_sin_etiquetas_ni_ordenes():
    ev = vscode.eventos([usuario("<command-name>/clear</command-name>"), usuario([{"type": "text", "text": "hola <system-reminder>x</system-reminder>"}])])
    assert ev == [{"tipo": "tu", "texto": "hola"}]


def test_ultima_sesion_de_vscode(tmp_path):
    a = tmp_path / "proy-a"; a.mkdir()
    b = tmp_path / "proy-b"; b.mkdir()
    vs = a / "1.jsonl"; vs.write_text(usuario("hola") + "\n", encoding="utf-8")
    nexo = b / "2.jsonl"; nexo.write_text(linea(type="user", message={"content": "x"}, entrypoint="sdk-cli") + "\n", encoding="utf-8")
    ahora = time.time()
    os.utime(vs, (ahora - 60, ahora - 60))
    os.utime(nexo, (ahora, ahora))  # la de Nexo es más nueva pero no es de VS Code
    assert vscode.ultima_sesion(tmp_path) == vs


def test_ultima_sesion_sin_nada(tmp_path):
    assert vscode.ultima_sesion(tmp_path) is None


def test_seguidor_da_solo_lo_nuevo(tmp_path):
    d = tmp_path / "p"; d.mkdir()
    f = d / "s.jsonl"
    f.write_text("\n".join(CONVERSACION[:2]) + "\n", encoding="utf-8")
    s = vscode.Seguidor(tmp_path)
    primero = s.leer()
    assert primero["nueva"] is True and [e["tipo"] for e in primero["eventos"]] == ["titulo", "tu"]
    assert s.leer()["eventos"] == []
    with f.open("a", encoding="utf-8") as h:
        h.write(CONVERSACION[3] + "\n" + '{"type":"assistant","mess')  # línea a medias: se espera
    r = s.leer()
    assert r["nueva"] is False and [e["texto"] for e in r["eventos"]] == ["Voy a mirarlo."]
    with f.open("a", encoding="utf-8") as h:
        h.write('age":{"content":[{"type":"text","text":"Fin"}]},"entrypoint":"claude-vscode"}\n')
    assert [e["texto"] for e in s.leer()["eventos"]] == ["Fin"]


def test_proyecto_de_la_sesion(tmp_path):
    d = tmp_path / "p"; d.mkdir()
    f = d / "s.jsonl"
    f.write_text(usuario("hola", cwd="C:\\Proyectos\\posada-control") + "\n", encoding="utf-8")
    assert vscode.carpeta_de(f) == "C:\\Proyectos\\posada-control"


def test_elegir_ventana_de_vscode():
    lista = [{"hwnd": 1, "titulo": "Nexo", "proceso": "msedge.exe"},
             {"hwnd": 2, "titulo": "app.py - Nexo - Visual Studio Code", "proceso": "Code.exe"},
             {"hwnd": 3, "titulo": "x.md - posada-control - Visual Studio Code", "proceso": "Code.exe"}]
    assert vscode.ventana_vscode(lista, "C:\\Proyectos\\posada-control")["hwnd"] == 3
    assert vscode.ventana_vscode(lista, None)["hwnd"] == 2
    assert vscode.ventana_vscode(lista[:1], None) is None
    assert vscode.ventana_nexo(lista)["hwnd"] == 1


def test_callar_lector_deja_la_marca_con_la_conversacion(tmp_path):
    d = tmp_path / "p"; d.mkdir()
    f = d / "abc-123.jsonl"; f.write_text(usuario("hola") + chr(10), encoding="utf-8")
    marca = tmp_path / "silencio.json"
    p = vscode.Puente(carpeta=tmp_path, marca_lector=marca)
    p.leer()
    p.callar_lector("arregla la web")
    m = json.loads(marca.read_text(encoding="utf-8"))
    assert m["sesion"] == "abc-123" and m["texto"] == "arregla la web" and m["momento"] > 0


def test_ultima_sesion_se_salta_la_conversacion_de_nexo(tmp_path):
    d = tmp_path / "p"; d.mkdir()
    vs = d / "vs.jsonl"; vs.write_text(usuario("hola") + chr(10), encoding="utf-8")
    nexo = d / "nexo.jsonl"; nexo.write_text(usuario("hola") + chr(10), encoding="utf-8")
    ahora = time.time()
    os.utime(vs, (ahora - 60, ahora - 60))
    assert vscode.ultima_sesion(tmp_path, excluir={"nexo"}) == vs


def test_tras_escribir_vuelve_la_ventana_que_estabas_usando():
    assert vscode.ventana_a_devolver(anterior=111, vscode_hwnd=222) == 111   # p. ej. el navegador donde trabajabas


def test_si_estabas_en_vscode_no_se_cambia_nada():
    assert vscode.ventana_a_devolver(anterior=222, vscode_hwnd=222) is None


def test_nunca_saca_la_ventana_de_nexo_por_su_cuenta():
    import inspect
    assert "ventana_nexo(" not in inspect.getsource(vscode.enviar)


def test_uso_viejo_pide_a_claude_code_que_lo_actualice_sin_bloquear(tmp_path, monkeypatch):
    import time as _t
    llamadas = []
    p = vscode.Puente(carpeta=tmp_path, refrescar=lambda: llamadas.append(_t.time()))
    monkeypatch.setattr(p._cuenta, "edad_uso_guardado", lambda *a: 30.0)  # dato de hace 30 minutos
    monkeypatch.setattr(p._cuenta, "leer_uso_guardado", lambda *a: None)
    p.uso()
    p.uso()  # la segunda vez, dentro de los 5 minutos: no se vuelve a pedir
    _t.sleep(0.3)
    assert len(llamadas) == 1

def test_uso_reciente_no_pide_nada(tmp_path, monkeypatch):
    llamadas = []
    p = vscode.Puente(carpeta=tmp_path, refrescar=lambda: llamadas.append(1))
    monkeypatch.setattr(p._cuenta, "edad_uso_guardado", lambda *a: 1.0)
    monkeypatch.setattr(p._cuenta, "leer_uso_guardado", lambda *a: None)
    p.uso()
    assert llamadas == []

def test_orden_para_pedir_el_uso_a_claude_code():
    from nexo import cuenta
    assert cuenta.orden_refrescar(["claude.exe"]) == ["claude.exe", "-p", "/usage", "--no-session-persistence"]
