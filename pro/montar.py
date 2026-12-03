"""Instala el plan Pro en el servidor de NexoControl (Debian/Ubuntu con Caddy). Se puede repetir.

    python -m pro.montar <usuario@servidor> --pro pro.getnexocontrol.com --base r.getnexocontrol.com --ssh <IP del servidor>

Deja:
- usuario «nexopro» sin contraseña ni consola: su llave solo abre su propio puerto (las lee sshd del servidor Pro);
- servicio «nexo-pro» (usuario propio «nexoprosrv», solo escribe en /var/lib/nexo-pro), en 127.0.0.1:47300;
- Caddy: pro.<dominio>/activar y *.<base> con certificado bajo petición, solo para direcciones al día.
La clave de la plataforma de cobros va en /etc/nexo-pro.env (CREEM_API_KEY=…), que pone el dueño a mano.
Antes de recargar SSH y Caddy comprueba su configuración y guarda copia.
"""
import subprocess
import sys
from pathlib import Path

PUERTO = 47300
USUARIO = "nexopro"
SERVICIO = "nexoprosrv"
DATOS = "/var/lib/nexo-pro"
CODIGO = "/opt/nexo-pro"
CARPETA = Path(__file__).resolve().parent
FICHEROS = ("__init__.py", "licencias.py", "creem.py", "paypal.py", "servidor.py", "instalaciones.py", "panel.html")


def caddy_global() -> str:
    return f"""{{
\ton_demand_tls {{
\t\task http://127.0.0.1:{PUERTO}/tls
\t}}
}}
"""


def caddy_sitios(pro: str, base: str) -> str:
    return f"""
# NexoControl Pro: activar licencias, latido/errores/reportes de los programas y panel del dueño (lo demás no sale)
{pro} {{
\theader X-Robots-Tag "noindex, nofollow"
\t@publico path /activar /latido /error /reporte /panel /panel/* /whatsapp/estado /whatsapp/codigo /whatsapp/enviar /whatsapp/soltar
\thandle @publico {{
\t\treverse_proxy 127.0.0.1:{PUERTO}
\t}}
\thandle {{
\t\trespond 404
\t}}
}}

# NexoControl Pro: el móvil de cada cliente hasta su PC (cada dirección a su puerto, si la licencia está al día)
*.{base} {{
\ttls {{
\t\ton_demand
\t}}
\tencode gzip
\theader X-Robots-Tag "noindex, nofollow, noarchive"
\trequest_body {{
\t\tmax_size 16MB
\t}}
\tforward_auth 127.0.0.1:{PUERTO} {{
\t\turi /auth
\t\tcopy_headers X-Nexo-Puerto
\t}}
\treverse_proxy 127.0.0.1:{{http.request.header.X-Nexo-Puerto}}
}}
"""


def sshd_bloque(usuario: str = USUARIO) -> str:
    return f"""
# NexoControl Pro: el usuario del túnel solo abre su puerto (llaves de {DATOS}/llaves)
Match User {usuario}
\tAuthorizedKeysFile none
\tAuthorizedKeysCommand /usr/local/bin/nexo-pro-llaves %u
\tAuthorizedKeysCommandUser nobody
\tPasswordAuthentication no
\tKbdInteractiveAuthentication no
\tPermitTTY no
\tAllowTcpForwarding remote
\tX11Forwarding no
\tAllowAgentForwarding no
\tForceCommand /usr/sbin/nologin
"""


def lector_llaves(usuario: str = USUARIO, fichero: str = f"{DATOS}/llaves") -> str:
    return f"""#!/bin/sh
# Llaves de los ordenadores con el plan Pro al día (las escribe el servicio nexo-pro)
[ "$1" = "{usuario}" ] || exit 0
cat {fichero} 2>/dev/null
exit 0
"""


def servicio(pro: str, base: str, ssh_host: str) -> str:
    return f"""[Unit]
Description=NexoControl Pro (licencias y direcciones del movil)
After=network-online.target
Wants=network-online.target

[Service]
User={SERVICIO}
WorkingDirectory={CODIGO}
EnvironmentFile=/etc/nexo-pro.env
Environment=PRO_DATOS={DATOS} PRO_BASE={base} PRO_SSH_HOST={ssh_host} PRO_USUARIO={USUARIO} PRO_PUERTO={PUERTO}
ExecStart={CODIGO}/venv/bin/python -m pro.servidor
Restart=always
RestartSec=5
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths={DATOS}

[Install]
WantedBy=multi-user.target
"""


def guion(pro: str, base: str, ssh_host: str) -> str:
    return f"""set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
echo "== Usuarios"
id {USUARIO} >/dev/null 2>&1 || useradd --create-home --shell /usr/sbin/nologin {USUARIO}
passwd -l {USUARIO} >/dev/null 2>&1 || true
id {SERVICIO} >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin {SERVICIO}
install -d -m 755 -o {SERVICIO} -g {SERVICIO} {DATOS}
touch {DATOS}/llaves && chown {SERVICIO}:{SERVICIO} {DATOS}/llaves && chmod 644 {DATOS}/llaves
echo "== Programa"
command -v python3 >/dev/null
python3 -c "import ensurepip" 2>/dev/null || {{ apt-get update -qq; apt-get install -y -qq python3-venv >/dev/null; }}
[ -x {CODIGO}/venv/bin/pip ] || {{ rm -rf {CODIGO}/venv; python3 -m venv {CODIGO}/venv; }}
{CODIGO}/venv/bin/pip install -q aiohttp==3.14.5
[ -f /etc/nexo-pro.env ] || printf '# Clave de API de Creem (Settings > API Keys). Para pruebas: CREEM_API=https://test-api.creem.io\\n' > /etc/nexo-pro.env
chmod 600 /etc/nexo-pro.env
cat > /etc/systemd/system/nexo-pro.service <<'UNIDAD'
{servicio(pro, base, ssh_host)}UNIDAD
echo "== SSH"
cat > /usr/local/bin/nexo-pro-llaves <<'LECTOR'
{lector_llaves()}LECTOR
chown root:root /usr/local/bin/nexo-pro-llaves && chmod 755 /usr/local/bin/nexo-pro-llaves
cp /etc/ssh/sshd_config "/etc/ssh/sshd_config.antes-pro-$(date +%Y%m%d%H%M%S)"
if ! grep -q 'Match User {USUARIO}' /etc/ssh/sshd_config; then
  cat >> /etc/ssh/sshd_config <<'BLOQUE'
{sshd_bloque()}BLOQUE
fi
sshd -t
systemctl reload ssh
echo "== Caddy"
cp /etc/caddy/Caddyfile "/etc/caddy/Caddyfile.antes-pro-$(date +%Y%m%d%H%M%S)"
if ! grep -q 'on_demand_tls' /etc/caddy/Caddyfile; then
  {{ cat <<'GLOBAL'
{caddy_global()}GLOBAL
  cat /etc/caddy/Caddyfile; }} > /etc/caddy/Caddyfile.nuevo && mv /etc/caddy/Caddyfile.nuevo /etc/caddy/Caddyfile
fi
if ! grep -q '{pro} {{' /etc/caddy/Caddyfile; then
  cat >> /etc/caddy/Caddyfile <<'SITIOS'
{caddy_sitios(pro, base)}SITIOS
fi
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
systemctl daemon-reload
if grep -qE '^(CREEM_API_KEY|PAYPAL_SECRET)=.' /etc/nexo-pro.env; then systemctl enable --now nexo-pro && systemctl restart nexo-pro; else echo "AVISO: falta CREEM_API_KEY en /etc/nexo-pro.env: el servicio no arranca hasta ponerla"; fi
systemctl reload caddy
echo "LISTO https://{pro}/activar"
"""


def main(args: list) -> int:
    if len(args) < 7 or "--pro" not in args or "--base" not in args or "--ssh" not in args:
        print(__doc__)
        return 1
    destino = args[0]
    pro, base, ssh_host = (args[args.index(o) + 1] for o in ("--pro", "--base", "--ssh"))
    llave = args[args.index("-i") + 1] if "-i" in args else None
    ssh = ["ssh"] + (["-i", llave] if llave else []) + [destino]
    scp = ["scp"] + (["-i", llave] if llave else [])
    subprocess.run(ssh + [f"mkdir -p {CODIGO}/pro"], check=True)
    ficheros = [str(CARPETA / f) for f in FICHEROS]
    subprocess.run(scp + ficheros + [f"{destino}:{CODIGO}/pro/"], check=True)
    r = subprocess.run(ssh + ["bash -s"], input=guion(pro, base, ssh_host).encode("utf-8"))
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
