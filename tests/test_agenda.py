from datetime import datetime, timedelta

from nexo import agenda

AHORA = datetime(2026, 11, 28, 7, 0, 0)


def test_anadir_y_listar(tmp_path):
    a = agenda.Agenda(tmp_path / "agenda.json")
    i = a.anadir("recordatorio", AHORA + timedelta(hours=2), "llamar a la encargada")
    lista = a.listar()
    assert len(lista) == 1 and lista[0]["id"] == i and lista[0]["texto"] == "llamar a la encargada"


def test_vence_una_sola_vez(tmp_path):
    a = agenda.Agenda(tmp_path / "agenda.json")
    a.anadir("temporizador", AHORA + timedelta(minutes=5), "la pasta")
    assert a.vencidos(AHORA) == []
    v = a.vencidos(AHORA + timedelta(minutes=5, seconds=1))
    assert [x["texto"] for x in v] == ["la pasta"]
    assert a.vencidos(AHORA + timedelta(minutes=6)) == [] and a.listar() == []


def test_alarma_diaria_se_reprograma(tmp_path):
    a = agenda.Agenda(tmp_path / "agenda.json")
    a.anadir("alarma", AHORA, "despertarse", repetir="diario")
    assert len(a.vencidos(AHORA + timedelta(seconds=1))) == 1
    siguiente = a.listar()[0]["cuando"]
    assert siguiente == (AHORA + timedelta(days=1)).isoformat(timespec="seconds")


def test_otra_instancia_ve_lo_que_apunta_la_orden(tmp_path):
    servidor = agenda.Agenda(tmp_path / "agenda.json")
    assert servidor.listar() == []
    agenda.Agenda(tmp_path / "agenda.json").anadir("recordatorio", AHORA, "regar")
    assert [x["texto"] for x in servidor.listar()] == ["regar"]


def test_quitar(tmp_path):
    a = agenda.Agenda(tmp_path / "agenda.json")
    i = a.anadir("recordatorio", AHORA, "x")
    assert a.quitar(i) is True and a.listar() == [] and a.quitar(i) is False


def test_fichero_roto_no_rompe(tmp_path):
    f = tmp_path / "agenda.json"
    f.write_text("{roto", encoding="utf-8")
    assert agenda.Agenda(f).listar() == []


def test_frase_de_aviso():
    assert agenda.frase({"tipo": "temporizador", "texto": "la pasta"}) == "Se acabó el temporizador: la pasta."
    assert agenda.frase({"tipo": "alarma", "texto": ""}) == "¡Es la hora de tu alarma!"
    assert agenda.frase({"tipo": "recordatorio", "texto": "regar"}) == "Te recuerdo: regar."


def test_de_hoy(tmp_path):
    a = agenda.Agenda(tmp_path / "agenda.json")
    a.anadir("recordatorio", AHORA + timedelta(hours=3), "hoy")
    a.anadir("recordatorio", AHORA + timedelta(days=2), "otro día")
    assert [x["texto"] for x in a.de_hoy(AHORA)] == ["hoy"]
