import os

from nexo import config, equipo


def test_carpetas_de_windows_existen():
    c = equipo.carpetas()
    assert set(c) == {"escritorio", "documentos", "descargas", "imagenes", "musica", "videos"}
    assert all(os.path.isdir(v) for v in c.values())


def test_navegador_predeterminado_tiene_nombre():
    n = equipo.navegador()
    assert n is None or isinstance(n, str) and len(n) > 1


def test_nombre_de_navegador_por_progid():
    assert equipo.nombre_navegador("BraveHTML") == "Brave"
    assert equipo.nombre_navegador("ChromeHTML") == "Google Chrome"
    assert equipo.nombre_navegador("MSEdgeHTM") == "Microsoft Edge"
    assert equipo.nombre_navegador("FirefoxURL-308046B0AF4A39CB") == "Firefox"
    assert equipo.nombre_navegador("algo-raro") is None


def test_ciudades_de_la_respuesta_de_open_meteo():
    datos = {"results": [{"name": "Sevilla", "country": "España", "admin1": "Andalucía", "latitude": 37.38,
                          "longitude": -5.97}]}
    assert equipo.ciudades(datos) == [{"nombre": "Sevilla", "lugar": "Andalucía, España", "lat": 37.38, "lon": -5.97}]
    assert equipo.ciudades({}) == []


def test_cargar_completa_lo_que_falta(tmp_path):
    (tmp_path / "c.json").write_text('{"idioma": "es"}', encoding="utf-8")
    cfg = config.cargar(tmp_path / "c.json")
    assert cfg["voz_movil"] == "es-ES-ElviraNeural"
    assert cfg["carpetas"]["escritorio"]
