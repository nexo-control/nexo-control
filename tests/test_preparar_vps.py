import importlib.util
from pathlib import Path

RUTA = Path(__file__).parent.parent / "herramientas" / "preparar_vps.py"
spec = importlib.util.spec_from_file_location("preparar_vps", RUTA)
pv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pv)

PUB = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFakeFakeFakeFakeFakeFakeFakeFakeFakeFakeFake nexo-tunel"


def test_direccion_gratis_con_sslip():
    assert pv.dominio("203.0.113.7") == "nexo.203-0-113-7.sslip.io"


def test_la_llave_del_tunel_solo_sirve_para_ese_tunel():
    linea = pv.clave_autorizada(PUB, 47401)
    assert linea.startswith('restrict,port-forwarding,permitlisten="127.0.0.1:47401" ssh-ed25519 ')


def test_bloque_de_caddy_con_https_y_solo_hacia_el_tunel():
    b = pv.bloque_caddy("nexo.203-0-113-7.sslip.io", 47401)
    assert b.startswith("nexo.203-0-113-7.sslip.io {") and "reverse_proxy 127.0.0.1:47401" in b
    assert "max_size 16MB" in b and 'X-Robots-Tag "noindex' in b


def test_guion_del_servidor_hace_todo_y_se_puede_repetir():
    s = pv.guion_remoto(PUB, "nexo.203-0-113-7.sslip.io", 47401)
    for trozo in ["set -euo pipefail", "useradd", "/usr/sbin/nologin", "authorized_keys", "caddy validate",
                  "Caddyfile.antes-nexo", "grep -q 'nexo.203-0-113-7.sslip.io'", "ufw allow 443"]:
        assert trozo in s, trozo
    assert "PasswordAuthentication" not in s  # no cambia cómo entra el dueño del servidor


def test_configuracion_del_pc(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text('{"idioma": "en"}', encoding="utf-8")
    pv.guardar_config(cfg, "203.0.113.7", tmp_path / "llave")
    import json
    d = json.loads(cfg.read_text(encoding="utf-8"))
    assert d["idioma"] == "en" and d["movil"]["activo"] is True and d["movil"]["vps"] == "203.0.113.7"
    assert d["movil"]["usuario_vps"] == "nexo" and d["movil"]["dominio"] == "nexo.203-0-113-7.sslip.io"
    assert d["movil"]["llave_ssh"] == str(tmp_path / "llave")


def test_ip_no_valida():
    import pytest
    with pytest.raises(ValueError):
        pv.dominio("mi-servidor")


def test_segundo_ordenador_tiene_su_direccion_y_su_puerto():
    assert pv.dominio("203.0.113.7", 2) == "nexo2.203-0-113-7.sslip.io"
    assert pv.puerto_vps(1) == 47401 and pv.puerto_vps(2) == 47402


def test_preparar_otro_pc_no_borra_la_llave_del_primero():
    s = pv.guion_remoto(PUB, "nexo2.203-0-113-7.sslip.io", 47402)
    assert "cat > /home/nexo/.ssh/authorized_keys" not in s  # nada de sobrescribir
    assert "grep -qxF" in s and ">> /home/nexo/.ssh/authorized_keys" in s
    assert 'permitlisten="127.0.0.1:47402"' in s


def test_configuracion_del_segundo_pc(tmp_path):
    cfg = tmp_path / "config.json"
    pv.guardar_config(cfg, "203.0.113.7", tmp_path / "llave", equipo=2)
    import json
    m = json.loads(cfg.read_text(encoding="utf-8"))["movil"]
    assert m["dominio"] == "nexo2.203-0-113-7.sslip.io" and m["puerto_vps"] == 47402


def test_elige_solo_el_siguiente_numero_libre():
    ip = "203.0.113.7"
    assert pv.siguiente_equipo([], ip) == 1
    assert pv.siguiente_equipo(["nexo.203-0-113-7.sslip.io"], ip) == 2
    assert pv.siguiente_equipo(["nexo.203-0-113-7.sslip.io", "nexo3.203-0-113-7.sslip.io"], ip) == 2
    assert pv.siguiente_equipo(["nexo.203-0-113-7.sslip.io", "nexo2.203-0-113-7.sslip.io"], ip) == 3


def test_el_mismo_pc_repite_su_numero(tmp_path):
    cfg = tmp_path / "config.json"
    pv.guardar_config(cfg, "203.0.113.7", tmp_path / "llave", equipo=2)
    assert pv.equipo_guardado(cfg, "203.0.113.7") == 2
    assert pv.equipo_guardado(cfg, "198.51.100.1") is None  # otro servidor: no vale
    assert pv.equipo_guardado(tmp_path / "no.json", "203.0.113.7") is None
