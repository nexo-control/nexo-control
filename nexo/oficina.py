"""Los ordenadores de la oficina (Linux, sin Nexo): cómo están y qué hacen, para la pestaña Ordenadores del móvil.

La lista va en ~/.jarvis/oficina.json (fuera del proyecto, nunca en git):
  {"llave": "~/.ssh/mi_llave", "ordenadores": [{"id": "mele", "nombre": "MeLE", "hosts": ["usuario@ip", ...]}]}
Sin ese fichero no hay ordenadores de oficina y no se pregunta nada a nadie.

Cada 30 s se entra por SSH a cada uno y un programita de Python (MEDIR) devuelve los datos en JSON: procesador,
memoria, disco, temperatura (lm-sensors o /sys), programas que más gastan, servicios y la cola de tareas si la hay.
"""
import collections
import json
import logging
import os
import subprocess
import threading
import time
from pathlib import Path

FICHERO = Path.home() / ".jarvis" / "oficina.json"
CADA = 30          # segundos entre lecturas
MAXIMO = 120       # una hora de historial
CALOR = (75, 85)   # °C: aviso, grave

MEDIR = r'''
import json, os, shutil, subprocess, sqlite3, sys, time
def stat():
    v = list(map(int, open("/proc/stat").readline().split()[1:]))
    return sum(v), v[3] + v[4]
a = stat(); time.sleep(0.5); b = stat()
t = b[0] - a[0]
d = {"cpu": round(100 * (1 - (b[1] - a[1]) / t), 1) if t else 0.0}
m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
d["ram_pct"] = round(100 * (1 - m["MemAvailable"] / m["MemTotal"]), 1)
d["ram_total_gb"] = round(m["MemTotal"] / 1048576, 1)
u = shutil.disk_usage("/")
d["disco_libre_gb"] = round(u.free / 1e9, 1); d["disco_pct"] = round(100 * u.used / u.total, 1)
d["uptime_s"] = int(float(open("/proc/uptime").read().split()[0])); d["carga"] = os.getloadavg()[0]
d["nucleos"] = os.cpu_count()
d["sistema"] = {"nombre": os.uname().nodename, "nucleo": os.uname().release}
try:
    d["sistema"]["so"] = next(l.split("=", 1)[1].strip().strip('"') for l in open("/etc/os-release") if l.startswith("PRETTY_NAME="))
except Exception:
    pass
try:
    d["sistema"]["cpu"] = next(l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
except Exception:
    pass
temp = None
try:
    s = json.loads(subprocess.run(["sensors", "-j"], capture_output=True, text=True, timeout=5).stdout or "{}")
    for chip, v in s.items():
        if chip.startswith(("coretemp", "k10temp", "zenpower")):
            for k, x in v.items():
                if isinstance(x, dict) and ("Package" in k or "Tctl" in k or "Tdie" in k):
                    temp = next(y for n, y in x.items() if n.endswith("_input"))
except Exception:
    pass
if temp is None:
    zonas = []
    for z in os.listdir("/sys/class/thermal"):
        try:
            if z.startswith("thermal_zone"):
                tipo = open(f"/sys/class/thermal/{z}/type").read().strip()
                if tipo in ("x86_pkg_temp", "TCPU", "cpu-thermal", "acpitz"):
                    zonas.append(int(open(f"/sys/class/thermal/{z}/temp").read()) / 1000)
        except Exception:
            pass
    temp = max(zonas) if zonas else None
d["temp"] = round(temp, 1) if temp is not None else None
ps = subprocess.run(["ps", "-eo", "pcpu,pmem,comm,args", "--sort=-pcpu", "--no-headers"], capture_output=True, text=True).stdout
d["procesos"] = []
for l in ps.splitlines()[:6]:
    p = l.split(None, 3)
    if len(p) == 4 and p[2] not in ("ps", "sshd-session", "sshd") and p[3] not in ("python3 -",) and not p[3].startswith("python3 - "):
        d["procesos"].append({"cpu": float(p[0]), "ram": float(p[1]), "nombre": p[2], "orden": p[3][:90]})
d["procesos"] = d["procesos"][:5]
d["servicios"] = {}
for n in sys.argv[1:]:
    d["servicios"][n] = subprocess.run(["systemctl", "is-active", n], capture_output=True, text=True).stdout.strip()
d["cola"] = None
db = "/var/lib/oficina/cola/cola.db"
if os.path.exists(db):
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=3)
    est = dict(c.execute("select estado, count(*) from tareas group by estado").fetchall())
    en = c.execute("select tipo, objetivo, strftime('%s','now') - strftime('%s', empezada) from tareas "
                   "where estado in ('en_curso','trabajando','ejecutando') order by empezada").fetchall()
    hoy = c.execute("select count(*) from tareas where estado='hecha' and terminada >= date('now')").fetchone()[0]
    d["cola"] = {"pendiente": est.get("pendiente", 0), "fallida": est.get("fallida", 0), "hechas_hoy": hoy,
                 "en_curso": [{"tipo": a, "objetivo": b, "segundos": s or 0} for a, b, s in en]}
print(json.dumps(d))
'''

SERVICIOS = ["cola", "oficina-trabajador", "tunel"]


def cargar(ruta: Path = FICHERO) -> dict:
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    ords = [o for o in datos.get("ordenadores", []) if isinstance(o, dict) and {"id", "nombre", "hosts"} <= o.keys()]
    return {"llave": datos.get("llave", ""), "servicios": datos.get("servicios", SERVICIOS), "ordenadores": ords}


def leer_ssh(pc: dict, llave: str, servicios: list | None = None) -> dict | None:
    """Prueba cada dirección del ordenador; None si ninguna responde."""
    for host in pc["hosts"]:
        orden = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "StrictHostKeyChecking=accept-new"]
        if llave:
            orden += ["-i", os.path.expanduser(llave)]
        orden += [host, "python3", "-", *(servicios or SERVICIOS)]
        try:
            r = subprocess.run(orden, input=MEDIR, capture_output=True, text=True, timeout=25,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode == 0 and r.stdout.strip():
                d = json.loads(r.stdout.strip().splitlines()[-1])
                d["host"] = host
                return d
        except (OSError, subprocess.TimeoutExpired, ValueError):
            continue
    return None


TEXTOS = {
    "es": {"apagado": "Apagado o sin conexión.", "visto": " Respondió por última vez hace {t}.",
           "calor": "Está caliente: {t} °C", "servicio": "El servicio {n} está parado ({e})",
           "disco": "Queda poco disco: {g} GB", "ram": "Memoria casi llena: {p} %", "espera": "; {n} en espera",
           "tarea": "Trabajando: {que}, lleva {t}{mas}{espera}.", "mas": " (y {n} más)",
           "cpu": "Trabajando: el procesador va al {p} %, sobre todo con {prog}{espera}.",
           "reposo": "En reposo: no tiene ninguna tarea en marcha{espera}.{hechas}", "hechas": " Hoy ha hecho {n} tareas."},
    "en": {"apagado": "Off or not connected.", "visto": " Last answered {t} ago.",
           "calor": "Running hot: {t} °C", "servicio": "The {n} service is stopped ({e})",
           "disco": "Low on disk space: {g} GB", "ram": "Memory almost full: {p} %", "espera": "; {n} waiting",
           "tarea": "Working: {que}, for {t}{mas}{espera}.", "mas": " (and {n} more)",
           "cpu": "Working: the processor is at {p} %, mostly {prog}{espera}.",
           "reposo": "Idle: no task running{espera}.{hechas}", "hechas": " {n} tasks done today."},
    "pt": {"apagado": "Desligado ou sem conexão.", "visto": " Respondeu pela última vez há {t}.",
           "calor": "Está quente: {t} °C", "servicio": "O serviço {n} está parado ({e})",
           "disco": "Pouco espaço em disco: {g} GB", "ram": "Memória quase cheia: {p} %", "espera": "; {n} na fila",
           "tarea": "Trabalhando: {que}, há {t}{mas}{espera}.", "mas": " (e mais {n})",
           "cpu": "Trabalhando: o processador está em {p} %, principalmente com {prog}{espera}.",
           "reposo": "Em repouso: nenhuma tarefa em andamento{espera}.{hechas}", "hechas": " Hoje fez {n} tarefas."},
}


def _tiempo(s: float) -> str:
    s = int(s)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min"
    return f"{s // 3600} h {s % 3600 // 60} min"


def explicar(d: dict | None, visto: float | None = None, idioma: str = "es") -> tuple[str, bool, list]:
    """Frase de lo que está haciendo, si trabaja, y avisos (calor, servicios parados, disco lleno)."""
    T = TEXTOS.get(idioma, TEXTOS["en"])
    if not d:
        return T["apagado"] + (T["visto"].format(t=_tiempo(time.time() - visto)) if visto else ""), False, []
    avisos = []
    t = d.get("temp")
    if t is not None and t >= CALOR[0]:
        avisos.append({"nivel": "grave" if t >= CALOR[1] else "aviso", "texto": T["calor"].format(t=f"{t:.0f}")})
    for n, e in (d.get("servicios") or {}).items():
        if e != "active":
            avisos.append({"nivel": "grave", "texto": T["servicio"].format(n=n, e=e)})
    if d.get("disco_libre_gb") is not None and d["disco_libre_gb"] < 10:
        avisos.append({"nivel": "aviso", "texto": T["disco"].format(g=f"{d['disco_libre_gb']:.0f}")})
    if d.get("ram_pct", 0) >= 90:
        avisos.append({"nivel": "aviso", "texto": T["ram"].format(p=f"{d['ram_pct']:.0f}")})
    cola = d.get("cola") or {}
    espera = T["espera"].format(n=cola["pendiente"]) if cola.get("pendiente") else ""
    if cola.get("en_curso"):
        x = cola["en_curso"][0]
        mas = T["mas"].format(n=len(cola["en_curso"]) - 1) if len(cola["en_curso"]) > 1 else ""
        return (T["tarea"].format(que=x.get("objetivo") or x.get("tipo"), t=_tiempo(x.get("segundos") or 0), mas=mas,
                                  espera=espera), True, avisos)
    procs = d.get("procesos") or []
    if d.get("cpu", 0) >= 40 and procs:
        return T["cpu"].format(p=f"{d['cpu']:.0f}", prog=procs[0]["nombre"], espera=espera), True, avisos
    hechas = T["hechas"].format(n=cola["hechas_hoy"]) if cola.get("hechas_hoy") else ""
    return T["reposo"].format(espera=espera, hechas=hechas), False, avisos


def prefijo(pc: dict, llave: str, estado: str) -> str:
    """Contexto que acompaña a lo que se le pide a VS Code desde la ficha de este ordenador."""
    acceso = " o ".join(f"ssh -i {llave} {h}" if llave else f"ssh {h}" for h in pc["hosts"])
    return (f"[Desde el móvil, ficha del ordenador «{pc['nombre']}» de la oficina. Entrar: {acceso}. "
            f"Estado ahora: {estado}] ")


class Vigilante:
    def __init__(self, cfg: dict, leer=None, maximo: int = MAXIMO, idioma: str = "es"):
        self.cfg = cfg
        self.idioma = idioma
        self.leer = leer or (lambda pc, llave: leer_ssh(pc, llave, cfg.get("servicios")))
        self.datos: dict = {}
        self.visto: dict = {}
        self.hist = {o["id"]: collections.deque(maxlen=maximo) for o in cfg["ordenadores"]}
        self._cerrojo = threading.Lock()

    def una_vuelta(self) -> None:
        for pc in self.cfg["ordenadores"]:
            try:
                d = self.leer(pc, self.cfg.get("llave", ""))
            except Exception:  # un ordenador que falla no para a los demás
                logging.exception("Oficina: no se pudo leer %s", pc["id"])
                d = None
            with self._cerrojo:
                self.datos[pc["id"]] = d
                if d:
                    self.visto[pc["id"]] = time.time()
                    self.hist[pc["id"]].append({"t": int(time.time()), "cpu": d.get("cpu"), "ram": d.get("ram_pct"),
                                                "temp": d.get("temp")})

    def arrancar(self) -> None:
        if not self.cfg["ordenadores"]:
            return

        def bucle():
            while True:
                self.una_vuelta()
                time.sleep(CADA)
        threading.Thread(target=bucle, daemon=True, name="oficina").start()

    def _pc(self, i: str) -> dict | None:
        return next((o for o in self.cfg["ordenadores"] if o["id"] == i), None)

    def ficha(self, i: str) -> dict | None:
        pc = self._pc(i)
        if not pc:
            return None
        with self._cerrojo:
            d = self.datos.get(i)
            frase, trabajando, avisos = explicar(d, self.visto.get(i), self.idioma)
            return {"id": i, "nombre": pc["nombre"], "encendido": d is not None, "frase": frase,
                    "trabajando": trabajando, "avisos": avisos, "datos": d, "historial": list(self.hist[i])}

    def lista(self) -> list:
        """Para los recuadros de la pestaña Ordenadores: estado, cifras de ahora y la última media hora."""
        salida = []
        for f in (self.ficha(o["id"]) for o in self.cfg["ordenadores"]):
            d = f["datos"] or {}
            salida.append({**{k: f[k] for k in ("id", "nombre", "encendido", "trabajando", "frase")},
                           "cpu": d.get("cpu"), "ram": d.get("ram_pct"), "temp": d.get("temp"),
                           "historial": f["historial"][-60:]})
        return salida

    def prefijo(self, i: str) -> str:
        pc, f = self._pc(i), self.ficha(i)
        return prefijo(pc, self.cfg.get("llave", ""), f["frase"]) if pc else ""
