"""Prepara el servidor (VPS) del cliente para usar Nexo desde el móvil fuera de casa, sin comprar dominio.

    .venv\\Scripts\\python herramientas\\preparar_vps.py <IP del VPS> [--usuario root]

Una sola vez pide la contraseña del servidor (la que te dio el proveedor) y deja:
- Caddy con HTTPS en https://nexo.<ip-con-guiones>.sslip.io (sslip.io: dirección gratis que apunta a tu IP).
- Un usuario «nexo» sin contraseña ni consola cuya llave SOLO puede abrir el túnel hasta 127.0.0.1:47401.
- Varios ordenadores: cada uno coge solo el primer número libre (nexo2.<ip>, puerto 47402…) sin tocar los demás;
  repetirlo en el mismo PC conserva su número. «--equipo N» lo fija a mano.
- El PC configurado (config.json → movil) con su propia llave en %USERPROFILE%\\.ssh\\nexo_vps.
No cambia cómo entras tú al servidor. Se puede repetir sin estropear nada (hace copia del Caddyfile).
Servidores compatibles: Debian o Ubuntu.
"""
import ipaddress
import json
import subprocess
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent
PUERTO = 47401
LLAVE = Path.home() / ".ssh" / "nexo_vps"


def dominio(ip: str, equipo: int = 1) -> str:
    """El primer PC es nexo.<ip>; los demás, nexo2.<ip>, nexo3.<ip>…"""
    ipaddress.IPv4Address(ip)  # ValueError si no es una IP
    return f"nexo{'' if equipo == 1 else equipo}.{ip.replace('.', '-')}.sslip.io"


def puerto_vps(equipo: int = 1) -> int:
    """Cada PC llega al VPS por su propio puerto local (47401, 47402…)."""
    return PUERTO + equipo - 1


def siguiente_equipo(usados: list, ip: str) -> int:
    """El primer número libre en el servidor (1 = nexo.<ip>, 2 = nexo2.<ip>…)."""
    ocupados = set(usados)
    n = 1
    while dominio(ip, n) in ocupados:
        n += 1
    return n


def equipo_guardado(ruta: Path, ip: str) -> int | None:
    """Si este PC ya se preparó en ese servidor, su número (para no coger otro al repetir)."""
    try:
        m = json.loads(Path(ruta).read_text(encoding="utf-8")).get("movil") or {}
    except (OSError, ValueError):
        return None
    if m.get("vps") != ip or not m.get("dominio"):
        return None
    for n in range(1, 100):
        if m["dominio"] == dominio(ip, n):
            return n
    return None


def clave_autorizada(publica: str, puerto: int = PUERTO) -> str:
    return f'restrict,port-forwarding,permitlisten="127.0.0.1:{puerto}" {publica.strip()}'


def bloque_caddy(dom: str, puerto: int = PUERTO) -> str:
    return f"""{dom} {{
\tencode gzip
\theader X-Robots-Tag "noindex, nofollow, noarchive"
\trequest_body {{
\t\tmax_size 16MB
\t}}
\treverse_proxy 127.0.0.1:{puerto}
}}
"""


def guion_remoto(publica: str, dom: str, puerto: int = PUERTO) -> str:
    bloque = bloque_caddy(dom, puerto)
    return f"""set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
echo "== Caddy"
if ! command -v caddy >/dev/null 2>&1; then
  apt-get update -qq
  apt-get install -y -qq debian-keyring debian-archive-keyring apt-transport-https curl gnupg >/dev/null
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -qq
  apt-get install -y -qq caddy >/dev/null
fi
caddy version
echo "== Usuario nexo (solo túnel)"
id nexo >/dev/null 2>&1 || useradd --create-home --shell /usr/sbin/nologin nexo
install -d -m 700 -o nexo -g nexo /home/nexo/.ssh
touch /home/nexo/.ssh/authorized_keys
LINEA='{clave_autorizada(publica, puerto)}'
grep -qxF "$LINEA" /home/nexo/.ssh/authorized_keys || echo "$LINEA" >> /home/nexo/.ssh/authorized_keys  # sin borrar las de otros PC
chown nexo:nexo /home/nexo/.ssh/authorized_keys && chmod 600 /home/nexo/.ssh/authorized_keys
echo "== Caddyfile"
touch /etc/caddy/Caddyfile
cp /etc/caddy/Caddyfile "/etc/caddy/Caddyfile.antes-nexo-$(date +%Y%m%d%H%M%S)"
if ! grep -q '{dom}' /etc/caddy/Caddyfile; then
  cat >> /etc/caddy/Caddyfile <<'BLOQUE'

# Nexo: la app del móvil (llega por el túnel SSH del PC)
{bloque}BLOQUE
fi
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
echo "== Cortafuegos"
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q active; then ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; fi
if command -v systemctl >/dev/null 2>&1; then systemctl enable --now caddy >/dev/null 2>&1 || true; systemctl reload caddy || systemctl restart caddy; fi
echo "LISTO https://{dom}"
"""


def guardar_config(ruta: Path, ip: str, llave: Path = LLAVE, equipo: int = 1) -> None:
    ruta = Path(ruta)
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    movil = datos.get("movil") or {}
    movil.update({"activo": True, "vps": ip, "usuario_vps": "nexo", "llave_ssh": str(llave), "dominio": dominio(ip, equipo),
                  "puerto_vps": puerto_vps(equipo)})
    datos["movil"] = movil
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def _ssh() -> str:
    w = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
    return str(w) if w.exists() else "ssh"


def main(args: list) -> int:
    if not args or args[0].startswith("-"):
        print(__doc__)
        return 1
    ip = args[0]
    usuario = args[args.index("--usuario") + 1] if "--usuario" in args else "root"
    if "--equipo" in args:  # a mano: 2, 3… para otros PC
        equipo = int(args[args.index("--equipo") + 1])
    else:  # solo: el mismo número si este PC ya estaba; si no, el primero libre en el servidor
        equipo = equipo_guardado(CARPETA / "config.json", ip)
        if equipo is None:
            ver = subprocess.run([_ssh(), "-o", "StrictHostKeyChecking=accept-new", f"{usuario}@{ip}",
                                  "grep -ho 'nexo[0-9]*[.][0-9-]*[.]sslip[.]io' /etc/caddy/Caddyfile 2>/dev/null || true"],
                                 capture_output=True, text=True)
            equipo = siguiente_equipo(ver.stdout.split(), ip)
        print(f"Este ordenador será el número {equipo} en el servidor.")
    dom = dominio(ip, equipo)
    if not LLAVE.exists():
        LLAVE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(Path(_ssh()).with_name("ssh-keygen.exe")) if Path(_ssh()).is_absolute() else "ssh-keygen",
                        "-q", "-t", "ed25519", "-N", "", "-C", "nexo-tunel", "-f", str(LLAVE)], check=True)
    publica = LLAVE.with_suffix(".pub").read_text(encoding="utf-8")
    print(f"Conectando con {usuario}@{ip}: escribe la contraseña del servidor si te la pide.")
    r = subprocess.run([_ssh(), "-o", "StrictHostKeyChecking=accept-new", f"{usuario}@{ip}", "sudo bash -s"],
                       input=guion_remoto(publica, dom, puerto_vps(equipo)).encode("utf-8"))
    if r.returncode != 0:
        print("El servidor no se pudo preparar: mira el mensaje de arriba.")
        return 1
    guardar_config(CARPETA / "config.json", ip, equipo=equipo)
    print(f"Listo. Reinicia NexoControl: el móvil entrará por https://{dom}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
