"""Análisis del ordenador del cliente (paso 2 del instalador): cada comprobación devuelve un resultado que la página
pinta con los textos de su idioma, y el resumen dice qué hay que instalar."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analisis  # noqa: E402

PAGINA = Path(analisis.__file__).resolve().parent / "pagina"


@pytest.fixture
def pc_vacio(tmp_path, monkeypatch):
    """Un Windows sin nada instalado: carpetas de usuario vacías y ningún programa en el PATH."""
    for v in ("LOCALAPPDATA", "APPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        (tmp_path / v).mkdir()
        monkeypatch.setenv(v, str(tmp_path / v))
    (tmp_path / "casa").mkdir()
    monkeypatch.setattr(analisis, "CASA", tmp_path / "casa")
    monkeypatch.setattr(analisis, "_which", lambda nombre: None)
    return tmp_path


def test_cada_comprobacion_da_un_resultado_valido_en_este_pc():
    for c in analisis.COMPROBACIONES:
        r = analisis.comprobar(c)
        assert r["id"] == c and r["grupo"] in analisis.GRUPOS
        assert r["estado"] in ("bien", "aviso", "falta"), r
        assert isinstance(r["datos"], dict)
        json.dumps(r)  # viaja a la página


def test_comprobacion_desconocida_no_rompe():
    r = analisis.comprobar("no-existe")
    assert r["estado"] == "aviso"


def test_sin_programas_dice_que_faltan(pc_vacio):
    for c in ("vscode", "claude", "python", "git", "node", "ffmpeg", "cerebro"):
        assert analisis.comprobar(c)["estado"] == "falta", c
    assert analisis.comprobar("ias")["datos"]["lista"] == ""


def test_encuentra_vscode_su_version_y_la_extension_de_claude(pc_vacio):
    app = pc_vacio / "LOCALAPPDATA" / "Programs" / "Microsoft VS Code"
    (app / "resources" / "app").mkdir(parents=True)
    (app / "Code.exe").write_bytes(b"")
    (app / "resources" / "app" / "package.json").write_text('{"version": "1.106.2"}', encoding="utf-8")
    ext = pc_vacio / "casa" / ".vscode" / "extensions"
    (ext / "anthropic.claude-code-2.1.5-win32-x64").mkdir(parents=True)
    (ext / "github.copilot-chat-0.30.0").mkdir()
    r = analisis.comprobar("vscode")
    assert r["estado"] == "bien" and r["datos"]["version"] == "1.106.2"
    c = analisis.comprobar("claude")
    assert c["estado"] == "bien" and c["datos"]["version"] == "2.1.5"
    assert "GitHub Copilot" in analisis.comprobar("ias")["datos"]["lista"]


def test_ias_instaladas_se_reconocen(pc_vacio):
    (pc_vacio / "LOCALAPPDATA" / "Packages" / "OpenAI.ChatGPT-Desktop_2p2nqsd0c76g0").mkdir(parents=True)
    (pc_vacio / "LOCALAPPDATA" / "Programs" / "Ollama").mkdir(parents=True)
    (pc_vacio / "LOCALAPPDATA" / "Programs" / "Ollama" / "ollama.exe").write_bytes(b"")
    lista = analisis.comprobar("ias")["datos"]["lista"]
    assert "ChatGPT" in lista and "Ollama" in lista


def test_cerebro_que_ya_existe_se_cuenta(pc_vacio):
    claude = pc_vacio / "casa" / ".claude"
    (claude / "skills" / "una").mkdir(parents=True)
    (claude / "skills" / "otra").mkdir()
    (claude / "CLAUDE.md").write_text("normas", encoding="utf-8")
    r = analisis.comprobar("cerebro")
    assert r["estado"] == "bien" and r["datos"]["habilidades"] == 2


def test_memoria_y_disco_justos_dan_aviso(monkeypatch):
    monkeypatch.setattr(analisis, "_memoria_gb", lambda: 4.0)
    assert analisis.comprobar("memoria")["estado"] == "aviso"
    monkeypatch.setattr(analisis, "_memoria_gb", lambda: 16.0)
    assert analisis.comprobar("memoria")["estado"] == "bien"
    monkeypatch.setattr(analisis, "_disco_libre_gb", lambda: 6.0)
    assert analisis.comprobar("disco")["estado"] == "aviso"


def test_resumen_dice_que_falta_instalar():
    res = [{"id": "vscode", "estado": "falta"}, {"id": "git", "estado": "bien"}, {"id": "memoria", "estado": "aviso"},
           {"id": "ias", "estado": "bien"}, {"id": "cerebro", "estado": "falta"}]
    r = analisis.resumen(res)
    assert r["instalar"] == ["vscode", "cerebro"] and r["avisos"] == ["memoria"]


def test_textos_de_cada_comprobacion_en_los_tres_idiomas():
    t = json.loads((PAGINA / "textos.json").read_text(encoding="utf-8"))
    for idioma in ("es", "en", "pt"):
        items = t[idioma]["informe"]["items"]
        grupos = t[idioma]["informe"]["grupos"]
        assert set(grupos) == set(analisis.GRUPOS), idioma
        for c in analisis.COMPROBACIONES:
            assert c in items and items[c]["nombre"], (idioma, c)
            for estado in ("bien", "aviso", "falta"):
                assert estado in items[c], (idioma, c, estado)


def test_nombres_de_procesador_y_grafica_limpios():
    assert analisis.limpio("Intel(R) Core(TM) i7-4790 CPU @ 3.60GHz") == "Intel Core i7-4790"
    assert analisis.limpio("AMD Ryzen 7 5800X 8-Core Processor            ") == "AMD Ryzen 7 5800X 8-Core"
    assert analisis.limpio("Intel(R) HD Graphics 4600") == "Intel HD Graphics 4600"
