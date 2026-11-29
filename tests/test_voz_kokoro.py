"""Voz con licencia para vender: Kokoro (Apache 2.0), en el propio PC. edge-tts queda solo de reserva."""
import io
import wave

import numpy as np
import pytest

from nexo import voz, voz_kokoro


def test_voz_de_cada_idioma():
    assert voz_kokoro.voz_de("en") == ("af_heart", "en-us")
    assert voz_kokoro.voz_de("es") == ("ef_dora", "es")
    assert voz_kokoro.voz_de("pt") == ("pf_dora", "pt-br")
    assert voz_kokoro.voz_de("fr") is None  # sin voz de Kokoro: se usa la de reserva


def test_wav_valido_desde_muestras():
    datos = voz_kokoro.a_wav(np.sin(np.linspace(0, 100, 24000)).astype(np.float32) * 0.5, 24000)
    with wave.open(io.BytesIO(datos)) as w:
        assert w.getframerate() == 24000 and w.getnchannels() == 1 and w.getnframes() == 24000


def test_sin_modelo_no_esta_disponible(tmp_path):
    assert voz_kokoro.disponible(tmp_path) is False


def test_tipo_de_audio_por_su_cabecera():
    assert voz.tipo_audio(b"RIFF\x00\x00\x00\x00WAVEfmt ") == "audio/wav"
    assert voz.tipo_audio(b"ID3\x04") == "audio/mpeg"


@pytest.mark.asyncio
async def test_usa_kokoro_si_hay_modelo_y_reserva_si_no(monkeypatch):
    monkeypatch.setattr(voz_kokoro, "disponible", lambda carpeta=None: True)
    monkeypatch.setattr(voz_kokoro, "sintetizar", lambda texto, idioma, carpeta=None: b"RIFFkokoro")
    assert await voz.sintetizar("Hola", idioma="es") == b"RIFFkokoro"

    monkeypatch.setattr(voz_kokoro, "disponible", lambda carpeta=None: False)

    async def edge(texto, nombre):
        return b"ID3edge"
    monkeypatch.setattr(voz, "_edge", edge)
    assert await voz.sintetizar("Hola", "es-ES-ElviraNeural", idioma="es") == b"ID3edge"
