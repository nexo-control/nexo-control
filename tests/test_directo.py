"""La pantalla del PC como vídeo en directo (HLS) para mandarla a una tele con Chromecast desde el móvil, como YouTube."""
from pathlib import Path

from nexo import directo


class ProcesoFalso:
    def __init__(self, orden, **kw):
        self.orden, self.vivo = orden, True

    def poll(self):
        return None if self.vivo else 0

    def terminate(self):
        self.vivo = False

    def wait(self, timeout=None):
        self.vivo = False


def nuevo(tmp_path, reloj=None):
    lanzados = []

    def lanzar(orden, **kw):
        p = ProcesoFalso(orden)
        lanzados.append(p)
        return p
    d = directo.Directo("ffmpeg", tmp_path / "hls", lanzar=lanzar, reloj=reloj or (lambda: 0.0))
    return d, lanzados


def test_arranca_ffmpeg_capturando_la_pantalla_en_hls(tmp_path):
    d, lanzados = nuevo(tmp_path)
    token = d.iniciar()
    o = lanzados[0].orden
    assert o[0] == "ffmpeg" and "gdigrab" in o and "desktop" in o and "hls" in o and "libx264" in o
    assert str(tmp_path / "hls" / "directo.m3u8") == o[-1]
    assert len(token) >= 20 and d.activo()


def test_solo_sirve_sus_ficheros_con_la_clave_buena(tmp_path):
    d, _ = nuevo(tmp_path)
    token = d.iniciar()
    (tmp_path / "hls" / "directo.m3u8").write_text("#EXTM3U", encoding="utf-8")
    (tmp_path / "hls" / "seg00001.ts").write_bytes(b"ts")
    assert d.archivo(token, "directo.m3u8") == tmp_path / "hls" / "directo.m3u8"
    assert d.archivo(token, "seg00001.ts") == tmp_path / "hls" / "seg00001.ts"
    assert d.archivo("mala", "directo.m3u8") is None
    assert d.archivo(token, "../config.json") is None and d.archivo(token, "otro.txt") is None


def test_se_para_solo_si_nadie_lo_mira(tmp_path):
    ahora = [0.0]
    d, lanzados = nuevo(tmp_path, reloj=lambda: ahora[0])
    token = d.iniciar()
    ahora[0] = 30
    d.archivo(token, "directo.m3u8")  # la tele lo pide: sigue
    ahora[0] = 70
    d.vigilar()
    assert d.activo()
    ahora[0] = 30 + directo.SIN_MIRAR + 1
    d.vigilar()
    assert not d.activo() and lanzados[0].vivo is False


def test_parar_y_tipos_de_contenido(tmp_path):
    d, lanzados = nuevo(tmp_path)
    d.iniciar()
    d.parar()
    assert not d.activo() and lanzados[0].vivo is False
    assert directo.tipo("directo.m3u8") == "application/vnd.apple.mpegurl" and directo.tipo("seg00001.ts") == "video/mp2t"
