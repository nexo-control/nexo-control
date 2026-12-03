import json
from nexo import config


def test_fichero_parcial_mezcla_con_valores_por_defecto(tmp_path):
    f = tmp_path / "config.json"
    f.write_text(json.dumps({"puerto": 5}), encoding="utf-8")
    cfg = config.cargar(f)
    assert cfg["puerto"] == 5
    assert cfg["palabra"] == config.POR_DEFECTO["palabra"]
    assert cfg["umbrales"]["cpu_grave"] == 80


def test_umbrales_parciales_no_borran_los_demas(tmp_path):
    f = tmp_path / "config.json"
    f.write_text(json.dumps({"umbrales": {"cpu_grave": 85}}), encoding="utf-8")
    cfg = config.cargar(f)
    assert cfg["umbrales"]["cpu_grave"] == 85
    assert cfg["umbrales"]["cpu_aviso"] == 70


def test_sin_fichero_da_los_valores_por_defecto(tmp_path):
    assert config.cargar(tmp_path / "no.json")["puerto"] == 47400


def test_la_carpeta_temporal_de_claude_es_intocable(tmp_path):
    from nexo import limpieza
    from pathlib import Path
    cfg = config.cargar(tmp_path / "no.json")
    ruta = config.LOCAL / "Temp" / "claude" / "x" / "f.txt"
    assert limpieza.es_intocable(ruta, [Path(p) for p in cfg["intocables"]])


def test_config_rota_lo_apunta_en_el_registro(tmp_path, caplog):
    import logging
    f = tmp_path / "config.json"
    f.write_text('{"ruta": "C:\malo"}', encoding="utf-8")
    with caplog.at_level(logging.ERROR):
        cfg = config.cargar(f)
    assert cfg["puerto"] == 47400
    assert "config.json" in caplog.text


def test_el_idioma_elegido_al_instalar_es_el_de_partida(tmp_path):
    (tmp_path / "instalacion.json").write_text('{"idioma": "pt"}', encoding="utf-8")
    assert config.cargar(tmp_path / "config.json")["idioma"] == "pt"  # aún sin config.json: sigue sin estar configurado
    (tmp_path / "config.json").write_text('{"idioma": "es"}', encoding="utf-8")
    assert config.cargar(tmp_path / "config.json")["idioma"] == "es"  # lo que elija después en la configuración manda


def test_idioma_de_instalacion_raro_no_rompe_nada(tmp_path):
    (tmp_path / "instalacion.json").write_text('{"idioma": "xx"}', encoding="utf-8")
    assert config.cargar(tmp_path / "config.json")["idioma"] == "en"
    (tmp_path / "instalacion.json").write_text("no es json", encoding="utf-8")
    assert config.cargar(tmp_path / "config.json")["idioma"] == "en"
