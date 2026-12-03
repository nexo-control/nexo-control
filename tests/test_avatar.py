"""«Tu avatar»: vídeo del usuario hablando con su foto y su voz (InfiniteTalk en kie.ai, con su propia cuenta)."""
import shutil
import threading

import pytest

from nexo import avatar, ia, manos
from tests.test_manos import AbrirFalso, PantallaFalsa, guion, herramienta

def _jpeg() -> bytes:
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 150, 120)).save(b, "JPEG")
    return b.getvalue()


JPEG = _jpeg()


@pytest.fixture(autouse=True)
def sin_esperas(monkeypatch):
    monkeypatch.setattr(manos.time, "sleep", lambda s: None)


# ----------------------------------------------------------------- precio y trozos
def test_coste_por_segundo_y_calidad():
    assert avatar.coste(15, "720p") == pytest.approx(0.90)
    assert avatar.coste(15, "480p") == pytest.approx(0.23)  # se redondea hacia arriba: nunca menos de lo que se cobra
    assert avatar.coste(10.2, "720p") == pytest.approx(0.66)  # se cobra el segundo empezado


def test_trozos_de_15_segundos_como_mucho():
    assert avatar.trozos(12) == [(0, 12)]
    assert avatar.trozos(40) == [(0, 15), (15, 15), (30, 10)]
    assert avatar.trozos(30) == [(0, 15), (15, 15)]


def test_reconoce_audio_por_sus_primeros_bytes():
    assert avatar.es_audio(b"ID3\x04" + b"0" * 20)
    assert avatar.es_audio(b"RIFF\x00\x00\x00\x00WAVEfmt ")
    assert avatar.es_audio(b"OggS" + b"0" * 20)
    assert avatar.es_audio(b"\x1aE\xdf\xa3" + b"0" * 20)      # webm (Chrome)
    assert avatar.es_audio(b"\x00\x00\x00\x1cftypM4A " + b"0" * 8)  # m4a / mp4 (iPhone)
    assert not avatar.es_audio(JPEG)
    assert not avatar.es_audio(b"%PDF-1.7")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="sin ffmpeg")
def test_convierte_y_mide_un_audio_de_verdad(tmp_path):
    import io
    import math
    import struct
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 10))) for i in range(16000 * 3)))
    destino = tmp_path / "voz.mp3"
    avatar.a_mp3(b.getvalue(), destino)
    assert destino.stat().st_size > 1000
    assert avatar.duracion(destino) == pytest.approx(3, abs=0.2)


# ----------------------------------------------------------------- generador (kie simulado)
class KieFalso:
    def __init__(self):
        self.subidos, self.tareas = [], []

    def subir(self, ruta, tipo):
        self.subidos.append(tipo)
        return f"https://kie/{len(self.subidos)}"

    def tarea(self, cuerpo):
        self.tareas.append(cuerpo)
        return f"https://kie/video{len(self.tareas)}.mp4"


def test_generador_hace_un_video_por_trozo_y_los_une(tmp_path, monkeypatch):
    k = KieFalso()
    g = avatar.Generador({"KIE_API_KEY": "x"}, subir=k.subir, tarea=k.tarea,
                         bajar=lambda url, destino: destino.write_bytes(url.encode()))
    monkeypatch.setattr(avatar, "duracion", lambda ruta, ffmpeg="ffmpeg": 40.0)
    monkeypatch.setattr(avatar, "cortar", lambda origen, inicio, largo, destino, ffmpeg="ffmpeg": destino.write_bytes(b"a"))
    unidos = []
    monkeypatch.setattr(avatar, "unir", lambda piezas, destino, ffmpeg="ffmpeg": (unidos.extend(p.read_bytes() for p in piezas),
                                                                                destino.write_bytes(b"mp4")))
    foto, voz = tmp_path / "f.jpg", tmp_path / "v.mp3"
    foto.write_bytes(JPEG), voz.write_bytes(b"ID3")
    g.crear(foto, voz, tmp_path / "salida.mp4", "720p")
    assert (tmp_path / "salida.mp4").read_bytes() == b"mp4"
    assert len(k.tareas) == 3 and k.subidos.count("image/jpeg") == 1  # la foto se sube una sola vez
    assert {t["model"] for t in k.tareas} == {"infinitalk/from-audio"}
    assert {t["input"]["resolution"] for t in k.tareas} == {"720p"}
    assert unidos == [b"https://kie/video1.mp4", b"https://kie/video2.mp4", b"https://kie/video3.mp4"]


def test_sin_clave_de_kie_no_esta_configurado():
    assert not avatar.Generador({}).configurado()
    assert avatar.Generador({"KIE_API_KEY": "x"}).configurado()


# ----------------------------------------------------------------- en la pestaña IA
class AvatarFalso:
    MAX = 60

    def __init__(self, segundos=12.0, clave=True):
        self.segundos, self.clave, self.hechos = segundos, clave, []
        self.listo = threading.Event()

    def configurado(self):
        return self.clave

    def duracion(self, ruta):
        return self.segundos

    def a_mp3(self, datos, destino):
        destino.write_bytes(b"ID3mp3")

    def crear(self, foto, audio, destino, resolucion="720p"):
        self.hechos.append((foto.name, audio.name, resolucion))
        destino.write_bytes(b"MP4")
        self.listo.set()


def asistente(tmp_path, ia_falsa, av, voz=None):
    return ia.Asistente(PantallaFalsa(), AbrirFalso(), tmp_path, claves={}, llamar=ia_falsa,
                        dibujar=lambda d: JPEG, avatar=av, voz=voz or (lambda texto: b"RIFFwav"))


def _esperar(av):
    assert av.listo.wait(5)
    for h in threading.enumerate():  # el hilo apunta el resultado justo después de crear el vídeo
        if h.name == "avatar":
            h.join(5)


def test_subir_voz_y_hacer_el_avatar_solo_tras_decir_que_si(tmp_path):
    av = AvatarFalso(12.0)
    a = asistente(tmp_path, guion(herramienta("crear_avatar"), {"content": "Cuesta 0,72 $. ¿Lo hago?"},
                                  herramienta("crear_avatar", confirmado=True), {"content": "Haciéndolo."}), av)
    foto = a.subir(JPEG, "yo.jpg")
    voz = a.subir(b"\x1aE\xdf\xa3" + b"0" * 40, "voz.webm")
    assert foto["tipo"] == "imagen" and voz["tipo"] == "audio" and voz["nombre"].endswith(".mp3")
    r = a.atender_sincrono("hazme mi avatar")
    assert av.hechos == [] and r["adjuntos"] == []          # primero solo el precio
    a.atender_sincrono("sí")
    _esperar(av)
    assert av.hechos == [(foto["nombre"], voz["nombre"], "720p")]
    (video,) = [x for r in a.historial()["resultados"] for x in r["adjuntos"]]
    assert video["tipo"] == "video" and ia.nombre_seguro(video["nombre"]) and video["nombre"].endswith(".mp4")


def test_confirmar_a_la_primera_no_vale(tmp_path):
    av = AvatarFalso()
    a = asistente(tmp_path, guion(herramienta("crear_avatar", confirmado=True), {"content": "¿Lo hago?"}), av)
    a.subir(JPEG, "yo.jpg"), a.subir(b"OggS" + b"0" * 40, "voz.ogg")
    a.atender_sincrono("hazme mi avatar ya")
    assert av.hechos == []


def test_sin_voz_usa_el_texto_con_la_voz_de_nexo(tmp_path):
    av = AvatarFalso(5.0)
    dichos = []
    a = asistente(tmp_path, guion(herramienta("crear_avatar", texto_a_decir="Hola, soy yo"), {"content": "0,30 $"},
                                  herramienta("crear_avatar", texto_a_decir="Hola, soy yo", confirmado=True),
                                  {"content": "Vale."}), av, voz=lambda t: dichos.append(t) or b"RIFFwav")
    a.subir(JPEG, "yo.jpg")
    a.atender_sincrono("que mi avatar diga hola")
    a.atender_sincrono("sí")
    _esperar(av)
    assert dichos == ["Hola, soy yo"] and len(av.hechos) == 1


def test_sin_foto_sin_kie_o_demasiado_largo_no_hace_nada(tmp_path):
    for av, subir_foto in ((AvatarFalso(), False), (AvatarFalso(clave=False), True), (AvatarFalso(75.0), True)):
        respuestas = []
        def llamar(mensajes, _r=respuestas, _paso=[0]):
            _paso[0] += 1
            if _paso[0] == 1:
                return herramienta("crear_avatar")
            _r.append(mensajes[-1]["content"])
            return {"content": "No se puede."}
        a = ia.Asistente(PantallaFalsa(), AbrirFalso(), tmp_path, claves={}, llamar=llamar, avatar=av)
        if subir_foto:
            a.subir(JPEG, "yo.jpg")
        a.subir(b"OggS" + b"0" * 40, "voz.ogg")
        a.atender_sincrono("hazme mi avatar")
        assert av.hechos == [] and respuestas and "NO" in respuestas[0].upper()
