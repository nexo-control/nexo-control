"""Copia de seguridad de VS Code y del cerebro de Claude antes de tocar nada, y restaurarla tal cual (punto 14)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import copia  # noqa: E402


@pytest.fixture
def pc(tmp_path):
    casa, appdata = tmp_path / "casa", tmp_path / "appdata"
    user = appdata / "Code" / "User"
    (user / "snippets").mkdir(parents=True)
    (user / "settings.json").write_text('{"tema": "suyo"}', encoding="utf-8")
    (user / "snippets" / "py.json").write_text("{}", encoding="utf-8")
    (user / "globalStorage").mkdir()
    (user / "globalStorage" / "grande.bin").write_bytes(b"x" * 10)
    ext = casa / ".vscode" / "extensions"
    (ext / "ms-python.python-2025.1.0").mkdir(parents=True)
    claude = casa / ".claude"
    (claude / "skills" / "suya").mkdir(parents=True)
    (claude / "skills" / "suya" / "SKILL.md").write_text("suya", encoding="utf-8")
    (claude / "CLAUDE.md").write_text("sus normas", encoding="utf-8")
    (claude / "projects" / "conv").mkdir(parents=True)
    (claude / "projects" / "conv" / "a.jsonl").write_text("charla", encoding="utf-8")
    (casa / ".claude.json").write_text('{"suyo": true}', encoding="utf-8")
    return {"casa": casa, "appdata": appdata, "base": tmp_path / "copias", "user": user, "ext": ext, "claude": claude}


def hacer(pc, momento="2026-12-03_0400"):
    return copia.hacer(casa=pc["casa"], appdata=pc["appdata"], base=pc["base"], momento=momento)


def test_sin_vscode_ni_cerebro_no_hay_nada_que_copiar(tmp_path):
    r = copia.hacer(casa=tmp_path / "c", appdata=tmp_path / "a", base=tmp_path / "b", momento="x")
    assert r is None


def test_copia_lo_suyo_sin_las_conversaciones_ni_lo_pesado(pc):
    r = hacer(pc)
    carpeta = Path(r["carpeta"])
    assert (carpeta / "vscode" / "settings.json").read_text(encoding="utf-8") == '{"tema": "suyo"}'
    assert (carpeta / "vscode" / "snippets" / "py.json").is_file()
    assert not (carpeta / "vscode" / "globalStorage").exists()
    assert (carpeta / "claude" / "CLAUDE.md").is_file() and (carpeta / "claude" / "skills" / "suya" / "SKILL.md").is_file()
    assert not (carpeta / "claude" / "projects").exists()
    assert (carpeta / "claude.json").is_file()
    assert r["extensiones"] == ["ms-python.python-2025.1.0"]
    assert json.loads((carpeta / "copia.json").read_text(encoding="utf-8"))["extensiones"] == r["extensiones"]
    assert copia.ultima(pc["base"])["carpeta"] == r["carpeta"]


def test_restaurar_deja_todo_como_estaba_y_respeta_las_conversaciones(pc):
    r = hacer(pc)
    # lo que haría Nexo después: cambiar ajustes, añadir habilidades, normas y una extensión, y el cliente sigue charlando
    (pc["user"] / "settings.json").write_text('{"tema": "nexo"}', encoding="utf-8")
    (pc["user"] / "mcp.json").write_text("{}", encoding="utf-8")
    (pc["claude"] / "skills" / "de-nexo").mkdir()
    (pc["claude"] / "CLAUDE.md").write_text("normas de nexo", encoding="utf-8")
    (pc["claude"] / "projects" / "conv" / "b.jsonl").write_text("nueva", encoding="utf-8")
    (pc["ext"] / "anthropic.claude-code-2.1.5-win32-x64").mkdir()
    (pc["casa"] / ".claude.json").write_text('{"de_nexo": true}', encoding="utf-8")
    quitadas = []
    copia.restaurar(r["carpeta"], casa=pc["casa"], appdata=pc["appdata"], quitar_extension=quitadas.append)

    assert (pc["user"] / "settings.json").read_text(encoding="utf-8") == '{"tema": "suyo"}'
    assert not (pc["user"] / "mcp.json").exists()
    assert (pc["user"] / "globalStorage" / "grande.bin").is_file()  # lo pesado no se copió y no se toca
    assert not (pc["claude"] / "skills" / "de-nexo").exists()
    assert (pc["claude"] / "CLAUDE.md").read_text(encoding="utf-8") == "sus normas"
    assert (pc["claude"] / "projects" / "conv" / "b.jsonl").is_file()  # sus conversaciones se quedan
    assert json.loads((pc["casa"] / ".claude.json").read_text(encoding="utf-8")) == {"suyo": True}
    assert quitadas == ["anthropic.claude-code"]


def test_id_de_extension_sin_version():
    assert copia.id_extension("anthropic.claude-code-2.1.334-win32-x64") == "anthropic.claude-code"
    assert copia.id_extension("github.copilot-chat-0.33.4") == "github.copilot-chat"
    assert copia.id_extension("ms-python.python-2025.1.0") == "ms-python.python"


def test_un_fichero_bloqueado_no_tira_la_copia_y_al_restaurar_no_se_borra(pc, monkeypatch):
    (pc["claude"] / "state").mkdir()
    (pc["claude"] / "state" / "bloqueado.db").write_text("en uso", encoding="utf-8")
    (pc["claude"] / "state" / "libre.json").write_text("{}", encoding="utf-8")
    copiar = copia.shutil.copy2

    def copy2(origen, destino, **kw):
        if Path(origen).name == "bloqueado.db":
            raise PermissionError("en uso por otro programa")
        return copiar(origen, destino, **kw)
    monkeypatch.setattr(copia.shutil, "copy2", copy2)
    r = hacer(pc)
    assert r is not None and r["no_copiados"] == ["claude/state/bloqueado.db"]
    assert (Path(r["carpeta"]) / "claude" / "state" / "libre.json").is_file()
    monkeypatch.setattr(copia.shutil, "copy2", copiar)
    copia.restaurar(r["carpeta"], casa=pc["casa"], appdata=pc["appdata"], quitar_extension=lambda i: None)
    assert (pc["claude"] / "state" / "bloqueado.db").read_text(encoding="utf-8") == "en uso"  # no se pierde
    assert (pc["claude"] / "state" / "libre.json").is_file()
