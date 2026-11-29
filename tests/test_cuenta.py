import json
from datetime import datetime, timezone

from nexo import cuenta

CLAUDE_JSON = {
    "oauthAccount": {"emailAddress": "ana@ejemplo.com", "displayName": "Ana", "organizationName": "Org de Ana",
                     "organizationType": "claude_pro", "billingType": "stripe_subscription"},
    "cachedUsageUtilization": {
        "fetchedAtMs": 1795883204198,
        "utilization": {"five_hour": {"utilization": 4, "resets_at": "2026-11-28T19:40:00.02+00:00"},
                        "seven_day": {"utilization": 0, "resets_at": "2026-12-05T16:00:00+00:00"},
                        "seven_day_opus": None}},
}


def test_leer_cuenta(tmp_path):
    p = tmp_path / ".claude.json"
    p.write_text(json.dumps(CLAUDE_JSON), encoding="utf-8")
    c = cuenta.leer_cuenta(p)
    assert c == {"metodo": "Claude AI", "correo": "ana@ejemplo.com", "nombre": "Ana",
                 "organizacion": "Org de Ana", "plan": "Claude Pro"}


def test_leer_cuenta_sin_fichero(tmp_path):
    assert cuenta.leer_cuenta(tmp_path / "no.json") is None


def test_nombre_de_planes():
    assert cuenta.nombre_plan("claude_max") == "Claude Max"
    assert cuenta.nombre_plan("claude_team") == "Claude Team"
    assert cuenta.nombre_plan(None) == "Desconocido"


def test_uso_guardado(tmp_path):
    p = tmp_path / ".claude.json"
    p.write_text(json.dumps(CLAUDE_JSON), encoding="utf-8")
    u = cuenta.leer_uso_guardado(p)
    assert u["five_hour"]["utilization"] == 4


def test_resumen_uso_en_hora_local():
    utc = timezone.utc
    ahora = datetime(2026, 11, 28, 14, 0, tzinfo=utc)
    r = cuenta.resumen_uso(CLAUDE_JSON["cachedUsageUtilization"]["utilization"], ahora=ahora, zona=utc)
    assert r["sesion"] == {"pct": 4, "renueva": "hoy a las 19:40"}
    assert r["semana"] == {"pct": 0, "renueva": "el sábado 5 de diciembre a las 16:00"}


def test_resumen_uso_manana_y_porcentaje_con_decimales():
    utc = timezone.utc
    u = {"five_hour": {"utilization": 6.4, "resets_at": "2026-11-29T01:00:00+00:00"}, "seven_day": None}
    r = cuenta.resumen_uso(u, ahora=datetime(2026, 11, 28, 23, 0, tzinfo=utc), zona=utc)
    assert r["sesion"] == {"pct": 6, "renueva": "mañana a las 01:00"}
    assert r["semana"] is None


def test_frase_uso_para_leer():
    r = {"sesion": {"pct": 4, "renueva": "hoy a las 19:40"}, "semana": {"pct": 0, "renueva": "el sábado 5 de diciembre a las 16:00"}}
    f = cuenta.frase_uso(r)
    assert "4 %" in f and "19:40" in f and "semanal" in f


def test_el_producto_nunca_usa_la_credencial_de_claude():
    """Condiciones de Anthropic: un producto no puede usar ni tocar el inicio de sesión de Claude del cliente.
    El uso se lee solo de lo que el propio Claude Code guarda en ~/.claude.json."""
    from pathlib import Path
    raiz = Path(__file__).parent.parent
    for f in list((raiz / "nexo").glob("*.py")) + [raiz / "nexo_cli.py"]:
        texto = f.read_text(encoding="utf-8")
        for prohibido in (".credentials.json", "accessToken", "api/oauth/usage"):
            assert prohibido not in texto, (f.name, prohibido)


def test_hora_de_renovacion_redondeada_al_minuto():
    utc = timezone.utc
    u = {"five_hour": None, "seven_day": {"utilization": 2, "resets_at": "2026-12-05T15:59:59.9+00:00"}}
    r = cuenta.resumen_uso(u, ahora=datetime(2026, 11, 28, 14, 0, tzinfo=utc), zona=utc)
    assert r["semana"]["renueva"] == "el sábado 5 de diciembre a las 16:00"


def test_edad_del_uso_guardado(tmp_path):
    import time as _t
    d = json.loads(json.dumps(CLAUDE_JSON))
    d["cachedUsageUtilization"]["fetchedAtMs"] = _t.time() * 1000 - 120000
    p = tmp_path / ".claude.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    assert 1.9 < cuenta.edad_uso_guardado(p) < 2.1
    assert cuenta.edad_uso_guardado(tmp_path / "no.json") is None


def test_si_ya_paso_la_renovacion_no_enseña_el_porcentaje_viejo():
    from datetime import datetime, timezone
    utc = timezone.utc
    u = {"five_hour": {"utilization": 100, "resets_at": "2026-11-29T04:30:00+00:00"},
         "seven_day": {"utilization": 12, "resets_at": "2026-12-05T18:00:00+00:00"}}
    r = cuenta.resumen_uso(u, ahora=datetime(2026, 11, 29, 5, 30, tzinfo=utc), zona=utc, idioma="en")
    assert r["sesion"] == {"pct": 0, "renueva": "", "renovada": True} and r["semana"]["pct"] == 12
    assert cuenta.frase_uso(r, "en").startswith("The 5-hour session has already reset. You've used 12 %")
