"""Lo que cada programa instalado manda al servidor del dueño: latido (versión, licencia, uso), errores y reportes."""
import json
import logging
import re

from nexo import soporte, version


class Servidor:
    """Hace de servidor del dueño: guarda lo pedido y contesta lo que se le diga."""

    def __init__(self, respuesta=None, fallo=None):
        self.pedidas, self.respuesta, self.fallo = [], respuesta or {}, fallo

    def __call__(self, metodo, url, datos=None):
        self.pedidas.append((metodo, url, datos))
        if self.fallo:
            raise self.fallo
        return self.respuesta


def _soporte(tmp_path, srv, **cfg):
    return soporte.Soporte({"pro_servidor": "https://pro.ejemplo.com/", "idioma": "es", "licencia": "I-ABC123456", **cfg},
                           tmp_path, pedir=srv)


def test_numero_de_instalacion_se_crea_una_vez_y_no_lleva_datos_personales(tmp_path):
    a = soporte.id_instalacion(tmp_path)
    assert re.fullmatch(r"[a-f0-9]{32}", a) and soporte.id_instalacion(tmp_path) == a


def test_latido_manda_version_licencia_y_uso_y_luego_pone_el_uso_a_cero(tmp_path):
    srv = Servidor({"licencia": "active"})
    s = _soporte(tmp_path, srv)
    s.contar("voz"); s.contar("voz"); s.contar("vscode")
    r = s.latido()
    metodo, url, d = srv.pedidas[0]
    assert (metodo, url) == ("POST", "https://pro.ejemplo.com/latido")
    assert d["instalacion"] == s.id and d["version"] == version.VERSION and d["clave"] == "I-ABC123456"
    assert d["idioma"] == "es" and d["usos"] == {"voz": 2, "vscode": 1} and d["so"]
    assert r["licencia"] == "active"
    s.latido()
    assert srv.pedidas[1][2]["usos"] == {}


def test_sin_internet_el_uso_no_se_pierde(tmp_path):
    srv = Servidor(fallo=OSError("sin red"))
    s = _soporte(tmp_path, srv)
    s.contar("ia")
    assert s.latido() == {}
    srv.fallo = None
    s.latido()
    assert srv.pedidas[-1][2]["usos"] == {"ia": 1}


def test_licencia_valida_y_siete_dias_de_gracia_sin_internet(tmp_path):
    reloj = [1000.0]
    s = soporte.Soporte({"pro_servidor": "https://x", "licencia": "I-ABC123456"}, tmp_path,
                        pedir=Servidor({"licencia": "active"}), reloj=lambda: reloj[0])
    assert s.licencia() == "sin_comprobar"
    s.latido()
    assert s.licencia() == "active"
    reloj[0] += 6 * 86400
    assert s.licencia() == "active"
    reloj[0] += 2 * 86400
    assert s.licencia() == "sin_comprobar"  # más de 7 días sin poder preguntar


def test_lo_ultimo_que_dijo_el_servidor_se_recuerda_al_reiniciar(tmp_path):
    _soporte(tmp_path, Servidor({"licencia": "expired"})).latido()
    assert _soporte(tmp_path, Servidor()).licencia() == "expired"


def test_sin_servidor_configurado_no_manda_nada(tmp_path):
    srv = Servidor()
    s = soporte.Soporte({"pro_servidor": ""}, tmp_path, pedir=srv)
    assert s.latido() == {} and srv.pedidas == []


def test_error_se_manda_sin_rutas_ni_nombre_del_usuario(tmp_path, monkeypatch):
    monkeypatch.setattr(soporte.Path, "home", lambda: soporte.Path(r"C:\Users\Maria Lopez"))
    monkeypatch.setenv("USERNAME", "Maria Lopez")
    srv = Servidor()
    s = _soporte(tmp_path, srv)
    s.error('Traceback\n  File "C:\\Users\\Maria Lopez\\NexoControl\\nexo\\voz.py", line 3\nOSError: Maria Lopez sin micro')
    _, url, d = srv.pedidas[0]
    assert url.endswith("/error") and "Maria" not in d["texto"] and "Lopez" not in d["texto"]
    assert "voz.py" in d["texto"] and d["version"] == version.VERSION


def test_el_mismo_error_solo_una_vez_y_como_mucho_veinte_al_dia(tmp_path):
    srv = Servidor()
    s = _soporte(tmp_path, srv)
    for _ in range(3):
        s.error("fallo igual")
    for i in range(40):
        s.error(f"fallo {i}")
    assert len(srv.pedidas) == soporte.MAX_ERRORES_DIA


def test_manejador_de_registro_manda_los_errores_con_traza(tmp_path):
    srv = Servidor()
    s = _soporte(tmp_path, srv)
    log = logging.getLogger("prueba-soporte")
    h = soporte.ManejadorErrores(s, en_hilo=False)
    log.addHandler(h)
    try:
        log.info("esto no")
        try:
            1 / 0
        except ZeroDivisionError:
            log.exception("Falló la cuenta")
    finally:
        log.removeHandler(h)
    assert len(srv.pedidas) == 1 and "ZeroDivisionError" in srv.pedidas[0][2]["texto"]


def test_reporte_del_servicio_tecnico_y_reintento_sin_internet(tmp_path):
    srv = Servidor(fallo=OSError("sin red"))
    s = _soporte(tmp_path, srv)
    caso = {"caso": 1, "tema": "voz", "tipo": "fallo", "resuelto": False, "resumen": "No le oye"}
    s.reportar(caso)
    s.reportar({**caso, "resuelto": True})  # el mismo caso: solo queda el último
    assert len(s.pendientes) == 1
    srv.fallo = None
    s.latido()  # con el siguiente latido sale lo pendiente
    enviados = [d for m, u, d in srv.pedidas if u.endswith("/reporte")]
    assert enviados[-1] == {"instalacion": s.id, "version": version.VERSION, "idioma": "es", **caso, "resuelto": True}
    assert s.pendientes == []


def test_estado_guardado_es_json_legible(tmp_path):
    _soporte(tmp_path, Servidor({"licencia": "active"})).latido()
    d = json.loads((tmp_path / "soporte.json").read_text(encoding="utf-8"))
    assert d["licencia"] == "active" and d["momento"] > 0


def test_sin_datos_anonimos_y_sin_pro_no_sale_nada(tmp_path):
    srv = Servidor({"licencia": "active"})
    s = _soporte(tmp_path, srv, licencia="", datos_anonimos=False)
    s.contar("voz")
    assert s.latido() == {}
    s.error("algo falló")
    s.reportar({"caso": "c1", "tema": "voz", "tipo": "duda", "resuelto": True, "resumen": "x"})
    assert srv.pedidas == []


def test_sin_datos_anonimos_con_pro_solo_lo_justo_para_la_licencia(tmp_path):
    srv = Servidor({"licencia": "active"})
    s = _soporte(tmp_path, srv, datos_anonimos=False)
    s.contar("voz")
    s.latido()
    s.error("algo falló")
    assert len(srv.pedidas) == 1
    _, url, d = srv.pedidas[0]
    assert url.endswith("/latido") and set(d) == {"instalacion", "clave", "version"}
    assert s.licencia() == "active"
