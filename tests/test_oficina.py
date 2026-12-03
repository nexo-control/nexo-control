import json
import time

from nexo import oficina


def muestra(**cambios):
    d = {"cpu": 5.0, "ram_pct": 20.0, "disco_libre_gb": 90.0, "disco_pct": 10.0, "temp": 45.0, "uptime_s": 3600,
         "carga": 0.1, "procesos": [{"nombre": "python3", "cpu": 3.0, "orden": "python3 trabajador.py"}],
         "servicios": {"cola": "active", "tunel": "active"},
         "cola": {"pendiente": 0, "en_curso": []}}
    d.update(cambios)
    return d


def test_cargar_lee_la_lista_y_descarta_lo_incompleto(tmp_path):
    f = tmp_path / "oficina.json"
    f.write_text(json.dumps({"llave": "~/.ssh/x", "ordenadores": [
        {"id": "mele", "nombre": "MeLE", "hosts": ["oficina@1.2.3.4"]},
        {"nombre": "sin id"}]}), encoding="utf-8")
    cfg = oficina.cargar(f)
    assert [o["id"] for o in cfg["ordenadores"]] == ["mele"]
    assert cfg["llave"] == "~/.ssh/x"


def test_sin_fichero_no_hay_ordenadores(tmp_path):
    assert oficina.cargar(tmp_path / "no.json")["ordenadores"] == []


def test_explica_reposo():
    frase, trabajando, avisos = oficina.explicar(muestra())
    assert not trabajando
    assert "reposo" in frase.lower()
    assert avisos == []


def test_explica_tarea_de_la_cola():
    en = [{"tipo": "transcribir", "objetivo": "Pasar audios a texto", "segundos": 125}]
    frase, trabajando, _ = oficina.explicar(muestra(cola={"pendiente": 3, "en_curso": en}))
    assert trabajando
    assert "Pasar audios a texto" in frase and "2 min" in frase and "3 en espera" in frase


def test_explica_procesador_ocupado_con_el_programa_que_mas_gasta():
    p = [{"nombre": "ffmpeg", "cpu": 180.0, "orden": "ffmpeg -i a.mp4"}]
    frase, trabajando, _ = oficina.explicar(muestra(cpu=85.0, procesos=p))
    assert trabajando and "ffmpeg" in frase and "85" in frase


def test_avisa_de_calor_servicio_parado_y_disco():
    _, _, avisos = oficina.explicar(muestra(temp=86.0, servicios={"cola": "failed"}, disco_libre_gb=4.0))
    texto = " ".join(a["texto"] for a in avisos)
    assert "86" in texto and "cola" in texto and "disco" in texto.lower()
    assert all(a["nivel"] in ("aviso", "grave") for a in avisos)


def test_apagado():
    frase, trabajando, avisos = oficina.explicar(None, visto=time.time() - 600)
    assert not trabajando and "apagado" in frase.lower() and "10 min" in frase


def test_prefijo_para_vscode_lleva_nombre_acceso_y_estado():
    pc = {"id": "mele", "nombre": "MeLE", "hosts": ["oficina@1.2.3.4"]}
    p = oficina.prefijo(pc, "~/.ssh/llave", "En reposo")
    assert "MeLE" in p and "ssh -i ~/.ssh/llave oficina@1.2.3.4" in p and "En reposo" in p


def test_vigilante_guarda_historial_limitado():
    pc = {"id": "a", "nombre": "A", "hosts": ["x@h"]}
    v = oficina.Vigilante({"llave": "k", "ordenadores": [pc]}, leer=lambda pc, llave: muestra(cpu=50.0), maximo=3)
    for _ in range(5):
        v.una_vuelta()
    d = v.ficha("a")
    assert len(d["historial"]) == 3 and d["historial"][-1]["cpu"] == 50.0
    assert d["encendido"] and d["nombre"] == "A"
    fila = v.lista()[0]
    assert fila["id"] == "a" and fila["cpu"] == 50.0 and fila["temp"] == 45.0 and len(fila["historial"]) == 3
    assert v.ficha("nada") is None


def test_vigilante_marca_apagado_si_no_responde():
    pc = {"id": "a", "nombre": "A", "hosts": ["x@h"]}
    v = oficina.Vigilante({"llave": "k", "ordenadores": [pc]}, leer=lambda pc, llave: None)
    v.una_vuelta()
    assert not v.ficha("a")["encendido"]


def test_frases_en_ingles_y_portugues():
    assert oficina.explicar(muestra(), idioma="en")[0].startswith("Idle")
    assert oficina.explicar(muestra(), idioma="pt")[0].startswith("Em repouso")
    assert oficina.explicar(None, idioma="en")[0] == "Off or not connected."
    assert set(oficina.TEXTOS["en"]) == set(oficina.TEXTOS["es"]) == set(oficina.TEXTOS["pt"])
