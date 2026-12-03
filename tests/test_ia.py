import json

import pytest

from nexo import ia, manos
from tests.test_manos import AbrirFalso, PantallaFalsa, guion, herramienta


class WhatsFalso:
    def __init__(self):
        self.enviados = []

    def enviar(self, texto, destino="yo"):
        self.enviados.append(("texto", texto))
        return {"hecho": "ok"}

    def enviar_archivo(self, ruta, destino="yo", pie=""):
        self.enviados.append(("archivo", ruta.rsplit(".", 1)[-1], pie))
        return {"hecho": "ok"}


@pytest.fixture(autouse=True)
def sin_esperas(monkeypatch):
    monkeypatch.setattr(manos.time, "sleep", lambda s: None)


def asistente(tmp_path, ia_falsa, w=None):
    return ia.Asistente(PantallaFalsa(), AbrirFalso(), tmp_path, claves={}, llamar=ia_falsa,
                        dibujar=lambda d: b"\xff\xd8JPEG-" + d.encode(), whatsapp=w)


def test_crea_una_imagen_y_queda_en_resultados(tmp_path):
    a = asistente(tmp_path, guion(herramienta("crear_imagen", descripcion_en_ingles="a red cat"),
                                  {"content": "Aquí tienes el gato rojo."}))
    r = a.atender_sincrono("hazme una foto de un gato rojo")
    assert r["texto"] == "Aquí tienes el gato rojo."
    (adj,) = r["adjuntos"]
    assert adj["tipo"] == "imagen" and ia.nombre_seguro(adj["nombre"])
    assert (tmp_path / adj["nombre"]).read_bytes().startswith(b"\xff\xd8")
    assert a.historial()["resultados"][0]["pregunta"] == "hazme una foto de un gato rojo"


def test_crea_un_pdf_de_verdad_y_lo_manda_al_whatsapp(tmp_path):
    w = WhatsFalso()
    a = asistente(tmp_path, guion(herramienta("crear_pdf", titulo="Menú de la pousada",
                                              texto="# Desayuno\nTapioca y café.\n\n# Cena\nPescado con açaí."),
                                  herramienta("mandar_whatsapp"), {"content": "Hecho, te lo he mandado."}), w)
    r = a.atender_sincrono("hazme un PDF con el menú y mándamelo al WhatsApp")
    (adj,) = r["adjuntos"]
    assert (tmp_path / adj["nombre"]).read_bytes()[:4] == b"%PDF"
    assert w.enviados == [("archivo", "pdf", "Menú de la pousada")]


def test_el_boton_de_whatsapp_solo_manda_archivos_suyos(tmp_path):
    w = WhatsFalso()
    a = asistente(tmp_path, guion(herramienta("crear_imagen", descripcion_en_ingles="sea"), {"content": "Listo."}), w)
    nombre = a.atender_sincrono("una foto del mar")["adjuntos"][0]["nombre"]
    assert a.mandar_whatsapp(nombre) == {"hecho": "ok"}
    assert a.mandar_whatsapp("../config.json")["error"] == "no existe"
    assert a.mandar_whatsapp("noexiste1.jpg")["error"] == "no existe"


def test_la_memoria_sigue_tras_reiniciar(tmp_path):
    a = asistente(tmp_path, guion({"content": "Te llamas Ana."}))
    a.atender_sincrono("me llamo Ana, acuérdate")
    vistos = guion({"content": "Ana."})
    b = asistente(tmp_path, vistos)
    b.atender_sincrono("¿cómo me llamo?")
    contenido = json.dumps(vistos.vistos[0], ensure_ascii=False)
    assert "me llamo Ana" in contenido


def test_el_uso_sale_en_el_historial(tmp_path):
    a = asistente(tmp_path, guion({"content": "4"}))
    a.uso.apuntar("Groq", {"x-ratelimit-limit-requests": "1000", "x-ratelimit-remaining-requests": "999"})
    uso = {d["nombre"]: d for d in a.historial()["uso"]}
    assert uso["Groq"]["usado"] == 1 and uso["Groq"]["quedan"] == 999
    assert (tmp_path / "uso.json").exists()


def foto_png():
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (40, 30), "red").save(b, "PNG")
    return b.getvalue()


def test_subir_una_foto_y_preguntar_por_ella(tmp_path):
    vistas = []
    ia_falsa = guion(herramienta("mirar_subidas", pregunta="¿qué color es?"), {"content": "Es una foto roja."})
    a = ia.Asistente(PantallaFalsa(), AbrirFalso(), tmp_path, claves={}, llamar=ia_falsa,
                     mirar=lambda archivos, q: vistas.append([x["tipo"] for x in archivos]) or "roja")
    s = a.subir(foto_png(), "IMG_0001.png")
    assert s["tipo"] == "imagen" and s["nombre"].endswith(".jpg") and (tmp_path / s["nombre"]).read_bytes()[:2] == b"\xff\xd8"
    assert a.historial()["subidas"][0]["nombre"] == s["nombre"]
    r = a.atender_sincrono("¿de qué color es?")
    assert r["texto"] == "Es una foto roja." and vistas == [["imagen"]] and r["subidas"][0]["nombre"] == s["nombre"]
    assert "He subido: foto «IMG_0001.png»" in [m for m in ia_falsa.vistos[0] if m["role"] == "user"][-1]["content"]
    assert a.historial()["subidas"] == []  # ya se usó


def test_subir_cosas_raras_o_quitar(tmp_path):
    a = asistente(tmp_path, guion())
    assert "error" in a.subir(b"esto no es una foto", "x.txt")
    assert "error" in a.subir(b"", "vacio.jpg")
    pdf = a.subir(b"%PDF-1.4 hola", "factura.pdf")
    assert pdf["tipo"] == "pdf"
    assert a.quitar(pdf["nombre"]) and not (tmp_path / pdf["nombre"]).exists()
    assert not a.quitar("../uso.json")


def test_rehacer_foto_y_pdf_con_las_fotos(tmp_path):
    ia_falsa = guion(herramienta("rehacer_foto", cambios_en_ingles="at night"),
                     herramienta("crear_pdf", titulo="Álbum", texto="Mis fotos", incluir_fotos_subidas=True),
                     {"content": "Hecho."})
    dibujos = []
    a = ia.Asistente(PantallaFalsa(), AbrirFalso(), tmp_path, claves={}, llamar=ia_falsa,
                     mirar=lambda archivos, q: "a red square", dibujar=lambda d: dibujos.append(d) or foto_jpg())
    a.subir(foto_png(), "rojo.png")
    r = a.atender_sincrono("hazla de noche y hazme un PDF con la foto")
    assert dibujos == ["a red square\nChanges: at night"]
    assert [x["tipo"] for x in r["adjuntos"]] == ["imagen", "pdf"]
    assert (tmp_path / r["adjuntos"][1]["nombre"]).stat().st_size > 1000  # lleva la foto dentro


def foto_jpg():
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (40, 30), "blue").save(b, "JPEG")
    return b.getvalue()


def test_lo_subido_y_lo_creado_sale_en_el_visualizador(tmp_path):
    from nexo import visor
    a = asistente(tmp_path, guion())
    a.subir(b"%PDF-1.4 factura de prueba", "factura.pdf")
    lista = visor.Visor(visor.CARPETA).lista()
    assert len(lista) == 1 and lista[0]["tipo"] == "pdf" and "factura.pdf" in lista[0]["titulo"]
