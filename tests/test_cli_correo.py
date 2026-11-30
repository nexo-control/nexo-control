import nexo_cli


class CuentaFalsa:
    consultas = []

    def __init__(self, *a):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def buscar(self, consulta, n):
        CuentaFalsa.consultas.append((consulta, n))
        return []


def test_buscar_no_mete_el_numero_de_n_en_la_consulta(monkeypatch):
    monkeypatch.setattr(nexo_cli.correo, "cargar_cuentas", lambda: {"yo@ejemplo.com": "x"})
    monkeypatch.setattr(nexo_cli.correo, "Cuenta", CuentaFalsa)
    CuentaFalsa.consultas.clear()
    nexo_cli._correo(["buscar", "newer_than:5d", "from:groq", "--n", "300", "--cuenta", "yo@ejemplo.com"])
    assert CuentaFalsa.consultas == [("newer_than:5d from:groq", 300)]
