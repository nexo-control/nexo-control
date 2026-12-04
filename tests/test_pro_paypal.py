"""Plan Pro cobrado con PayPal: la clave de licencia es el número de suscripción de PayPal (I-…)."""
import io
import json
import urllib.error
from datetime import datetime, timedelta, timezone

import pytest

from pro import licencias as lic, paypal

PUB = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGq0xRZmW1bVtE7m0yDk7sJbF2c0nT0b4q9mJ1o3dXyZ pc-casa"
PUB2 = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIB8bQ1x0e3hO7d1Yy3f9n2Kq0m5Vt8Wc4Rz6Jp2Ls9Xa portatil"
PUB3 = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIC9cR2y1f4iP8e2Zz4g0o3Lr1n6Wu9Xd5Sa7Kq3Mt0Yb salon"
PUB4 = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAID0dS3z2g5jQ9f3Aa5h1p4Ms2o7Xv0Ye6Tb8Lr4Nu1Zc tele"


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _hace(dias):
    return (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _falso(monkeypatch, suscripciones, codigo_token=200):
    pedidas = []

    def abrir(req, timeout=None):
        pedidas.append(req)
        if req.full_url.endswith("/v1/oauth2/token"):
            if codigo_token != 200:
                raise urllib.error.HTTPError(req.full_url, codigo_token, "x", {}, io.BytesIO(b"{}"))
            return Resp(json.dumps({"access_token": "tok-1", "expires_in": 3600}).encode())
        sid = req.full_url.rsplit("/", 1)[-1]
        if sid not in suscripciones:
            raise urllib.error.HTTPError(req.full_url, 404, "x", {}, io.BytesIO(b"{}"))
        return Resp(json.dumps(suscripciones[sid]).encode())

    monkeypatch.setattr(paypal.urllib.request, "urlopen", abrir)
    return pedidas


def _pp(**k):
    return paypal.PayPal("cliente", "secreto", plan="P-PLAN", api="https://api-m.sandbox.paypal.com", **k)


def test_suscripcion_activa_del_plan_vale(monkeypatch):
    pedidas = _falso(monkeypatch, {"I-ABC123": {"status": "ACTIVE", "plan_id": "P-PLAN"}})
    p = _pp()
    assert p.activar("I-ABC123", "PC") == {"estado": "active", "instancia": ""}
    assert pedidas[0].full_url == "https://api-m.sandbox.paypal.com/v1/oauth2/token"
    assert pedidas[0].get_header("Authorization").startswith("Basic ")
    assert pedidas[1].full_url == "https://api-m.sandbox.paypal.com/v1/billing/subscriptions/I-ABC123"
    assert pedidas[1].get_header("Authorization") == "Bearer tok-1"


def test_el_permiso_de_paypal_se_reutiliza(monkeypatch):
    pedidas = _falso(monkeypatch, {"I-ABC123": {"status": "ACTIVE", "plan_id": "P-PLAN"}})
    p = _pp()
    p.validar("I-ABC123", "")
    p.validar("I-ABC123", "")
    assert sum(r.full_url.endswith("/oauth2/token") for r in pedidas) == 1


def test_claves_que_no_valen(monkeypatch):
    _falso(monkeypatch, {"I-OTROPLAN": {"status": "ACTIVE", "plan_id": "P-OTRO"},
                         "I-SINPAGAR": {"status": "APPROVAL_PENDING", "plan_id": "P-PLAN"}})
    p = _pp()
    for clave in ["I-NOEXISTE", "I-OTROPLAN", "I-SINPAGAR", "hola", "I-../../x"]:
        with pytest.raises(lic.ClaveNoValida):
            p.activar(clave, "PC")


def test_cancelada_vale_hasta_que_acaba_el_mes_pagado(monkeypatch):
    _falso(monkeypatch, {
        "I-RECIEN": {"status": "CANCELLED", "plan_id": "P-PLAN", "billing_info": {"last_payment": {"time": _hace(10)}}},
        "I-VIEJA": {"status": "CANCELLED", "plan_id": "P-PLAN", "billing_info": {"last_payment": {"time": _hace(40)}}},
        "I-PARADA": {"status": "SUSPENDED", "plan_id": "P-PLAN"},
    })
    p = _pp()
    assert p.validar("I-RECIEN", "") == "active"
    assert p.validar("I-VIEJA", "") == "expired"
    assert p.validar("I-PARADA", "") == "expired"
    assert p.validar("I-NOEXISTE", "") == "expired"


def test_paypal_caido_no_corta_a_nadie(monkeypatch):
    _falso(monkeypatch, {}, codigo_token=503)
    with pytest.raises(OSError):
        _pp().validar("I-ABC123", "")


def test_sin_credenciales_no_arranca():
    with pytest.raises(RuntimeError):
        paypal.PayPal("", "", plan="P-PLAN")


def test_tres_ordenadores_por_clave_como_mucho(tmp_path):
    class Cobros:
        def activar(self, clave, nombre):
            return {"estado": "active", "instancia": ""}

        def validar(self, clave, instancia):
            return "active"

    a = lic.Almacen(tmp_path / "pro.sqlite", base="r.ejemplo.com", limite_por_clave=3)
    for k in (PUB, PUB2, PUB3):
        a.activar("I-ABC123", "PC", k, Cobros())
    with pytest.raises(lic.ClaveNoValida, match="3"):
        a.activar("I-ABC123", "Tele", PUB4, Cobros())
    a.activar("I-ABC123", "PC", PUB, Cobros())  # repetir uno que ya está sí vale


def test_el_plan_lleva_cuota_de_alta_y_cuota_mensual(monkeypatch):
    enviados = []

    def abrir(req, timeout=None):
        if req.full_url.endswith("/v1/oauth2/token"):
            return Resp(json.dumps({"access_token": "t", "expires_in": 3600}).encode())
        enviados.append((req.full_url, json.loads(req.data)))
        return Resp(json.dumps({"id": "PROD-1" if "products" in req.full_url else "P-NUEVO"}).encode())

    monkeypatch.setattr(paypal.urllib.request, "urlopen", abrir)
    assert _pp().crear_plan(precio="9", alta="9") == "P-NUEVO"
    plan = enviados[-1][1]
    assert plan["payment_preferences"]["setup_fee"] == {"value": "9", "currency_code": "EUR"}
    assert plan["billing_cycles"][0]["pricing_scheme"]["fixed_price"] == {"value": "9", "currency_code": "EUR"}
    assert plan["billing_cycles"][0]["frequency"]["interval_unit"] == "MONTH"


def test_vale_cualquiera_de_los_planes_de_la_lista(monkeypatch):
    _falso(monkeypatch, {"I-OFERTA1": {"status": "ACTIVE", "plan_id": "P-OFERTA"},
                         "I-NORMAL1": {"status": "ACTIVE", "plan_id": "P-NORMAL"},
                         "I-OTRO123": {"status": "ACTIVE", "plan_id": "P-OTRO"}})
    p = paypal.PayPal("cliente", "secreto", plan="P-OFERTA, P-NORMAL", api="https://api-m.sandbox.paypal.com")
    assert p.validar("I-OFERTA1", "") == "active"
    assert p.validar("I-NORMAL1", "") == "active"
    assert p.validar("I-OTRO123", "") == "expired"


def _cancelada(dias, prueba, normales):
    return {"status": "CANCELLED", "plan_id": "P-PLAN", "billing_info": {
        "last_payment": {"time": _hace(dias)},
        "cycle_executions": [{"tenure_type": "TRIAL", "cycles_completed": prueba},
                             {"tenure_type": "REGULAR", "cycles_completed": normales}]}}


def test_cancelada_en_la_oferta_conserva_los_tres_meses_pagados(monkeypatch):
    _falso(monkeypatch, {"I-OFE0060": _cancelada(60, 1, 0), "I-OFE0100": _cancelada(100, 1, 0),
                         "I-NOR0040": _cancelada(40, 1, 2)})
    p = _pp()
    assert p.validar("I-OFE0060", "") == "active"     # pagó 3 meses hace 60 días
    assert p.validar("I-OFE0100", "") == "expired"    # ya pasaron los 3 meses
    assert p.validar("I-NOR0040", "") == "expired"    # el último pago fue un mes normal


def test_crear_plan_de_oferta(monkeypatch):
    enviados = []

    def abrir(req, timeout=None):
        if req.full_url.endswith("/v1/oauth2/token"):
            return Resp(json.dumps({"access_token": "t", "expires_in": 3600}).encode())
        enviados.append(json.loads(req.data))
        return Resp(json.dumps({"id": "P-NUEVO"}).encode())

    monkeypatch.setattr(paypal.urllib.request, "urlopen", abrir)
    assert _pp().crear_plan_oferta("PROD-1") == "P-NUEVO"
    plan = enviados[0]
    assert plan["product_id"] == "PROD-1" and "setup_fee" not in plan["payment_preferences"]
    prueba, normal = plan["billing_cycles"]
    assert prueba["tenure_type"] == "TRIAL" and prueba["total_cycles"] == 1
    assert prueba["frequency"] == {"interval_unit": "MONTH", "interval_count": 3}
    assert prueba["pricing_scheme"]["fixed_price"] == {"value": "20", "currency_code": "USD"}
    assert normal["tenure_type"] == "REGULAR" and normal["total_cycles"] == 0 and normal["sequence"] == 2
    assert normal["pricing_scheme"]["fixed_price"] == {"value": "5", "currency_code": "USD"}
