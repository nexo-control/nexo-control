import wave
from pathlib import Path

import numpy as np
import pytest

from nexo import config, oido

AUDIO = Path(__file__).parent / "audio"


def leer_wav(nombre):
    with wave.open(str(AUDIO / nombre)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


@pytest.mark.parametrize("texto,esperado", [
    ("Nexo, abre el bloc de notas", "abre el bloc de notas"),
    ("nexo. Pon música.", "Pon música."),
    ("Nexus abre Kodi", "abre Kodi"),
    ("¡Nexo! ¿Qué temperatura tiene el procesador?", "¿Qué temperatura tiene el procesador?"),
    ("Nexo.", ""),
    ("hola qué tal", None),
    ("anexo del contrato", None),
])
def test_quitar_palabra(texto, esperado):
    assert oido.quitar_palabra(texto, "nexo") == esperado


@pytest.mark.parametrize("texto", ["", "   ", "...", "¿?", "Gracias.", "Subtítulos realizados por la comunidad de Amara.org"])
def test_texto_vacio_o_alucinacion_no_es_orden(texto):
    assert oido.es_orden(texto) is False


def test_texto_normal_es_orden():
    assert oido.es_orden("abre la calculadora") is True


def _sin_modelo_es() -> bool:
    return not (oido.modelo_vosk({"idioma": "es"}) / "am").exists()


# Estas pruebas usan voz de verdad y el modelo español de Vosk (no va en el repositorio):
#   .venv\Scripts\python herramientas\descargar_modelos.py es
necesita_modelo = pytest.mark.skipif(_sin_modelo_es(), reason="falta el modelo de Vosk en español: descargar_modelos.py es")


@pytest.fixture(scope="module")
def el_oido():
    cfg = {**config.cargar(), "idioma": "es"}  # los audios de prueba están en español
    o = oido.Oido(cfg, al_oir=lambda t: None)
    o.cargar_modelos()
    return o


@necesita_modelo
def test_whisper_entiende_la_voz(el_oido):
    assert "calculadora" in el_oido.transcribir(leer_wav("orden.wav")).lower()


@necesita_modelo
def test_vosk_oye_la_palabra(el_oido):
    assert el_oido.oye_palabra(leer_wav("con_palabra.wav")) is True


@necesita_modelo
def test_vosk_no_se_dispara_sin_la_palabra(el_oido):
    assert el_oido.oye_palabra(leer_wav("sin_palabra.wav")) is False


@necesita_modelo
def test_frase_entera_con_palabra_llega_sin_la_palabra():
    oidas = []
    o = oido.Oido({**config.cargar(), "idioma": "es"}, al_oir=oidas.append)
    o.cargar_modelos()
    o.procesar_frase(leer_wav("con_palabra.wav"), exigir_palabra=True)
    o.procesar_frase(leer_wav("sin_palabra.wav"), exigir_palabra=True)
    assert len(oidas) == 1 and "calculadora" in oidas[0].lower() and "nexo" not in oidas[0].lower()


def test_hay_microfono_ignora_el_virtual_de_steam(monkeypatch):
    monkeypatch.setattr(oido.sd, "query_devices", lambda: [
        {"name": "Microfone (Steam Streaming Microphone)", "max_input_channels": 2},
        {"name": "Alto-falantes", "max_input_channels": 0},
    ])
    assert oido.hay_microfono() is False


HOSTAPIS = [{"name": "MME"}, {"name": "Windows DirectSound"}, {"name": "Windows WASAPI"}, {"name": "Windows WDM-KS"}]


def test_conectores_vacios_de_wdm_ks_no_cuentan(monkeypatch):
    monkeypatch.setattr(oido.sd, "query_hostapis", lambda: HOSTAPIS)
    monkeypatch.setattr(oido.sd, "query_devices", lambda: [
        {"name": "Microfone (Steam Streaming Microphone)", "max_input_channels": 2, "hostapi": 2},
        {"name": "Microfone (Realtek HD Audio Mic input)", "max_input_channels": 2, "hostapi": 3},
    ])
    assert oido.hay_microfono() is False and oido.elegir_microfono() is None


def test_microfono_usb_activo_se_elige(monkeypatch):
    monkeypatch.setattr(oido.sd, "query_hostapis", lambda: HOSTAPIS)
    monkeypatch.setattr(oido.sd, "query_devices", lambda: [
        {"name": "Microfone (Steam Streaming Microphone)", "max_input_channels": 2, "hostapi": 2},
        {"name": "Microfone (Anker PowerConf S330)", "max_input_channels": 1, "hostapi": 0},
        {"name": "Microfone (Anker PowerConf S330)", "max_input_channels": 1, "hostapi": 2},
    ])
    assert oido.hay_microfono() is True and oido.elegir_microfono() == 2


def test_hablar_caduca_si_no_dices_nada(monkeypatch):
    estados, procesadas = [], []
    o = oido.Oido(config.cargar(), al_oir=lambda t: None, al_estado=estados.append)
    monkeypatch.setattr(o, "procesar_frase", lambda audio, exigir_palabra: procesadas.append(exigir_palabra))
    ahora = [1000.0]
    monkeypatch.setattr(oido.time, "monotonic", lambda: ahora[0])
    o.pulsar()
    ahora[0] += 7  # pasan 7 s sin hablar: lo siguiente (la tele) no es una orden
    o._frase_lista(np.zeros(16000, np.float32))
    assert procesadas == []
    assert o.esperando() is False


def test_hablar_dentro_de_plazo_vale(monkeypatch):
    procesadas = []
    o = oido.Oido(config.cargar(), al_oir=lambda t: None)
    monkeypatch.setattr(o, "procesar_frase", lambda audio, exigir_palabra: procesadas.append(exigir_palabra))
    ahora = [1000.0]
    monkeypatch.setattr(oido.time, "monotonic", lambda: ahora[0])
    o.pulsar()
    ahora[0] += 3
    o._frase_lista(np.zeros(16000, np.float32))
    assert procesadas == [False]


def test_mientras_nexo_habla_no_se_oye_a_si_mismo(monkeypatch):
    procesadas = []
    o = oido.Oido(config.cargar(), al_oir=lambda t: None)
    monkeypatch.setattr(o, "procesar_frase", lambda audio, exigir_palabra: procesadas.append(exigir_palabra))
    ahora = [1000.0]
    monkeypatch.setattr(oido.time, "monotonic", lambda: ahora[0])
    o.pulsar()
    o.callar(True)  # Nexo está hablando
    o._frase_lista(np.zeros(16000, np.float32))
    o.callar(False)
    o._frase_lista(np.zeros(16000, np.float32))  # justo al acabar: aún es el eco de su voz
    assert procesadas == []
    ahora[0] += 1
    o.pulsar()
    o._frase_lista(np.zeros(16000, np.float32))
    assert procesadas == [False]


class _WhisperFalso:
    def __init__(self):
        self.pedido = {}

    def transcribe(self, audio, **kw):
        self.pedido = kw
        return [], None


@pytest.mark.parametrize("idioma,pista", [("es", "abre"), ("en", "open"), ("pt", "abra")])
def test_whisper_escucha_en_el_idioma_del_cliente(idioma, pista):
    o = oido.Oido({"idioma": idioma}, al_oir=lambda t: None)
    o.whisper = _WhisperFalso()
    o.transcribir(np.zeros(16000, dtype=np.float32))
    assert o.whisper.pedido["language"] == idioma and pista in o.whisper.pedido["initial_prompt"]


@pytest.mark.parametrize("idioma,modelo", [("es", "vosk-model-small-es-0.42"), ("en", "vosk-model-small-en-us-0.15"),
                                           ("pt", "vosk-model-small-pt-0.3"), ("fr", "vosk-model-small-en-us-0.15")])
def test_modelo_vosk_del_idioma(idioma, modelo):
    assert oido.modelo_vosk({"idioma": idioma}).name == modelo
    assert oido.modelo_vosk({"idioma": idioma, "modelo_vosk": "C:/otro"}) == Path("C:/otro")


def test_palabra_de_activacion_que_conoce_cada_modelo():
    assert oido.palabra_vosk("es") == "nexo" and oido.palabra_vosk("pt") == "nexo" and oido.palabra_vosk("en") == "nexus"
    assert "nexus" in oido.competidoras("en") and "[unk]" in oido.competidoras("en")


def test_alucinaciones_en_ingles_y_portugues_no_son_ordenes():
    assert not oido.es_orden("Thanks for watching!") and not oido.es_orden("Obrigado por assistir.")


def test_con_groq_transcribe_en_la_nube_y_si_falla_en_local(monkeypatch):
    o = oido.Oido({"idioma": "es", "transcripcion": "groq"}, al_oir=lambda t: None)
    o.whisper = _WhisperFalso()
    llamadas = []

    def nube(audio, idioma, clave):
        llamadas.append((idioma, clave))
        return "abre la calculadora"
    monkeypatch.setattr(oido, "_groq", nube)
    monkeypatch.setattr(oido, "_clave_groq", lambda: "gsk_x")
    assert o.transcribir(np.zeros(16000, dtype=np.float32)) == "abre la calculadora" and llamadas == [("es", "gsk_x")]

    def rota(audio, idioma, clave):
        raise OSError("sin internet")
    monkeypatch.setattr(oido, "_groq", rota)
    assert o.transcribir(np.zeros(16000, dtype=np.float32)) == ""  # el Whisper local de prueba no oye nada


def test_por_defecto_todo_en_local(monkeypatch):
    o = oido.Oido({"idioma": "es"}, al_oir=lambda t: None)
    o.whisper = _WhisperFalso()
    monkeypatch.setattr(oido, "_groq", lambda *a: (_ for _ in ()).throw(AssertionError("no debía ir a la nube")))
    o.transcribir(np.zeros(16000, dtype=np.float32))
