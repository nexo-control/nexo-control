import re
from datetime import datetime, timezone

from nexo import cuenta, frases


def test_cada_frase_en_los_tres_idiomas_con_las_mismas_variables():
    for clave, es in frases.T["es"].items():
        for idioma in ("en", "pt"):
            assert clave in frases.T[idioma], (idioma, clave)
            assert set(re.findall(r"\{(\w+)", frases.T[idioma][clave])) == set(re.findall(r"\{(\w+)", es)), (idioma, clave)


def test_elige_idioma_y_rellena():
    assert frases.f("en", "limpiar_ofrecer", tam="1.5 MB", que=frases.f("en", "que_papelera"), n=3) == \
        "I can free 1.5 MB from the Recycle Bin (3 files). Shall I?"
    assert frases.f({"idioma": "pt"}, "sin_micro").startswith("Não há microfone")
    assert frases.f("fr", "sin_micro") == frases.f("en", "sin_micro")  # idioma desconocido: inglés


def test_megas_con_la_coma_de_cada_idioma():
    assert frases.mb(1_500_000, "es") == "1,5 MB" and frases.mb(1_500_000, "en") == "1.5 MB" and frases.mb(1_500_000, "pt") == "1,5 MB"


def test_uso_de_claude_en_ingles():
    ahora = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
    util = {"five_hour": {"utilization": 40, "resets_at": "2026-11-28T13:00:00+00:00"},
            "seven_day": {"utilization": 12, "resets_at": "2026-12-01T09:00:00+00:00"}}
    r = cuenta.resumen_uso(util, ahora, timezone.utc, idioma="en")
    assert r["sesion"]["renueva"] == "today at 13:00" and r["semana"]["renueva"] == "on Tuesday, December 1 at 09:00"
    assert cuenta.frase_uso(r, "en").startswith("You've used 40 % of the 5-hour session, which resets today at 13:00")
    assert cuenta.resumen_uso(util, ahora, timezone.utc)["sesion"]["renueva"] == "hoy a las 13:00"


def test_avisos_de_error_del_cerebro_en_el_idioma_del_cliente(tmp_path):
    from nexo import cerebro, config
    c = cerebro.Cerebro({**config.cargar(tmp_path / "no.json"), "idioma": "en"}, tmp_path / "s.json")
    assert c._en_su_idioma(cerebro.FRASES["cupo"]) == "I've hit the Claude usage limit. Try again later."
    assert c._en_su_idioma("Hola") == "Hola"
