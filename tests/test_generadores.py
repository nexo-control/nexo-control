import pytest

from nexo import generadores as g


class Falso(g.Proveedor):
    def __init__(self, nombre, calidad, coste, saldo=None, configurado=True, falla_saldo=False, reserva=False):
        self.nombre, self.etiqueta = nombre, nombre
        self.modelos = [g.Modelo(f"{nombre}-m", f"{nombre} modelo", calidad, coste, extra={"reserva": reserva})]
        self._saldo, self._conf, self._falla = saldo, configurado, falla_saldo
        self.generados = []

    def configurado(self):
        return self._conf

    def saldo(self):
        return self._saldo

    def generar(self, modelo, peticion):
        if self._falla:
            raise g.SinSaldo(self.nombre)
        self.generados.append(peticion.prompt)
        return f"https://x/{self.nombre}.mp4"


def test_elige_la_mejor_calidad_con_creditos():
    a, b, c = Falso("a", 90, 50, saldo=10), Falso("b", 80, 20, saldo=100), Falso("c", 95, 10, configurado=False)
    plan = g.planear(g.Peticion("un plato"), [a, b, c])
    assert [(p.nombre, m.id) for p, m in plan] == [("b", "b-m")]  # a no tiene saldo, c no está configurado


def test_saldo_desconocido_cuenta_como_posible_y_ordena_por_calidad():
    a, b = Falso("a", 70, 10, saldo=None), Falso("b", 90, 10, saldo=None)
    assert [p.nombre for p, _ in g.planear(g.Peticion("x"), [a, b])] == ["b", "a"]


def test_si_uno_se_queda_sin_saldo_salta_al_siguiente():
    a, b = Falso("a", 90, 10, falla_saldo=True), Falso("b", 80, 10)
    r = g.generar(g.Peticion("un plato"), [a, b], confirmado=True)
    assert r["servicio"] == "b" and r["url"] == "https://x/b.mp4" and r["saltados"] == ["a"]


def test_sin_confirmar_no_gasta_y_dice_el_coste():
    a = Falso("a", 90, 30)
    r = g.generar(g.Peticion("x"), [a], confirmado=False)
    assert r["confirmar"] is True and r["servicio"] == "a" and r["coste"] == 30 and a.generados == []


def test_sin_ningun_servicio_lo_dice():
    r = g.generar(g.Peticion("x"), [Falso("a", 90, 10, configurado=False)], confirmado=True)
    assert "ningún servicio" in r["error"]


def test_coste_por_segundos():
    m = g.Modelo("k", "Kling", 85, 15.1, por_segundo=True)
    assert m.coste(5) == pytest.approx(75.5)


def test_claves_del_fichero_sin_enseñarlas(tmp_path):
    f = tmp_path / "apis.env"
    f.write_text("# comentario\nKIE_API_KEY = abc123\nFAL_KEY=\n", encoding="utf-8")
    claves = g.cargar_claves(f)
    assert claves == {"KIE_API_KEY": "abc123"}
    assert "abc123" not in repr(g.Kie(claves)) and "abc123" not in str(g.servicios_estado([g.Kie(claves)]))


def test_nombre_del_video_con_la_ia_y_el_modelo():
    from datetime import datetime
    n = g.nombre_fichero("kie", "Veo 3.1 Quality 1080p", datetime(2026, 11, 28, 22, 15, 7))
    assert n == "2026-11-28_22-15-07_kie_veo-3.1-quality-1080p.mp4"


def test_registro_de_videos_para_comparar(tmp_path):
    r = tmp_path / "registro.csv"
    g.apuntar(r, {"servicio": "runway", "modelo": "Runway Gen-4 Turbo", "coste": 25, "fichero": "a.mp4"}, "un plato; con sal")
    g.apuntar(r, {"servicio": "kie", "modelo": "Veo 3.1 Lite 720p", "coste": 30, "fichero": "b.mp4"}, "otro")
    lineas = r.read_text(encoding="utf-8-sig").splitlines()
    assert lineas[0].startswith("fecha;servicio;modelo;coste;fichero;prompt") and len(lineas) == 3
    assert "runway;Runway Gen-4 Turbo;25;a.mp4" in lineas[1]


def test_primero_el_mas_barato():
    caro, barato = Falso("caro", 95, 30), Falso("barato", 85, 10)
    assert [p.nombre for p, _ in g.planear(g.Peticion("x"), [caro, barato])] == ["barato", "caro"]


def test_las_reservas_van_al_final_aunque_sean_baratas():
    normal, reserva = Falso("kie", 85, 20), Falso("runway", 70, 5, reserva=True)
    assert [p.nombre for p, _ in g.planear(g.Peticion("x"), [reserva, normal])] == ["kie", "runway"]


def test_orden_real_magi_wan_kling():
    servicios = [g.Higgsfield({"HF_KEY": "a:b"}), g.Kie({"KIE_API_KEY": "k"}), g.Runway({"RUNWAYML_API_SECRET": "r"})]
    for s in servicios:
        s.saldo = lambda: None
    ids = [m.id for _, m in g.planear(g.Peticion("x", duracion=5), servicios)]
    assert ids[:3] == ["magi-2", "wan3_720", "kling4_720"] and ids[-1] == "gen4_turbo"


def test_kie_wan_pide_lo_que_dice_su_documentacion(monkeypatch):
    k = g.Kie({"KIE_API_KEY": "k"})
    pedido = {}

    def http(metodo, url, cuerpo=None, cabeceras=None):
        if metodo == "POST":
            pedido.update(cuerpo)
            return {"code": 200, "data": {"taskId": "t1"}}
        return {"data": {"state": "success", "resultJson": '{"resultUrls": ["https://x/v.mp4"]}'}}
    monkeypatch.setattr(k, "_http", http)
    monkeypatch.setattr(g.time, "sleep", lambda s: None)
    m = next(m for m in k.modelos if m.id == "wan3_720")
    assert k.generar(m, g.Peticion("un plato", imagen="https://x/f.png", duracion=5)) == "https://x/v.mp4"
    assert pedido["model"] == "wan/3-0-video"
    assert pedido["input"]["resolution"] == "720P" and pedido["input"]["duration"] == 5
    assert pedido["input"]["first_frame_url"] == "https://x/f.png"


def test_imagen_nano_banana_sin_confirmar_no_gasta():
    r = g.generar_imagen("un plato", claves={"KIE_API_KEY": "k"}, confirmado=False)
    assert r["confirmar"] is True and r["modelo"] == "Nano Banana 2.1 2K" and r["coste"] == 0.03


def test_imagen_nano_banana_pide_bien(monkeypatch):
    pedido = {}

    def http(self, metodo, url, cuerpo=None, cabeceras=None):
        if metodo == "POST":
            pedido.update(cuerpo)
            return {"code": 200, "data": {"taskId": "t1"}}
        return {"data": {"state": "success", "resultJson": '{"resultUrls": ["https://x/i.png"]}'}}
    monkeypatch.setattr(g.Kie, "_http", http)
    monkeypatch.setattr(g.time, "sleep", lambda s: None)
    r = g.generar_imagen("un plato", formato="4:5", referencias=["https://x/ref.jpg"], claves={"KIE_API_KEY": "k"},
                         confirmado=True)
    assert r["url"] == "https://x/i.png" and r["servicio"] == "kie"
    assert pedido == {"model": "nano-banana-2-1", "input": {"prompt": "un plato", "aspect_ratio": "4:5", "resolution": "2K",
                                                           "output_format": "png", "image_input": ["https://x/ref.jpg"]}}


def test_imagen_sin_clave_lo_dice():
    assert "error" in g.generar_imagen("x", claves={}, confirmado=True)
