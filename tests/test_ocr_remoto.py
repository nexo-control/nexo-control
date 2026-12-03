"""Lectura del texto de la pantalla en otro ordenador (opcional): si no está configurado o falla, Nexo sigue igual."""
from nexo import ocr_remoto

TSV = """level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext
5\t1\t1\t1\t1\t1\t100\t40\t60\t20\t95\tGuardar
5\t1\t1\t1\t1\t2\t170\t40\t70\t20\t91\tcambios
5\t1\t1\t1\t2\t1\t100\t90\t50\t20\t30\tbasura
5\t1\t2\t1\t1\t1\t400\t300\t80\t24\t88\tAceptar
"""


def test_tsv_a_lineas_con_centro_y_sin_palabras_dudosas():
    lineas = ocr_remoto.lineas_de_tsv(TSV, conf_min=60)
    assert lineas == [("Guardar cambios", 170, 50), ("Aceptar", 440, 312)]


def test_texto_para_nexo():
    t = ocr_remoto.como_texto([("Guardar cambios", 170, 50), ("Aceptar", 440, 312)])
    assert t == "Guardar cambios @170,50\nAceptar @440,312"


def test_sin_configurar_no_hace_nada():
    assert ocr_remoto.leer(b"jpg", {}) is None
    assert ocr_remoto.leer(b"jpg", {"ocr_remoto": {"activo": False, "ssh": "a@b"}}) is None


def test_si_falla_devuelve_none(monkeypatch):
    def roto(*a, **k):
        raise OSError("sin red")
    monkeypatch.setattr(ocr_remoto.subprocess, "run", roto)
    assert ocr_remoto.leer(b"jpg", {"ocr_remoto": {"activo": True, "ssh": "a@b", "llave": "x"}}) is None


def test_vista_texto_sin_lector_devuelve_la_imagen(monkeypatch, tmp_path):
    from nexo import vista
    monkeypatch.setattr(vista, "mirar", lambda carpeta=None: {"imagen": str(tmp_path / "a.jpg"), "ancho": 10, "alto": 10})
    (tmp_path / "a.jpg").write_bytes(b"x")
    r = vista.texto(tmp_path, conf={})
    assert "imagen" in r and "texto" not in r


def test_vista_texto_con_lector(monkeypatch, tmp_path):
    from nexo import vista
    monkeypatch.setattr(vista, "mirar", lambda carpeta=None: {"imagen": str(tmp_path / "a.jpg"), "ancho": 10, "alto": 10})
    (tmp_path / "a.jpg").write_bytes(b"x")
    monkeypatch.setattr(ocr_remoto, "leer", lambda jpg, conf: "Aceptar @440,312")
    r = vista.texto(tmp_path, conf={"ocr_remoto": {"activo": True}})
    assert r["texto"] == "Aceptar @440,312"


def test_si_tarda_demasiado_devuelve_none(monkeypatch):
    import subprocess

    def lento(*a, **k):
        raise subprocess.TimeoutExpired("ssh", 1)
    monkeypatch.setattr(ocr_remoto.subprocess, "run", lento)
    assert ocr_remoto.leer(b"jpg", {"ocr_remoto": {"activo": True, "ssh": "a@b", "llave": "x", "max_s": 1}}) is None
