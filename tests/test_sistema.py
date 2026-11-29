import json
from datetime import datetime, timedelta

from nexo import config, sistema

EJEMPLO = {
    "hora": "2026-11-27 20:32:14", "modo": "solo_mirar", "cpu": 56, "grafica": 35, "disco_max": 40,
    "sensores": {
        "Intel Core i7-4790 / CPU Package": 56,
        "ST500DM002-1BD142  / Temperature": 34,
        "AMD Radeon RX 580 2048SP / GPU Core": 35,
        "WDC WD10EZEX-08WN4A0 / Temperature": 37,
        "KINGCOMP 256GB / Temperature": 40,
    },
}
HORA = datetime(2026, 11, 27, 20, 32, 14)


def _escribir(tmp_path, datos):
    f = tmp_path / "estado.json"
    # el vigilante escribe con BOM (PowerShell)
    f.write_text(json.dumps(datos), encoding="utf-8-sig")
    return f


def test_temperaturas_recientes(tmp_path):
    t = sistema.leer_temperaturas(_escribir(tmp_path, EJEMPLO), HORA + timedelta(minutes=1))
    assert t["cpu"] == 56 and t["gpu"] == 35
    assert t["discos"] == {"ST500DM002-1BD142": 34, "WDC WD10EZEX-08WN4A0": 37, "KINGCOMP 256GB": 40}
    assert t["reciente"] is True


def test_temperaturas_viejas_no_son_recientes(tmp_path):
    t = sistema.leer_temperaturas(_escribir(tmp_path, EJEMPLO), HORA + timedelta(minutes=10))
    assert t["reciente"] is False
    assert t["cpu"] == 56


def test_fichero_ausente_no_rompe(tmp_path):
    t = sistema.leer_temperaturas(tmp_path / "no.json", HORA)
    assert t == {"cpu": None, "gpu": None, "discos": {}, "reciente": False}


def test_json_roto_no_rompe(tmp_path):
    f = tmp_path / "estado.json"
    f.write_text("{roto", encoding="utf-8")
    assert sistema.leer_temperaturas(f, HORA)["reciente"] is False


def test_tomar_datos_tiene_todas_las_claves(tmp_path):
    cfg = config.cargar(tmp_path / "no.json")
    cfg["vigilante_estado"] = str(tmp_path / "no.json")
    d = sistema.tomar_datos(cfg)
    for clave in ("cpu_uso", "ram_uso", "ram_total_gb", "discos", "red", "dias_encendido",
                  "temperaturas", "salud_discos", "procesos"):
        assert clave in d
    c = [x for x in d["discos"] if x["letra"] == "C"]
    assert c and 0 <= c[0]["pct_libre"] <= 100
    assert set(d["red"]) == {"bajada_kbs", "subida_kbs"}
