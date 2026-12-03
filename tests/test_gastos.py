import json

from nexo import gastos


def test_gastado_suma_solo_las_bajadas_y_no_las_recargas():
    ahora = 1_000_000
    hist = [[ahora - 10 * 86400, 100], [ahora - 5 * 86400, 80], [ahora - 4 * 86400, 200],  # recarga
            [ahora - 1 * 86400, 150]]
    assert gastos.gastado(hist, 7, ahora) == 70     # 20 + 50 (la de hace 10 días queda fuera salvo su bajada)
    assert gastos.gastado(hist, 30, ahora) == 70
    assert gastos.gastado(hist, 2, ahora) == 50
    assert gastos.gastado([], 7, ahora) is None
    assert gastos.gastado([[ahora, 5]], 7, ahora) is None  # con un solo dato no se sabe


def test_apuntar_guarda_como_mucho_una_por_hora_y_cambios(tmp_path):
    f = tmp_path / "g.json"
    gastos.apuntar(f, {"kie": 10.0}, ahora=1000)
    gastos.apuntar(f, {"kie": 10.0}, ahora=1500)     # misma hora y mismo saldo: no
    gastos.apuntar(f, {"kie": 9.0}, ahora=1600)      # cambió: sí
    gastos.apuntar(f, {"kie": 9.0}, ahora=1600 + 3700)  # pasó una hora: sí
    h = json.loads(f.read_text())
    assert [x[1] for x in h["kie"]] == [10.0, 9.0, 9.0]


def test_resumen_con_claves_y_lectores_falsos():
    claves = {"KIE_API_KEY": "x", "ELEVENLABS_API_KEY": "y", "GEMINI_API_KEY": "z"}

    def kie(_):
        return {"saldo": 12.5, "unidad": "creditos"}

    def eleven(_):
        raise gastos.SinPermiso()

    lectores = {"kie": kie, "elevenlabs": eleven}
    r = gastos.leer_todo(claves, lectores=lectores)
    por = {x["id"]: x for x in r}
    assert por["kie"]["estado"] == "medido" and por["kie"]["saldo"] == 12.5
    assert por["elevenlabs"]["estado"] == "sin_permiso"
    assert por["gemini"]["estado"] == "sin_contador"
    assert "openrouter" not in por  # sin clave no sale
    assert r[0]["id"] == "kie"      # lo medido primero


def test_un_servicio_que_falla_no_tumba_a_los_demas():
    def roto(_):
        raise RuntimeError("caído")
    r = gastos.leer_todo({"KIE_API_KEY": "x"}, lectores={"kie": roto})
    assert r[0]["estado"] == "error"


def test_fijos_sin_cifra_salen_sin_dato(tmp_path):
    f = tmp_path / "gastos.json"
    f.write_text(json.dumps({"fijos": [{"nombre": "Servidor", "eur_mes": None}, {"nombre": "Plan", "eur_mes": 20},
                                       {"nombre": "Claude", "importe": 110, "moneda": "brl", "periodo": "mes"},
                                       {"nombre": "Dominio", "importe": 11.17, "moneda": "USD", "periodo": "año"}]}))
    fijos = gastos.fijos(f)
    assert [(x["nombre"], x["importe"], x["moneda"], x["periodo"]) for x in fijos] == [
        ("Servidor", None, "EUR", "mes"), ("Plan", 20.0, "EUR", "mes"), ("Claude", 110.0, "BRL", "mes"),
        ("Dominio", 11.17, "USD", "año")]
    assert gastos.fijos(tmp_path / "no.json") == []


def test_nunca_sale_la_clave_en_el_resultado():
    r = gastos.leer_todo({"KIE_API_KEY": "secreto-123"}, lectores={"kie": lambda k: {"saldo": 1, "unidad": "creditos"}})
    assert "secreto-123" not in json.dumps(r)
