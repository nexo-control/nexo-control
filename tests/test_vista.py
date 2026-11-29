from nexo import vista

MON = {"left": 0, "top": 0, "width": 1920, "height": 1080}


def test_punto_de_la_imagen_a_la_pantalla():
    info = vista.mapa(MON, None, 1280)  # vista entera reducida a 1280 de ancho
    assert info["ancho"] == 1280 and info["alto"] == 720
    assert vista.a_pantalla(640, 360, info) == (960, 540)
    assert vista.a_pantalla(5000, -3, info) == (1919, 0)  # fuera de la pantalla: al borde


def test_zona_ampliada_sin_reducir():
    info = vista.mapa(MON, (100, 50, 300, 200), 1280)  # zona en puntos de la pantalla
    assert (info["ancho"], info["alto"]) == (300, 200)
    assert vista.a_pantalla(10, 20, info) == (110, 70)


def test_guarda_pocas_imagenes_y_limpia(tmp_path):
    for i in range(6):
        vista.guardar(b"jpg", {"ancho": 1, "alto": 1}, tmp_path)
    assert len(list(tmp_path.glob("vista-*.jpg"))) == vista.MAXIMO
    assert vista.ultima(tmp_path)["ancho"] == 1
    assert vista.limpiar(tmp_path) == vista.MAXIMO
    assert list(tmp_path.glob("vista-*.jpg")) == [] and vista.ultima(tmp_path) is None


def test_clic_usa_la_ultima_vista(tmp_path, monkeypatch):
    hechos = []
    monkeypatch.setattr(vista, "_clic_en", lambda x, y, b: hechos.append((x, y, b)))
    vista.guardar(b"jpg", vista.mapa(MON, None, 1280), tmp_path)
    r = vista.accion(["clic", "640", "360", "doble"], tmp_path, mirar=False)
    assert hechos == [(960, 540, "doble")] and r["hecho"].startswith("clic")


def test_clic_sin_haber_mirado_avisa(tmp_path):
    assert "error" in vista.accion(["clic", "1", "1"], tmp_path, mirar=False)


def test_ordenes_desconocidas(tmp_path):
    assert "error" in vista.accion(["bailar"], tmp_path, mirar=False)
    assert "error" in vista.accion(["tecla", "rm -rf"], tmp_path, mirar=False)
