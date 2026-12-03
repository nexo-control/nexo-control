"""Plan Pro: lo que se instala en el servidor (Caddy, SSH y el servicio)."""
from pro import montar

BASE, PRO = "r.ejemplo.com", "pro.ejemplo.com"


def test_caddy_pide_permiso_para_cada_certificado():
    g = montar.caddy_global()
    assert "on_demand_tls" in g and "ask http://127.0.0.1:47300/tls" in g


def test_caddy_publica_solo_lo_suyo_y_cada_direccion_va_a_su_puerto():
    b = montar.caddy_sitios(PRO, BASE)
    assert f"{PRO} {{" in b and "handle @publico" in b and "respond 404" in b
    assert f"*.{BASE} {{" in b and "on_demand" in b
    assert "forward_auth 127.0.0.1:47300" in b and "copy_headers X-Nexo-Puerto" in b
    assert "reverse_proxy 127.0.0.1:{http.request.header.X-Nexo-Puerto}" in b
    assert "/tls" not in b.replace("on_demand", "")  # /tls y /auth no salen a internet
    assert 'X-Robots-Tag "noindex' in b


def test_caddy_publica_el_panel_y_lo_que_mandan_los_programas():
    b = montar.caddy_sitios(PRO, BASE)
    assert ("@publico path /activar /latido /error /reporte /panel /panel/* /whatsapp/estado /whatsapp/codigo "
            "/whatsapp/enviar /whatsapp/soltar") in b and "handle @publico" in b
    assert "/whatsapp/aviso" not in b  # el aviso de Evolution solo llega desde el propio VPS
    assert "/auth" not in b.split("@publico", 1)[1].split("}", 1)[0]


def test_se_suben_el_panel_y_las_instalaciones():
    assert {"instalaciones.py", "panel.html", "servidor.py"} <= set(montar.FICHEROS)


def test_ssh_del_usuario_del_tunel_sin_consola_ni_contrasena():
    s = montar.sshd_bloque("nexopro")
    assert "\nMatch User nexopro\n" in s
    for linea in ["AuthorizedKeysFile none", "AuthorizedKeysCommand /usr/local/bin/nexo-pro-llaves %u",
                  "AuthorizedKeysCommandUser nobody", "PasswordAuthentication no", "PermitTTY no",
                  "AllowTcpForwarding remote", "X11Forwarding no", "AllowAgentForwarding no",
                  "ForceCommand /usr/sbin/nologin"]:
        assert linea in s, linea


def test_el_lector_de_llaves_solo_da_las_del_usuario_del_tunel():
    s = montar.lector_llaves("nexopro", "/var/lib/nexo-pro/llaves")
    assert s.startswith("#!/bin/sh") and '[ "$1" = "nexopro" ]' in s and "cat /var/lib/nexo-pro/llaves" in s


def test_servicio_sin_permisos_de_mas():
    u = montar.servicio(PRO, BASE, "ssh.ejemplo.com")
    for trozo in ["User=nexoprosrv", "EnvironmentFile=/etc/nexo-pro.env", "PRO_BASE=r.ejemplo.com",
                  "PRO_SSH_HOST=ssh.ejemplo.com", "Restart=always", "NoNewPrivileges=yes", "ProtectSystem=strict",
                  "ReadWritePaths=/var/lib/nexo-pro", "-m pro.servidor"]:
        assert trozo in u, trozo


def test_guion_se_puede_repetir_y_comprueba_antes_de_recargar():
    s = montar.guion(PRO, BASE, "ssh.ejemplo.com")
    for trozo in ["set -euo pipefail", "useradd --system", "nexopro", "nexoprosrv", "sshd -t", "caddy validate",
                  "Caddyfile.antes-pro", "sshd_config.antes-pro", "grep -q 'Match User nexopro'",
                  "systemctl reload ssh", "chmod 600 /etc/nexo-pro.env"]:
        assert trozo in s, trozo
    assert s.index("sshd -t") < s.index("systemctl reload ssh")
    assert s.index("caddy validate") < s.index("systemctl reload caddy")
    import re
    assert not re.search(r"CREEM_API_KEY=\w", s)  # la clave la pone el dueño en el servidor, nunca va en el guion
