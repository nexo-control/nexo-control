from nexo import analisis, config

U = config.POR_DEFECTO["umbrales"]


def datos(**cambios):
    d = {
        "cpu_uso": 10, "ram_uso": 40, "ram_total_gb": 16,
        "discos": [{"letra": "C", "total_gb": 255, "libre_gb": 125, "pct_libre": 49}],
        "red": {"bajada_kbs": 0, "subida_kbs": 0}, "dias_encendido": 1,
        "temperaturas": {"cpu": 50, "gpu": 35, "discos": {"WDC": 37}, "reciente": True},
        "salud_discos": [{"nombre": "WDC", "salud": "Healthy"}], "procesos": [],
    }
    d.update(cambios)
    return d


EXTRA = {"temporales_gb": 0.1, "papelera_gb": 0.0}


def ids(avisos):
    return {a["id"]: a for a in avisos}


def test_todo_normal_da_un_solo_ok():
    a = analisis.analizar(datos(), EXTRA, U)
    assert len(a) == 1 and a[0]["nivel"] == "ok" and a[0]["texto"] == "Todo en orden"


def test_cpu_81_es_grave_y_72_es_aviso():
    t = {"cpu": 81, "gpu": 35, "discos": {}, "reciente": True}
    assert ids(analisis.analizar(datos(temperaturas=t), EXTRA, U))["cpu_temp"]["nivel"] == "grave"
    t["cpu"] = 72
    assert ids(analisis.analizar(datos(temperaturas=t), EXTRA, U))["cpu_temp"]["nivel"] == "aviso"


def test_disco_46_es_aviso():
    t = {"cpu": 50, "gpu": 35, "discos": {"WDC": 46}, "reciente": True}
    assert any(a["nivel"] == "aviso" and "WDC" in a["texto"] for a in analisis.analizar(datos(temperaturas=t), EXTRA, U))


def test_c_con_8_por_ciento_libre_es_grave():
    d = datos(discos=[{"letra": "C", "total_gb": 255, "libre_gb": 20, "pct_libre": 8}])
    assert ids(analisis.analizar(d, EXTRA, U))["espacio_C"]["nivel"] == "grave"


def test_papelera_grande_tiene_arreglo():
    a = ids(analisis.analizar(datos(), {"temporales_gb": 0.1, "papelera_gb": 1.5}, U))["papelera"]
    assert a["nivel"] == "aviso" and a["arreglo"] == "papelera"


def test_temporales_grandes_tienen_arreglo():
    a = ids(analisis.analizar(datos(), {"temporales_gb": 2.0, "papelera_gb": 0}, U))["temporales"]
    assert a["arreglo"] == "temporales"


def test_nueve_dias_encendido_es_aviso():
    assert ids(analisis.analizar(datos(dias_encendido=9), EXTRA, U))["reiniciar"]["nivel"] == "aviso"


def test_vigilante_sin_datos_es_aviso():
    t = {"cpu": None, "gpu": None, "discos": {}, "reciente": False}
    assert ids(analisis.analizar(datos(temperaturas=t), EXTRA, U))["vigilante"]["nivel"] == "aviso"


def test_disco_con_mala_salud_es_grave():
    d = datos(salud_discos=[{"nombre": "WDC", "salud": "Warning"}])
    assert any(a["nivel"] == "grave" and "WDC" in a["texto"] for a in analisis.analizar(d, EXTRA, U))


def test_ram_alta_es_aviso():
    assert ids(analisis.analizar(datos(ram_uso=93), EXTRA, U))["ram"]["nivel"] == "aviso"


def test_orden_grave_antes_que_aviso():
    d = datos(dias_encendido=9, discos=[{"letra": "C", "total_gb": 255, "libre_gb": 20, "pct_libre": 8}])
    niveles = [a["nivel"] for a in analisis.analizar(d, EXTRA, U)]
    assert niveles == sorted(niveles, key=["grave", "aviso", "ok"].index)
