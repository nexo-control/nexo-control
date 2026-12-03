"""Pantalla de licencia del PC: lo que enseña y cómo activa Pro (sin red: pro.activar va simulado)."""
import json

from nexo import __main__ as principal
from nexo import config, pro


def test_estado_sin_pro_con_precio_y_enlace_en_su_idioma():
    cfg = {"idioma": "es", "movil": {"activo": True, "pro": False, "dominio": "x"}, "pro_web": "https://web.ejemplo",
           "pro_precio": {"alta": 20, "mes": 5, "moneda": "USD"}}
    e = principal.licencia_estado(cfg)
    assert e == {"activo": False, "dominio": "", "precio": {"alta": 20, "mes": 5, "moneda": "USD"},
                 "suscribirse": "https://web.ejemplo/es/pro.html"}
    cfg["idioma"] = "en"
    assert principal.licencia_estado(cfg)["suscribirse"] == "https://web.ejemplo/pro.html"


def test_activar_deja_la_memoria_al_dia(monkeypatch, tmp_path):
    ruta = tmp_path / "config.json"
    monkeypatch.setattr(config, "CARPETA", tmp_path)

    def activar(clave, servidor, ruta_config):
        ruta_config.write_text(json.dumps({"movil": {"activo": True, "pro": True, "dominio": "pc3.pro.ejemplo"}}), encoding="utf-8")
        return {"dominio": "pc3.pro.ejemplo", "nota": "Reinicia"}

    monkeypatch.setattr(pro, "activar", activar)
    latidos = []

    class Soporte:
        def latido(self):
            latidos.append(1)

    cfg = {"idioma": "es", "pro_servidor": "https://pro.ejemplo"}
    r = principal.licencia_activar(cfg, "I-ABC", Soporte())
    assert r["dominio"] == "pc3.pro.ejemplo" and r["reiniciar"] is True
    assert cfg["licencia"] == "I-ABC" and latidos == [1]
    assert principal.licencia_estado(cfg)["activo"] is True and ruta.exists()


def test_activar_con_clave_mala_devuelve_el_error(monkeypatch):
    def activar(*a, **k):
        raise pro.ErrorPro("Esa clave no está pagada")

    monkeypatch.setattr(pro, "activar", activar)
    assert principal.licencia_activar({}, "I-MALA") == {"error": "Esa clave no está pagada"}


def test_datos_anonimos_se_leen_del_instalador_y_se_cambian_en_config(tmp_path):
    (tmp_path / "privacidad.json").write_text('{"datos_anonimos": false}', encoding="utf-8")
    cfg = config.cargar(tmp_path / "config.json")
    assert cfg["datos_anonimos"] is False
    assert principal.datos_anonimos(cfg, True, ruta=tmp_path / "config.json") is True
    assert json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))["datos_anonimos"] is True
    assert config.cargar(tmp_path / "config.json")["datos_anonimos"] is True  # config.json manda sobre el instalador
    assert principal.datos_anonimos(cfg) is True
