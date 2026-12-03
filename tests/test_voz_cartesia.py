"""Voz de Cartesia para anuncios y reels (plan Scale regalado 12 meses). Sin red: solo se comprueba lo que se manda."""
from herramientas import voz_cartesia as vc


def test_peticion_con_voz_idioma_y_ajustes():
    p = vc.peticion("Hola, soy Nexo.", "es", voz="abc", velocidad=1.1, emocion="content")
    assert p["model_id"] == vc.MODELO
    assert p["transcript"] == "Hola, soy Nexo."
    assert p["voice"] == {"id": "abc"}
    assert p["language"] == "es"
    assert p["output_format"]["container"] == "wav" and p["output_format"]["sample_rate"] == 44100
    assert p["generation_config"] == {"speed": 1.1, "emotion": "content"}


def test_voz_por_defecto_de_cada_idioma():
    for idioma in ("es", "en", "pt"):
        assert vc.peticion("x", idioma)["voice"]["id"] == vc.VOZ[idioma]


def test_velocidad_dentro_de_lo_que_admite():
    assert vc.peticion("x", "es", velocidad=3)["generation_config"]["speed"] == 1.5
    assert vc.peticion("x", "es", velocidad=0.1)["generation_config"]["speed"] == 0.6


def test_dice_bien_los_nombres():
    assert vc.texto_hablado("Abre NexoControl en VS Code", "es") == "Abre Nexo Control en Vi Es Code"
    assert vc.texto_hablado("Open NexoControl", "en") == "Open Nexo Control"


def test_cabeceras_sin_clave_a_la_vista():
    c = vc.cabeceras("sk_car_x")
    assert c["Authorization"] == "Bearer sk_car_x" and c["Cartesia-Version"] == vc.VERSION


def test_sintetizar_sin_clave_devuelve_none(monkeypatch):
    def sin_clave():
        raise SystemExit("falta")
    monkeypatch.setattr(vc, "clave", sin_clave)
    assert vc.sintetizar("Hola", "es") is None


def test_sintetizar_idioma_sin_voz_devuelve_none():
    assert vc.sintetizar("Bonjour", "fr") is None


def test_instalador_graba_con_cartesia_y_si_falla_con_kokoro(monkeypatch):
    from instalador import voces
    monkeypatch.setattr(voces.voz_cartesia, "sintetizar", lambda t, i: b"CARTESIA")
    monkeypatch.setattr(voces.voz_kokoro, "sintetizar", lambda t, i: b"KOKORO")
    assert voces.grabar("Hola", "es") == (b"CARTESIA", "cartesia")
    monkeypatch.setattr(voces.voz_cartesia, "sintetizar", lambda t, i: None)
    assert voces.grabar("Hola", "es") == (b"KOKORO", "kokoro")
