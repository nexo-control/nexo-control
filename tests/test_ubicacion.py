"""El tiempo sale de donde está el ordenador (ubicación de Windows), no de una ciudad fija."""
import json

from nexo import ubicacion


def test_con_ubicacion_de_windows_pone_esa_ciudad(tmp_path):
    cfg = {"ciudad": {"nombre": "Natal", "lat": -5.79, "lon": -35.2}, "idioma": "es"}
    pedidos = []

    def nombre(lat, lon, idioma):
        pedidos.append((lat, lon, idioma))
        return "Recife"
    u = ubicacion.Ubicacion(cfg, tmp_path, posicion=lambda: (-8.0476, -34.877), nombre=nombre)
    assert u.actualizar() is True
    assert cfg["ciudad"] == {"nombre": "Recife", "lat": -8.05, "lon": -34.88}
    assert pedidos == [(-8.05, -34.88, "es")]  # a OpenStreetMap solo va la posición redondeada (~1 km)
    assert json.loads((tmp_path / "ubicacion.json").read_text(encoding="utf-8"))["nombre"] == "Recife"


def test_sin_ubicacion_se_queda_la_ciudad_elegida(tmp_path):
    cfg = {"ciudad": {"nombre": "Natal", "lat": -5.79, "lon": -35.2}, "idioma": "es"}
    u = ubicacion.Ubicacion(cfg, tmp_path, posicion=lambda: None, nombre=lambda *a: "x")
    assert u.actualizar() is False
    assert cfg["ciudad"]["nombre"] == "Natal"


def test_si_no_se_ha_movido_no_vuelve_a_pedir_el_nombre(tmp_path):
    cfg = {"ciudad": {}, "idioma": "pt"}
    veces = []
    u = ubicacion.Ubicacion(cfg, tmp_path, posicion=lambda: (-8.0476, -34.877),
                            nombre=lambda *a: veces.append(1) or "Recife")
    u.actualizar()
    u.actualizar()
    assert len(veces) == 1 and cfg["ciudad"]["nombre"] == "Recife"


def test_al_arrancar_usa_la_ultima_conocida(tmp_path):
    (tmp_path / "ubicacion.json").write_text(json.dumps({"nombre": "Recife", "lat": -8.05, "lon": -34.88}), encoding="utf-8")
    cfg = {"ciudad": {"nombre": "Natal", "lat": -5.79, "lon": -35.2}, "idioma": "es"}
    ubicacion.Ubicacion(cfg, tmp_path, posicion=lambda: None, nombre=lambda *a: "x")
    assert cfg["ciudad"]["nombre"] == "Recife"


def test_se_puede_apagar(tmp_path):
    cfg = {"ciudad": {"nombre": "Natal", "lat": -5.79, "lon": -35.2}, "ciudad_auto": False, "idioma": "es"}
    u = ubicacion.Ubicacion(cfg, tmp_path, posicion=lambda: (-8.0, -34.9), nombre=lambda *a: "Recife")
    assert u.actualizar() is False and cfg["ciudad"]["nombre"] == "Natal"


def test_sin_nombre_pone_la_posicion_igual(tmp_path):
    cfg = {"ciudad": {}, "idioma": "es"}
    u = ubicacion.Ubicacion(cfg, tmp_path, posicion=lambda: (-8.0476, -34.877), nombre=lambda *a: "")
    assert u.actualizar() is True
    assert cfg["ciudad"]["lat"] == -8.05 and cfg["ciudad"]["nombre"] == ""
