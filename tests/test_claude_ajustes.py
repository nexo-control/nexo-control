import json

import pytest

from nexo import claude_ajustes as ca


def test_orden_de_modelo_y_potencia():
    assert ca.orden("modelo", "opus") == "/model opus"
    assert ca.orden("modelo", "fable") == "/model fable"
    assert ca.orden("potencia", "xhigh") == "/effort xhigh"
    assert ca.orden("potencia", "max") == "/effort max"


@pytest.mark.parametrize("tipo,valor", [("modelo", "gpt"), ("potencia", "turbo"), ("otro", "opus"),
                                        ("modelo", "opus; rm -rf"), ("modelo", "")])
def test_solo_se_aceptan_las_opciones_de_la_lista(tipo, valor):
    with pytest.raises(ValueError):
        ca.orden(tipo, valor)


def test_actuales_lee_modelo_y_potencia_de_ese_modelo(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"model": "opus", "modelSettings": {"claude-opus-5-5": {"effortLevel": "high"}}}),
                 encoding="utf-8")
    assert ca.actuales(f, "claude-opus-5-5") == {"modelo": "opus", "potencia": "high"}


def test_actuales_reconoce_el_modelo_de_la_sesion_aunque_no_haya_ajuste(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"effortLevel": "low"}), encoding="utf-8")
    assert ca.actuales(f, "claude-sonnet-5-5") == {"modelo": "sonnet", "potencia": "low"}


def test_actuales_sin_fichero_ni_sesion(tmp_path):
    assert ca.actuales(tmp_path / "no.json", None) == {"modelo": None, "potencia": None}


def test_opciones_para_la_app():
    o = ca.opciones("es")
    assert [m["valor"] for m in o["modelos"]] == ["opus", "sonnet", "haiku", "fable"]
    assert [p["valor"] for p in o["potencias"]] == ["low", "medium", "high", "xhigh", "max"]
    assert o["potencias"][4]["nombre"] == "Máxima"
