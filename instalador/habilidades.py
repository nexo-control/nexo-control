"""Paso 6 del instalador: el cerebro de Claude del cliente (~/.claude: sus normas y sus habilidades).

Si no tiene cerebro, se pone el de Nexo entero. Si ya tiene, no se toca nada suyo: solo se completa con lo que él elija
(puntos 6 y 14 del pedido; la copia de seguridad ya se hizo en el paso 3).
  - Una habilidad que ya tiene con el mismo nombre se queda la suya.
  - Sus normas (CLAUDE.md) no se reescriben: las de Nexo van en nexo-normas.md y en su CLAUDE.md solo se añade la línea
    «@nexo-normas.md», que hace que Claude las lea también.
El paquete (cerebro.zip, metido en el .exe) trae catalogo.json, las normas en es/en/pt y las habilidades con su licencia.
Las que no traen fichero de licencia se descargan al instalar desde su repositorio oficial.
"""
import io
import json
import shutil
import sys
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
IMPORTAR = "@nexo-normas.md"
PAUSA = 0.12  # que el cliente vea pasar cada habilidad (punto 15); copiar una tarda milisegundos


def _descargar(origen: str, destino: Path) -> None:
    """«vercel-labs/agent-skills/skills/web-design-guidelines» → baja el repositorio de GitHub y copia esa carpeta."""
    dueno, repo, carpeta = origen.split("/", 2)
    url = f"https://codeload.github.com/{dueno}/{repo}/zip/refs/heads/main"
    with urllib.request.urlopen(url, timeout=60) as r:
        datos = r.read()
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        raiz = z.namelist()[0].split("/")[0]  # «agent-skills-main»
        prefijo = f"{raiz}/{carpeta}/"
        dentro = [n for n in z.namelist() if n.startswith(prefijo) and not n.endswith("/")]
        if not dentro:
            raise OSError(f"no está {carpeta} en {dueno}/{repo}")
        for n in dentro:
            ruta = (destino / n[len(prefijo):]).resolve()
            if destino.resolve() not in ruta.parents:
                continue
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(z.read(n))


def _nombre(skill_md: Path) -> str:
    """El «name:» de la cabecera de un SKILL.md («» si no tiene o no se puede leer)."""
    try:
        with open(skill_md, encoding="utf-8", errors="ignore") as f:
            if f.readline().strip() != "---":
                return ""
            for _ in range(40):
                linea = f.readline()
                if not linea or linea.strip() == "---":
                    break
                if linea.startswith("name:"):
                    return linea[5:].strip().strip("'\"")
    except OSError:
        pass
    return ""


def _skill_mds(skills: Path) -> list[Path]:
    """Los SKILL.md de sus habilidades. Una carpeta sin SKILL.md es un contenedor (p. ej. «synced», donde Claude guarda
    las de la cuenta): se mira por dentro, hasta dos niveles."""
    if not skills.is_dir():
        return []
    hay = []
    for p in sorted(skills.iterdir()):
        if not p.is_dir():
            continue
        if (p / "SKILL.md").is_file():
            hay.append(p / "SKILL.md")
        else:
            hay += sorted(p.glob("*/SKILL.md")) + sorted(p.glob("*/*/SKILL.md"))
    return hay


class Cerebro:
    def __init__(self, casa=None, paquete=None, idioma="en", descargar=_descargar):
        self.claude = Path(casa or Path.home()) / ".claude"
        self._paquete = Path(paquete or BASE / "cerebro.zip")
        self.idioma, self._descargar = idioma, descargar
        self._estados, self._terminado, self._corriendo = {}, False, False
        self._candado = threading.Lock()

    # ---- qué hay y qué se pondría ----
    def catalogo(self) -> dict:
        with zipfile.ZipFile(self._paquete) as z:
            return json.loads(z.read("catalogo.json"))

    def _complementos(self) -> list[Path]:
        """Carpetas de los complementos que tiene instalados (superpowers, etc.), según installed_plugins.json."""
        try:
            d = json.loads((self.claude / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
            rutas = [Path(v["installPath"]) for vs in d.get("plugins", {}).values() for v in vs if v.get("installPath")]
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            return []
        return [r for r in rutas if r.is_dir()]

    def plan(self) -> dict:
        """Revisa lo que ya tiene antes de proponer nada: sus habilidades (por carpeta y por el nombre de su SKILL.md),
        las de sus complementos y sus normas. Lo que ya tiene, aunque sea con otro nombre de carpeta, no se vuelve a poner."""
        skills = self.claude / "skills"
        nombres = {}  # carpeta de cada habilidad suya → {carpeta, name}
        for md in _skill_mds(skills):
            nombres.setdefault(md.parent.name, set()).update({md.parent.name, _nombre(md)})
        tengo = sorted(nombres)
        complementos = self._complementos()
        de_complementos = set()
        for r in complementos:
            for md in r.glob("skills/*/SKILL.md"):
                de_complementos |= {md.parent.name, _nombre(md)}
        cuenta_compl = sum(1 for r in complementos for _ in r.glob("skills/*/SKILL.md"))
        ids = [h["id"] for h in self.catalogo()["habilidades"]]
        ya = set().union(*nombres.values(), de_complementos) - {""}
        claude_md = self.claude / "CLAUDE.md"
        if not claude_md.is_file():
            normas = "nuevas"
        elif IMPORTAR in claude_md.read_text(encoding="utf-8", errors="ignore"):
            normas = "ya"
        else:
            normas = "anadir"
        return {"tiene": bool(tengo) or claude_md.is_file() or cuenta_compl > 0,
                "suyas": [c for c in tengo if not (nombres[c] & set(ids))],
                "ya_tiene": [i for i in ids if i in ya], "nuevas": [i for i in ids if i not in ya], "normas": normas,
                "revisado": {"habilidades": len(tengo), "complementos": len(complementos),
                             "de_complementos": cuenta_compl, "normas": claude_md.is_file()}}

    # ---- instalar ----
    def estado(self) -> dict:
        with self._candado:
            return {"estados": dict(self._estados), "terminado": self._terminado}

    def _poner(self, cual, estado):
        with self._candado:
            self._estados[cual] = estado

    def _normas(self) -> None:
        with zipfile.ZipFile(self._paquete) as z:
            hay = [f"normas.{i}.md" for i in (self.idioma, "en", "es") if f"normas.{i}.md" in z.namelist()]
            texto = z.read(hay[0])  # sin ninguna, IndexError → «No se pudo»
        self.claude.mkdir(parents=True, exist_ok=True)
        claude_md = self.claude / "CLAUDE.md"
        if not claude_md.is_file():
            claude_md.write_bytes(texto)
            return
        (self.claude / "nexo-normas.md").write_bytes(texto)
        suyas = claude_md.read_text(encoding="utf-8", errors="ignore")
        if IMPORTAR not in suyas:
            with open(claude_md, "a", encoding="utf-8") as f:
                f.write(("" if suyas.endswith("\n") or not suyas else "\n") + f"\n{IMPORTAR}\n")

    def instalar(self, elegidas, normas: bool) -> None:
        try:
            self._instalar(elegidas, normas)
        finally:  # pase lo que pase, la pantalla no se queda esperando
            with self._candado:
                for cual, estado in self._estados.items():
                    if estado in ("pendiente", "instalando"):
                        self._estados[cual] = "fallo"
                self._terminado = True

    def _instalar(self, elegidas, normas: bool) -> None:
        cat = {h["id"]: h for h in self.catalogo()["habilidades"]}
        ya = set(self.plan()["ya_tiene"])  # aunque llegue marcada, lo que ya tiene no se pone
        lista = [i for i in cat if i in elegidas and i not in ya]
        with self._candado:
            self._estados = {i: "pendiente" for i in lista}
            if normas:
                self._estados["normas"] = "pendiente"
            self._terminado = False
        skills = self.claude / "skills"
        skills.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(self._paquete) as z:
            nombres = z.namelist()
            for i in lista:
                self._poner(i, "instalando")
                destino = skills / i
                try:
                    if destino.exists():
                        pass  # ya tiene una con ese nombre: se queda la suya
                    elif cat[i]["origen"].startswith("descargar:"):
                        self._descargar(cat[i]["origen"].split(":", 1)[1], destino)
                    else:
                        prefijo = f"skills/{i}/"
                        for n in nombres:
                            if n.startswith(prefijo) and not n.endswith("/"):
                                ruta = (destino / n[len(prefijo):]).resolve()
                                if destino.resolve() in ruta.parents:
                                    ruta.parent.mkdir(parents=True, exist_ok=True)
                                    ruta.write_bytes(z.read(n))
                    self._poner(i, "hecho")
                except Exception:  # noqa: BLE001 (una que falle no para las demás)
                    if destino.exists() and not any(destino.rglob("SKILL.md")):
                        shutil.rmtree(destino, ignore_errors=True)  # nada a medias
                    self._poner(i, "fallo")
                time.sleep(PAUSA if self._descargar is _descargar else 0)
        if normas:
            self._poner("normas", "instalando")
            try:
                self._normas()
                self._poner("normas", "hecho")
            except Exception:  # noqa: BLE001
                self._poner("normas", "fallo")

    def empezar(self, elegidas, normas: bool) -> None:
        with self._candado:
            if self._corriendo:
                return
            self._corriendo = True

        def correr():
            try:
                self.instalar(elegidas, normas)
            finally:
                with self._candado:
                    self._corriendo = False
        threading.Thread(target=correr, daemon=True).start()
