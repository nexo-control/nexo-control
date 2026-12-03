"""Panel del dueño: instalaciones que avisan (latido), su licencia, errores que mandan solas y reportes del servicio técnico."""
import pytest

from pro import instalaciones as ins

ID1, ID2, ID3 = "a" * 32, "b" * 32, "c" * 32
DIA = 86400


class Reloj:
    def __init__(self, t=1_800_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


class Cobros:
    def __init__(self, estado="active"):
        self.estado, self.preguntas = estado, 0

    def validar(self, clave, instancia):
        self.preguntas += 1
        if self.estado == "caido":
            raise OSError("PayPal no contesta")
        return self.estado


@pytest.fixture
def reloj():
    return Reloj()


@pytest.fixture
def alm(tmp_path, reloj):
    return ins.Instalaciones(tmp_path / "i.sqlite", reloj=reloj)


def latir(alm, id_=ID1, clave="", cobros=None, **extra):
    datos = {"instalacion": id_, "clave": clave, "version": "1.0.0", "so": "Windows 11", "idioma": "es", **extra}
    return alm.latido(datos, cobros or Cobros())


def test_latido_registra_la_instalacion_y_sin_clave_no_hay_licencia(alm):
    assert latir(alm)["licencia"] == "none"
    e = alm.estadisticas()
    assert e["total"] == 1 and e["conectadas"] == 1 and e["sin_licencia"] == 1


def test_latido_rechaza_identificadores_raros(alm):
    for malo in ("", "corto", "Z" * 32, "a" * 31, "a" * 32 + "'; DROP"):
        with pytest.raises(ValueError):
            latir(alm, id_=malo)


def test_datos_largos_o_raros_se_recortan(alm):
    latir(alm, so="x" * 500, idioma="es-ES-largo", version="no-es-version")
    fila = alm.lista()[0]
    assert len(fila["so"]) <= 60 and len(fila["idioma"]) <= 8 and fila["version"] == "?"


def test_licencia_se_pregunta_a_cobros_y_se_guarda_una_hora(alm, reloj):
    c = Cobros("active")
    assert latir(alm, clave="I-ABC123456", cobros=c)["licencia"] == "active"
    latir(alm, clave="I-ABC123456", cobros=c)
    assert c.preguntas == 1  # la segunda vez, de lo guardado
    reloj.t += 3700
    latir(alm, clave="I-ABC123456", cobros=c)
    assert c.preguntas == 2
    reloj.t += 300
    latir(alm, clave="I-ABC123456", cobros=c)
    assert c.preguntas == 2  # y otra vez guardado una hora


def test_si_cobros_no_contesta_se_queda_lo_de_antes(alm, reloj):
    latir(alm, clave="I-ABC123456", cobros=Cobros("active"))
    reloj.t += 4000
    assert latir(alm, clave="I-ABC123456", cobros=Cobros("caido"))["licencia"] == "active"


def test_una_licencia_vale_para_tres_ordenadores(alm):
    c = Cobros("active")
    for i in "abc":
        assert latir(alm, id_=i * 32, clave="I-ABC123456", cobros=c)["licencia"] == "active"
    assert latir(alm, id_="d" * 32, clave="I-ABC123456", cobros=c)["licencia"] == "limite"


def test_conectadas_son_las_que_han_avisado_hace_poco(alm, reloj):
    latir(alm, ID1)
    reloj.t += 20 * 60
    latir(alm, ID2)
    e = alm.estadisticas()
    assert e["total"] == 2 and e["conectadas"] == 1  # la primera hace 20 min: ya no
    assert [x["conectada"] for x in alm.lista()] == [True, False]  # primero la más reciente


def test_estadisticas_cuentan_versiones_idiomas_altas_y_dinero(alm, reloj):
    c = Cobros("active")
    latir(alm, ID1, clave="I-ABC123456", cobros=c, idioma="en", version="1.0.0")
    latir(alm, ID2, clave="I-XYZ987654", cobros=c, idioma="es", version="1.1.0")
    latir(alm, ID3, idioma="es", version="1.1.0")
    e = alm.estadisticas(precio_alta=20, precio_mes=5)
    assert e["versiones"] == {"1.1.0": 2, "1.0.0": 1}
    assert e["idiomas"] == {"es": 2, "en": 1}
    assert e["pagando"] == 2 and e["ingreso_mes"] == 10 and e["ingreso_altas"] == 40
    assert e["altas_por_dia"][-1] == 3 and len(e["altas_por_dia"]) == 30


def test_bajas_son_licencias_que_estaban_pagadas_y_ya_no(alm, reloj):
    latir(alm, ID1, clave="I-ABC123456", cobros=Cobros("active"))
    reloj.t += 2 * 3600
    latir(alm, ID1, clave="I-ABC123456", cobros=Cobros("expired"))
    e = alm.estadisticas()
    assert e["pagando"] == 0 and e["bajas"] == 1


def test_usos_se_suman(alm):
    latir(alm, usos={"voz": 3, "vscode": 2, "raro": 99, "ia": -5})
    latir(alm, usos={"voz": 1})
    assert alm.estadisticas()["usos"] == {"voz": 4, "vscode": 2}


def test_activos_por_dia(alm, reloj):
    latir(alm, ID1)
    reloj.t += DIA
    latir(alm, ID1)
    latir(alm, ID2)
    assert alm.estadisticas()["activos_por_dia"][-2:] == [1, 2]


# --- errores ------------------------------------------------------------------------------------------------------

def test_errores_iguales_se_juntan_y_cuentan(alm):
    latir(alm)
    alm.error({"instalacion": ID1, "version": "1.0.0", "texto": "Traceback\nValueError: x"})
    alm.error({"instalacion": ID1, "version": "1.0.0", "texto": "Traceback\nValueError: x"})
    alm.error({"instalacion": ID1, "version": "1.0.0", "texto": "otro fallo"})
    err = alm.errores()
    assert len(err) == 2 and {e["veces"] for e in err} == {2, 1}
    assert alm.estadisticas()["errores_nuevos"] == 2


def test_error_de_instalacion_desconocida_o_vacio_no_entra(alm):
    with pytest.raises(ValueError):
        alm.error({"instalacion": ID1, "version": "1.0.0", "texto": "x"})  # nunca ha avisado
    latir(alm)
    with pytest.raises(ValueError):
        alm.error({"instalacion": ID1, "version": "1.0.0", "texto": "   "})


def test_error_muy_largo_se_recorta_y_se_puede_dar_por_visto(alm):
    latir(alm)
    alm.error({"instalacion": ID1, "version": "1.0.0", "texto": "y" * 50_000})
    e = alm.errores()[0]
    assert len(e["texto"]) <= ins.MAX_ERROR
    alm.error_visto(e["id"])
    assert alm.estadisticas()["errores_nuevos"] == 0


# --- reportes del servicio técnico -------------------------------------------------------------------------------

def _rep(alm, caso=1, id_=ID1, **kw):
    alm.reporte({"instalacion": id_, "caso": caso, "tema": "voz", "tipo": "fallo", "resuelto": False,
                 "resumen": "No le oye el micrófono", "version": "1.0.0", "idioma": "es", **kw})


def test_reportes_por_tema_y_tipo_sin_conversaciones(alm):
    latir(alm, ID1)
    latir(alm, ID2)
    _rep(alm, 1)
    _rep(alm, 2, tema="movil", tipo="pregunta", resuelto=True, resumen="Cómo vincular el móvil")
    _rep(alm, 1, id_=ID2, tipo="queja", resumen="Se queja de que no le entiende")
    r = alm.reportes()
    assert r["total"] == 3 and r["resueltos"] == 1 and r["sin_resolver"] == 2
    assert r["por_tema"]["voz"] == {"total": 2, "resueltos": 0, "quejas": 1, "fallos": 1, "preguntas": 0}
    assert r["por_tipo"] == {"fallo": 1, "queja": 1, "pregunta": 1}
    assert {c["resumen"] for c in r["casos"]} >= {"Cómo vincular el móvil"} and "texto" not in r["casos"][0]
    assert alm.estadisticas()["casos_sin_resolver"] == 2


def test_el_mismo_caso_se_actualiza_no_se_duplica(alm):
    latir(alm)
    _rep(alm, 1)
    _rep(alm, 1, resuelto=True, resumen="Micrófono arreglado al elegirlo en Windows")
    r = alm.reportes()
    assert r["total"] == 1 and r["casos"][0]["resuelto"] and r["casos"][0]["resumen"].startswith("Micrófono")


def test_reporte_no_admite_desconocidos_ni_vacios_y_limpia_temas(alm):
    with pytest.raises(ValueError):
        _rep(alm)  # nunca ha avisado
    latir(alm)
    for malo in ({"resumen": "  "}, {"caso": 0}, {"caso": "1"}, {"caso": True}):
        with pytest.raises(ValueError):
            _rep(alm, **malo)
    _rep(alm, 5, tema="inventado", tipo="raro", resumen="x" * 900)
    c = alm.reportes()["casos"][0]
    assert c["tema"] == "otro" and c["tipo"] == "otro" and len(c["resumen"]) == ins.MAX_RESUMEN


def test_reportes_viejos_no_cuentan(alm, reloj):
    latir(alm)
    _rep(alm, 1)
    reloj.t += 40 * DIA
    assert alm.reportes(dias=30)["total"] == 0 and alm.reportes(dias=60)["total"] == 1


def test_claves_desconocidas_no_disparan_consultas_sin_fin(alm):
    """Latidos con claves inventadas: la plataforma de cobros se consulta pocas veces por minuto."""
    cobros = Cobros()
    for n in range(ins.CONSULTAS_NUEVAS + 5):
        latir(alm, id_=f"{n:032x}", clave=f"I-FALSA{n:06d}", cobros=cobros)
    assert cobros.preguntas == ins.CONSULTAS_NUEVAS
