from nexo import listas, tiempo


def test_lista_de_la_compra(tmp_path):
    l = listas.Listas(tmp_path / "listas.json")
    l.anadir("compra", "pan")
    l.anadir("Compra", "leche")
    l.anadir("compra", "Pan")  # no se repite
    assert l.ver("compra") == ["pan", "leche"]
    assert l.quitar("compra", "PAN") is True and l.ver("compra") == ["leche"]
    l.vaciar("compra")
    assert l.ver("compra") == [] and l.nombres() == []


def test_frase_de_lista(tmp_path):
    l = listas.Listas(tmp_path / "listas.json")
    assert listas.frase("compra", []) == "La lista compra está vacía."
    assert listas.frase("compra", ["pan", "leche", "huevos"]) == "En la lista compra tienes: pan, leche y huevos."


ACTUAL = {
    "current": {"temperature_2m": 28.4, "weather_code": 2, "wind_speed_10m": 18.0},
    "daily": {"temperature_2m_max": [31.2], "temperature_2m_min": [24.1], "precipitation_probability_max": [10]},
}


def test_frase_del_tiempo():
    f = tiempo.frase(ACTUAL, "Sevilla")
    assert f == "En Sevilla ahora hace 28 grados, parcialmente nublado. Hoy máxima de 31 y mínima de 24, con un 10 % de probabilidad de lluvia."


def test_url_open_meteo():
    u = tiempo.url(-5.79, -35.21)
    assert u.startswith("https://api.open-meteo.com/v1/forecast?") and "latitude=-5.79" in u and "timezone=auto" in u


def test_sin_internet_no_rompe(monkeypatch):
    def falla(*a, **k):
        raise OSError("sin red")
    monkeypatch.setattr(tiempo.urllib.request, "urlopen", falla)
    assert tiempo.consultar(-5.79, -35.21) is None
