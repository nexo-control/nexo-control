from nexo import push


def test_claves_se_crean_una_vez_y_se_reutilizan(tmp_path):
    ruta = tmp_path / "push.pem"
    a = push.clave_publica(ruta)
    assert ruta.exists() and len(a) == 87 and "=" not in a  # punto P-256 sin comprimir en base64url
    assert push.clave_publica(ruta) == a


def test_suscripciones_sin_repetir_y_se_pueden_quitar(tmp_path):
    s = push.Suscripciones(tmp_path / "sus.json")
    sub = {"endpoint": "https://fcm.googleapis.com/x", "keys": {"p256dh": "a", "auth": "b"}}
    s.anadir(sub)
    s.anadir(dict(sub))
    assert s.lista() == [sub]
    s.quitar(sub["endpoint"])
    assert s.lista() == []


def test_suscripcion_invalida_no_se_guarda(tmp_path):
    s = push.Suscripciones(tmp_path / "sus.json")
    assert s.anadir({"endpoint": "http://malo"}) is False
    assert s.anadir({"endpoint": "https://x", "keys": {}}) is False
    assert s.lista() == []


def test_enviar_quita_las_suscripciones_caducadas(tmp_path, monkeypatch):
    s = push.Suscripciones(tmp_path / "sus.json")
    viva = {"endpoint": "https://a", "keys": {"p256dh": "a", "auth": "b"}}
    muerta = {"endpoint": "https://b", "keys": {"p256dh": "a", "auth": "b"}}
    s.anadir(viva); s.anadir(muerta)
    enviados = []

    class Resp:
        status_code = 410

    def falso(subscription_info, data, **kw):
        enviados.append(subscription_info["endpoint"])
        if subscription_info["endpoint"] == "https://b":
            raise push.WebPushException("Gone", response=Resp())

    monkeypatch.setattr(push, "webpush", falso)
    n = push.avisar(s, tmp_path / "push.pem", "VS Code ha terminado", "Listo")
    assert n == 1 and enviados == ["https://a", "https://b"] and s.lista() == [viva]


def test_contacto_valido_para_apple(monkeypatch):
    # Apple rechaza (403 BadJwtToken) un «sub» con dominio falso como localhost.invalid
    monkeypatch.delenv("NEXO_CONTACTO_PUSH", raising=False)
    c = push.contacto()
    assert c.startswith(("https://", "mailto:")) and "localhost" not in c and ".invalid" not in c


def test_contacto_se_puede_cambiar(monkeypatch):
    monkeypatch.setenv("NEXO_CONTACTO_PUSH", "mailto:yo@ejemplo.com")
    assert push.contacto() == "mailto:yo@ejemplo.com"


def test_avisar_firma_con_el_contacto(monkeypatch, tmp_path):
    usados = []
    monkeypatch.setattr(push, "webpush", lambda **k: usados.append(k["vapid_claims"]["sub"]))
    monkeypatch.setenv("NEXO_CONTACTO_PUSH", "https://ejemplo.com")
    sus = push.Suscripciones(tmp_path / "s.json")
    sus.anadir({"endpoint": "https://web.push.apple.com/x", "keys": {"p256dh": "a", "auth": "b"}})
    assert push.avisar(sus, tmp_path / "k.pem", "t", "x") == 1 and usados == ["https://ejemplo.com"]
