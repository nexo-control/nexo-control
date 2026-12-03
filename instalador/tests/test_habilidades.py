"""Paso 6: el cerebro de Claude del cliente. Si no tiene, se pone el nuestro; si tiene, no se toca nada suyo: solo se
completa con lo que él elija."""
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import habilidades  # noqa: E402

CATALOGO = {"grupos": {"redes": {"es": "Redes"}}, "habilidades": [
    {"id": "humanizer", "grupo": "redes", "origen": "carpeta", "para": {"es": "a"}},
    {"id": "copywriting", "grupo": "redes", "origen": "licencia:social/LICENSE", "para": {"es": "b"}},
    {"id": "web-design-guidelines", "grupo": "redes", "origen": "descargar:vercel-labs/agent-skills/skills/web-design-guidelines", "para": {"es": "c"}},
]}


@pytest.fixture
def paquete(tmp_path):
    z = tmp_path / "cerebro.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("catalogo.json", json.dumps(CATALOGO))
        f.writestr("normas.es.md", "# Normas de Nexo")
        f.writestr("skills/humanizer/SKILL.md", "nuestra humanizer")
        f.writestr("skills/humanizer/LICENSE", "MIT")
        f.writestr("skills/copywriting/SKILL.md", "copy")
        f.writestr("skills/copywriting/LICENSE", "MIT")
    return z


def nuevo(tmp_path, paquete, descargados=None):
    descargados = [] if descargados is None else descargados

    def descargar(origen, destino):
        descargados.append(origen)
        destino.mkdir(parents=True)
        (destino / "SKILL.md").write_text("bajada", encoding="utf-8")
    return habilidades.Cerebro(casa=tmp_path / "casa", paquete=paquete, idioma="es", descargar=descargar)


def test_sin_cerebro_se_pone_todo_el_nuestro(tmp_path, paquete):
    descargados = []
    c = nuevo(tmp_path, paquete, descargados)
    p = c.plan()
    assert p["tiene"] is False and p["normas"] == "nuevas" and p["suyas"] == [] and p["ya_tiene"] == []
    assert p["nuevas"] == ["humanizer", "copywriting", "web-design-guidelines"]
    c.instalar(p["nuevas"], normas=True)
    skills = tmp_path / "casa" / ".claude" / "skills"
    assert (skills / "humanizer" / "LICENSE").is_file() and (skills / "copywriting" / "SKILL.md").is_file()
    assert (skills / "web-design-guidelines" / "SKILL.md").read_text(encoding="utf-8") == "bajada"
    assert descargados == ["vercel-labs/agent-skills/skills/web-design-guidelines"]
    assert (tmp_path / "casa" / ".claude" / "CLAUDE.md").read_text(encoding="utf-8") == "# Normas de Nexo"
    e = c.estado()
    assert e["terminado"] and e["estados"] == {"humanizer": "hecho", "copywriting": "hecho", "web-design-guidelines": "hecho", "normas": "hecho"}


def test_con_cerebro_no_se_toca_nada_suyo(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    (claude / "skills" / "humanizer").mkdir(parents=True)
    (claude / "skills" / "humanizer" / "SKILL.md").write_text("la suya", encoding="utf-8")
    (claude / "skills" / "su-habilidad").mkdir()
    (claude / "skills" / "su-habilidad" / "SKILL.md").write_text("x", encoding="utf-8")
    (claude / "CLAUDE.md").write_text("Sus normas", encoding="utf-8")
    c = nuevo(tmp_path, paquete)
    p = c.plan()
    assert p["tiene"] and p["suyas"] == ["su-habilidad"] and p["ya_tiene"] == ["humanizer"]
    assert p["nuevas"] == ["copywriting", "web-design-guidelines"] and p["normas"] == "anadir"
    c.instalar(["copywriting"], normas=True)  # él quitó web-design-guidelines
    assert (claude / "skills" / "humanizer" / "SKILL.md").read_text(encoding="utf-8") == "la suya"
    assert not (claude / "skills" / "web-design-guidelines").exists()
    suyas = (claude / "CLAUDE.md").read_text(encoding="utf-8")
    assert suyas.startswith("Sus normas") and suyas.rstrip().endswith("@nexo-normas.md")
    assert (claude / "nexo-normas.md").read_text(encoding="utf-8") == "# Normas de Nexo"
    assert c.plan()["normas"] == "ya"
    c.instalar([], normas=True)  # otra vez: no se repite la línea
    assert (claude / "CLAUDE.md").read_text(encoding="utf-8").count("@nexo-normas.md") == 1


def test_sin_normas_si_el_cliente_las_quita(tmp_path, paquete):
    c = nuevo(tmp_path, paquete)
    c.instalar(["humanizer"], normas=False)
    assert not (tmp_path / "casa" / ".claude" / "CLAUDE.md").exists()
    assert "normas" not in c.estado()["estados"]


def test_si_una_descarga_falla_se_sigue_con_las_demas(tmp_path, paquete):
    def descargar(origen, destino):
        raise OSError("sin internet")
    c = habilidades.Cerebro(casa=tmp_path / "casa", paquete=paquete, idioma="es", descargar=descargar)
    c.instalar(["web-design-guidelines", "humanizer"], normas=False)
    assert c.estado()["estados"] == {"web-design-guidelines": "fallo", "humanizer": "hecho"}


def test_el_paquete_real_no_lleva_nada_personal_ni_de_inversores():
    import os
    import construir
    if os.environ.get("NEXO_CEREBRO_ZIP"):  # GitHub Actions: se revisa el paquete bajado, el que va dentro del .exe
        z = construir.cerebro_comprobado(Path(os.environ["NEXO_CEREBRO_ZIP"]))
    elif not construir.SKILLS.is_dir():
        pytest.skip("sin las habilidades del dueño ni paquete bajado")
    else:
        z = construir.zip_cerebro()
    with zipfile.ZipFile(z) as f:
        nombres = f.namelist()
        assert not any(n.startswith("skills/seed-") for n in nombres)
        assert "catalogo.json" in nombres and "normas.pt.md" in nombres
        for n in nombres:
            if n.endswith((".md", ".json", ".txt", ".py", ".js", ".mjs")):
                texto = f.read(n).decode("utf-8", "ignore")
                assert "C:\\Users\\Desktop" not in texto and "C:/Users/Desktop" not in texto, n
        cat = json.loads(f.read("catalogo.json"))
        for h in cat["habilidades"]:
            if not h["origen"].startswith("descargar:"):
                assert f"skills/{h['id']}/SKILL.md" in nombres, h["id"]
            if h["origen"] == "carpeta" or h["origen"].startswith("licencia:"):
                assert any(n.startswith(f"skills/{h['id']}/") and "LICEN" in n.upper() for n in nombres), h["id"]


def test_la_ventana_da_el_plan_en_su_idioma_e_instala(tmp_path, paquete, monkeypatch):
    import time
    import lanzador
    api = lanzador.Api()
    api._cerebro = nuevo(tmp_path, paquete)
    api._preparacion.copia_hecha = "2026-12-03_040000"
    d = api.cerebro_plan("pt")  # el catálogo de prueba solo trae «es»: no puede romperse
    assert d["copia"] is True and d["grupos"] == {"redes": "Redes"} and api._cerebro.idioma == "pt"
    assert [h["id"] for h in d["habilidades"]] == ["humanizer", "copywriting", "web-design-guidelines"]
    assert d["plan"]["tiene"] is False and d["plan"]["normas"] == "nuevas"
    api.cerebro_instalar(["humanizer"], True)
    for _ in range(100):
        if api.cerebro_estado().get("terminado"):
            break
        time.sleep(0.05)
    assert api.cerebro_estado() == {"estados": {"humanizer": "hecho", "normas": "hecho"}, "terminado": True}
    assert (tmp_path / "casa" / ".claude" / "skills" / "humanizer" / "SKILL.md").is_file()


def _skill(carpeta, nombre=None):
    carpeta.mkdir(parents=True)
    cabecera = f"---\nname: {nombre}\ndescription: x\n---\n" if nombre else ""
    (carpeta / "SKILL.md").write_text(cabecera + "la suya", encoding="utf-8")


def test_la_revision_reconoce_la_misma_habilidad_con_otro_nombre_de_carpeta(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    _skill(claude / "skills" / "mi-humanizador", "humanizer")
    p = nuevo(tmp_path, paquete).plan()
    assert p["ya_tiene"] == ["humanizer"] and p["suyas"] == [] and "humanizer" not in p["nuevas"]


def test_la_revision_cuenta_las_habilidades_de_sus_complementos(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    instalado = tmp_path / "casa" / "complemento-x"
    _skill(instalado / "skills" / "copy", "copywriting")
    _skill(instalado / "skills" / "otra")
    (claude / "plugins").mkdir(parents=True)
    (claude / "plugins" / "installed_plugins.json").write_text(json.dumps(
        {"version": 2, "plugins": {"x@tienda": [{"scope": "user", "installPath": str(instalado)}]}}), encoding="utf-8")
    p = nuevo(tmp_path, paquete).plan()
    assert p["tiene"] is True and p["ya_tiene"] == ["copywriting"]
    assert p["nuevas"] == ["humanizer", "web-design-guidelines"]
    assert p["revisado"] == {"habilidades": 0, "complementos": 1, "de_complementos": 2, "normas": False}


def test_installed_plugins_roto_no_para_la_revision(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    (claude / "plugins").mkdir(parents=True)
    (claude / "plugins" / "installed_plugins.json").write_text("{roto", encoding="utf-8")
    p = nuevo(tmp_path, paquete).plan()
    assert p["revisado"]["complementos"] == 0 and len(p["nuevas"]) == 3


def test_lo_que_ya_tiene_no_se_instala_aunque_llegue_marcado(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    _skill(claude / "skills" / "mi-humanizador", "humanizer")
    c = nuevo(tmp_path, paquete)
    c.instalar(["humanizer", "copywriting"], normas=False)
    assert not (claude / "skills" / "humanizer").exists()
    assert (claude / "skills" / "mi-humanizador" / "SKILL.md").read_text(encoding="utf-8").endswith("la suya")
    assert c.estado()["estados"] == {"copywriting": "hecho"}


def test_el_resumen_cuenta_sus_habilidades_y_sus_normas(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    _skill(claude / "skills" / "su-habilidad")
    _skill(claude / "skills" / "humanizer")
    (claude / "CLAUDE.md").write_text("Sus normas", encoding="utf-8")
    p = nuevo(tmp_path, paquete).plan()
    assert p["revisado"] == {"habilidades": 2, "complementos": 0, "de_complementos": 0, "normas": True}


def test_la_revision_mira_dentro_de_las_carpetas_sincronizadas(tmp_path, paquete):
    claude = tmp_path / "casa" / ".claude"
    _skill(claude / "skills" / "synced" / "abc_123" / "humanizer", "humanizer")
    _skill(claude / "skills" / "synced" / "abc_123" / "otra-suya", "otra-suya")
    p = nuevo(tmp_path, paquete).plan()
    assert p["ya_tiene"] == ["humanizer"] and p["suyas"] == ["otra-suya"]
    assert p["revisado"]["habilidades"] == 2
