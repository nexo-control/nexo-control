"""Empaqueta el instalador en un solo archivo con el logo de Nexo: instalador/dist/Instalar NexoControl.exe

    instalador\\.venv\\Scripts\\python instalador\\construir.py

Antes graba los audios que falten (voces.py). La ventana no abre consola de Windows (--windowed).

En GitHub Actions (NEXO_CI=1) no se graba nada ni se leen las habilidades del dueño: se usa el cerebro.zip que indique
NEXO_CEREBRO_ZIP, que tiene que dar la huella guardada en instalador/cerebro.sha256 (si no, se para). Ese zip es el mismo
que sale aquí al construir (fechas fijas, así la huella solo cambia si cambia el contenido) y se publica en
https://getnexocontrol.com/descargar/cerebro/<huella>.zip.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NOMBRE = "Instalar NexoControl"


RAIZ = AQUI.parent
# Lo ÚNICO que va al cliente (lista blanca): el programa y lo que usa al instalarse y al funcionar. Fuera queda todo
# lo del dueño: la web pública (docs/), sus herramientas (servidor, correos, redes…), el servidor Pro y las pruebas.
DENTRO = ("nexo/", "web/", "docs/asistente/", "herramientas/__init__.py", "herramientas/descargar_modelos.py", "herramientas/guardar_clave.py",
          "iniciar.pyw", "instalar.ps1", "desinstalar.ps1", "requirements.txt", "instrucciones.md", "nexo_cli.py",
          "LICENSE", "README.md")


def zip_programa() -> Path:
    """programa.zip con los ficheros del programa que están en git (así nunca entra config.json, datos/ ni secretos)."""
    import zipfile
    lista = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.splitlines()
    ficheros = [f for f in lista if f.startswith(DENTRO) and (RAIZ / f).is_file()]
    destino = AQUI / "build" / "programa.zip"
    destino.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ficheros:
            z.write(RAIZ / f, f)
    print(f"programa.zip: {len(ficheros)} ficheros, {destino.stat().st_size / 1e6:.1f} MB")
    return destino


CEREBRO = AQUI / "cerebro"
SKILLS = Path.home() / ".claude" / "skills"
TEXTO = (".md", ".json", ".txt", ".py", ".js", ".mjs", ".ts", ".sh", ".ps1", ".yaml", ".yml", ".html", ".css", ".csv", ".toml")
NUNCA = {"__pycache__", ".git", "node_modules", ".venv"}
HUELLA = AQUI / "cerebro.sha256"
FECHA_FIJA = (2026, 1, 1, 0, 0, 0)


def poner(z, nombre: str, datos: bytes) -> None:
    """Mete un fichero en el zip con fecha y permisos fijos, para que el mismo contenido dé siempre el mismo zip."""
    import zipfile
    info = zipfile.ZipInfo(nombre, FECHA_FIJA)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, datos)


def cerebro_comprobado(zip_bajado: Path, huella: Path = HUELLA) -> Path:
    """El cerebro.zip bajado en GitHub Actions, solo si da la huella guardada en el repositorio."""
    esperada = huella.read_text(encoding="utf-8").split()[0]
    real = hashlib.sha256(Path(zip_bajado).read_bytes()).hexdigest()
    if real != esperada:
        raise SystemExit(f"cerebro.zip no coincide con {huella.name}: {real} en vez de {esperada}")
    return Path(zip_bajado)


def zip_cerebro() -> Path:
    """cerebro.zip: catálogo, normas es/en/pt y las habilidades del catálogo sacadas de ~/.claude/skills del dueño, cada una
    con su licencia. Las rutas de su carpeta de usuario se cambian por %USERPROFILE%. Las «descargar:» no van: se bajan
    de su repositorio al instalar."""
    import json
    import zipfile
    subprocess.run([sys.executable, str(CEREBRO / "hacer_catalogo.py")], check=True)
    cat = json.loads((CEREBRO / "catalogo.json").read_text(encoding="utf-8"))
    casa = str(Path.home())
    rutas = (casa, casa.replace("\\", "/"), casa.replace("\\", "\\\\"))
    destino = AQUI / "build" / "cerebro.zip"
    destino.parent.mkdir(exist_ok=True)
    n = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        poner(z, "catalogo.json", (CEREBRO / "catalogo.json").read_bytes())
        for idioma in ("es", "en", "pt"):
            poner(z, f"normas.{idioma}.md", (CEREBRO / f"normas.{idioma}.md").read_bytes())
        for h in cat["habilidades"]:
            origen = h["origen"]
            if origen.startswith("descargar:"):
                continue
            carpeta = SKILLS / h["id"]
            if origen == "anthropic":  # las de claude.ai: skills/synced/<cuenta>/<id> (la copia más completa)
                hay = sorted(SKILLS.glob(f"synced/*/{h['id']}"), key=lambda c: -sum(1 for _ in c.rglob("*")))
                carpeta = hay[0]
            for f in sorted(carpeta.rglob("*")):
                if not f.is_file() or NUNCA & set(f.relative_to(carpeta).parts):
                    continue
                nombre = f"skills/{h['id']}/{f.relative_to(carpeta).as_posix()}"
                if f.suffix.lower() in TEXTO:
                    texto = f.read_text(encoding="utf-8", errors="surrogateescape")
                    for r in rutas:
                        texto = texto.replace(r, "%USERPROFILE%")
                    poner(z, nombre, texto.encode("utf-8", errors="surrogateescape"))
                else:
                    poner(z, nombre, f.read_bytes())
                n += 1
            if origen.startswith("licencia:"):
                lic = origen.split(":", 1)[1]
                fuente = CEREBRO / lic[1:] if lic.startswith("@") else SKILLS / lic
                if f"skills/{h['id']}/{Path(lic).name}" not in z.namelist():  # la que ya la trae en su carpeta
                    poner(z, f"skills/{h['id']}/{Path(lic).name}", fuente.read_bytes())
    HUELLA.write_text(hashlib.sha256(destino.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    print(f"cerebro.zip: {len(cat['habilidades'])} habilidades, {n} ficheros, {destino.stat().st_size / 1e6:.1f} MB")
    return destino


def main() -> int:
    en_ci = os.environ.get("NEXO_CI") == "1"
    if not en_ci:
        r = subprocess.run([sys.executable, str(AQUI / "voces.py")])
        if r.returncode:
            return r.returncode
    programa = zip_programa()
    cerebro = cerebro_comprobado(Path(os.environ["NEXO_CEREBRO_ZIP"])) if en_ci else zip_cerebro()
    orden = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
             "--name", NOMBRE, "--icon", str(AQUI / "pagina" / "nexo.ico"),
             "--add-data", f"{AQUI / 'pagina'};pagina", "--add-data", f"{programa};.", "--add-data", f"{cerebro};.",
             "--paths", str(AQUI.parent), "--hidden-import", "nexo.copia_seguridad", "--hidden-import", "nexo.perfil", "--hidden-import", "nexo.secreto", "--hidden-import", "nexo.altas",  # la copia vive en el programa
             "--exclude-module", "kokoro_onnx", "--exclude-module", "onnxruntime", "--exclude-module", "numpy",
             "--distpath", str(AQUI / "dist"), "--workpath", str(AQUI / "build"), "--specpath", str(AQUI / "build"),
             str(AQUI / "lanzador.py")]
    r = subprocess.run(orden)
    exe = AQUI / "dist" / f"{NOMBRE}.exe"
    if r.returncode or not exe.exists():
        print("No se ha podido construir")
        return 1
    print(f"Listo: {exe} ({exe.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
