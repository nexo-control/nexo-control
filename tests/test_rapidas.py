import pytest

from nexo import rapidas

DATOS = {
    "cpu_uso": 12, "ram_uso": 57, "ram_total_gb": 17.1,
    "discos": [{"letra": "C", "total_gb": 255, "libre_gb": 125.1, "pct_libre": 49},
               {"letra": "F", "total_gb": 999, "libre_gb": 741.5, "pct_libre": 74}],
    "temperaturas": {"cpu": 57, "gpu": 35, "discos": {"KINGCOMP 256GB": 40, "WDC WD10EZEX": 37}, "reciente": True},
}
AVISOS = [{"id": "ok", "nivel": "ok", "texto": "Todo en orden", "arreglo": None}]


@pytest.mark.parametrize("pregunta,trozo", [
    ("¿Qué temperatura tiene el procesador?", "procesador está a 57 grados"),
    ("temperatura de la CPU", "procesador está a 57 grados"),
    ("¿A cuánto está la gráfica?", "gráfica está a 35 grados"),
    ("¿Cómo van las temperaturas de los discos?", "KINGCOMP 256GB a 40"),
    ("¿Cuánta memoria estoy usando?", "memoria está al 57 %"),
    ("¿Cuánto espacio libre queda?", "C 125 GB"),
    ("¿Cómo está el ordenador?", "Todo en orden"),
])
def test_preguntas_de_estado_se_contestan_al_momento(pregunta, trozo):
    r = rapidas.responder(pregunta, DATOS, AVISOS)
    assert r is not None and trozo in r


@pytest.mark.parametrize("pregunta", [
    "abre Kodi y ponlo a máxima calidad",
    "cierra el programa que más memoria usa",
    "limpia los temporales",
    "busca en internet la temperatura máxima de un i7-4790",
    "hola",
    "¿qué programa usa más memoria?",
    "¿cuánta memoria usa Chrome?",
    "libera memoria",
    "dime qué carpeta ocupa más espacio",
    "vacía la papelera para tener más espacio libre",
    "¿qué proceso calienta más el procesador?",
])
def test_ordenes_y_otras_cosas_van_a_claude(pregunta):
    assert rapidas.responder(pregunta, DATOS, AVISOS) is None


def test_sin_datos_va_a_claude():
    assert rapidas.responder("¿Qué temperatura tiene el procesador?", None, None) is None


def test_temperaturas_viejas_lo_dice():
    d = dict(DATOS, temperaturas={"cpu": 57, "gpu": 35, "discos": {}, "reciente": False})
    assert "no tengo datos recientes" in rapidas.responder("temperatura del procesador", d, AVISOS)


def test_estado_con_avisos_los_cuenta():
    avisos = [{"id": "papelera", "nivel": "aviso", "texto": "La papelera ocupa 2.0 GB", "arreglo": "papelera"}]
    r = rapidas.responder("¿cómo está el ordenador?", DATOS, avisos)
    assert "La papelera ocupa 2.0 GB" in r


def test_si_falta_un_dato_no_dice_none():
    d = dict(DATOS, temperaturas={"cpu": 57, "gpu": None, "discos": {}, "reciente": True})
    assert "None" not in rapidas.responder("¿cómo está el ordenador?", d, AVISOS)


from datetime import datetime

EXTRA = {"ahora": datetime(2026, 11, 28, 7, 5), "tiempo": "En Sevilla ahora hace 27 grados, despejado.",
         "hoy": [{"tipo": "recordatorio", "cuando": "2026-11-28T10:00:00", "texto": "llamar a la encargada"}]}


@pytest.mark.parametrize("pregunta,trozo", [
    ("¿Qué hora es?", "Son las 7:05"),
    ("¿Qué día es hoy?", "sábado, 28 de noviembre"),
    ("¿Qué tiempo hace?", "27 grados"),
    ("¿Va a llover hoy?", "27 grados"),
])
def test_hora_fecha_y_tiempo_al_momento(pregunta, trozo):
    assert trozo in rapidas.responder(pregunta, DATOS, AVISOS, EXTRA)


def test_buenos_dias_es_una_rutina():
    r = rapidas.responder("Buenos días, Nexo", DATOS, AVISOS, EXTRA)
    assert r.startswith("¡Buenos días! Son las 7:05")
    assert "27 grados" in r and "a las 10:00, llamar a la encargada" in r and "Todo en orden" in r


def test_tiempo_sin_datos_va_a_claude():
    assert rapidas.responder("¿Qué tiempo hace?", DATOS, AVISOS, dict(EXTRA, tiempo=None)) is None


def test_tiempo_en_otra_ciudad_va_a_claude():
    assert rapidas.responder("¿Qué tiempo hace en Madrid?", DATOS, AVISOS, EXTRA) is None


import pytest as _pytest


@_pytest.mark.parametrize("t", ["¿Tengo correos nuevos?", "tengo algún correo", "¿Me ha llegado algún email?",
                                "hay correos nuevos en gmail", "cuántos correos tengo sin leer", "Nexo, ¿tengo mails?"])
def test_pregunta_de_correos_nuevos(t):
    assert rapidas.es_correos_nuevos(t)


@_pytest.mark.parametrize("t", ["¿tengo correos de Amazon?", "léeme el último correo", "busca el correo de la factura",
                                "responde al correo de Luis", "manda un correo a Ana", "abre el correo", "qué hora es"])
def test_lo_concreto_va_al_cerebro(t):
    assert not rapidas.es_correos_nuevos(t)


@pytest.mark.parametrize("idioma,pregunta,trozo", [
    ("en", "What's the CPU temperature?", "processor is at 57 degrees"),
    ("en", "How hot is the graphics card?", "graphics card is at 35 degrees"),
    ("en", "How much memory am I using?", "Memory is at 57 %"),
    ("en", "How much free space is left?", "C 125 GB"),
    ("en", "How is the computer?", "All good"),
    ("en", "What time is it?", "It's 7:05"),
    ("en", "What day is it today?", "Saturday, November 28"),
    ("en", "What's the weather like?", "27 grados"),
    ("pt", "Qual a temperatura do processador?", "processador está a 57 graus"),
    ("pt", "Quanta memória estou usando?", "memória está em 57 %"),
    ("pt", "Quanto espaço livre tem?", "C 125 GB"),
    ("pt", "Como está o computador?", "Tudo certo"),
    ("pt", "Que horas são?", "São 7:05"),
    ("pt", "Que dia é hoje?", "sábado, 28 de novembro"),
    ("pt", "Como está o tempo?", "27 grados"),
])
def test_contesta_en_el_idioma_del_cliente(idioma, pregunta, trozo):
    r = rapidas.responder(pregunta, DATOS, [], EXTRA, idioma=idioma)
    assert r and trozo in r, r


@pytest.mark.parametrize("idioma,pregunta", [
    ("en", "Open the browser"), ("en", "Which program uses the most memory?"), ("en", "What's the weather in London?"),
    ("pt", "Abra o navegador"), ("pt", "Qual programa usa mais memória?"), ("pt", "Como está o tempo em Lisboa?"),
])
def test_ordenes_en_otros_idiomas_van_a_claude(idioma, pregunta):
    assert rapidas.responder(pregunta, DATOS, [], EXTRA, idioma=idioma) is None


def test_buenos_dias_en_ingles_y_portugues():
    assert rapidas.responder("Good morning Nexo", DATOS, [], EXTRA, idioma="en").startswith("Good morning!")
    assert rapidas.responder("Bom dia Nexo", DATOS, [], EXTRA, idioma="pt").startswith("Bom dia!")


@pytest.mark.parametrize("idioma,t,si", [("en", "Do I have new emails?", True), ("en", "Read the email from Ana", False),
                                         ("pt", "Tenho e-mails novos?", True), ("pt", "Leia o e-mail da Ana", False)])
def test_correos_nuevos_en_otros_idiomas(idioma, t, si):
    assert rapidas.es_correos_nuevos(t, idioma=idioma) is si
