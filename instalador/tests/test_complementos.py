"""Paso 9: las herramientas de Claude del dueño (complementos y MCP), con el Claude del cliente."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import complementos  # noqa: E402


def test_catalogo_sin_inversores_ni_cuentas_del_dueno():
    ids = [c["id"] for c in complementos.catalogo("es")]
    assert "superpowers" in ids and "claude-seo" in ids and "search-console" in ids
    assert not any(i.startswith("seed") or i == "postiz" for i in ids)
    for i in ("es", "en", "pt"):
        assert all(c["para"] for c in complementos.catalogo(i))


def test_instala_en_orden_y_ya_instalado_cuenta_como_bien():
    hechas = []

    def ejecutar(orden):
        hechas.append(orden[1:])
        if "egm@egm" in orden:
            return 1, "Error: network down"
        if "superpowers@anthropic-plugin-directory" in orden:
            return 1, "Plugin is already installed"
        return 0, "ok"
    p = complementos.PasoHerramientas(ejecutar=ejecutar, claude_exe=lambda: "claude.exe", pausa=0)
    p.instalar(["superpowers", "claude-seo", "egm", "search-console"])
    e = p.estado()
    assert e["terminado"] and e["estados"] == {"superpowers": "hecho", "claude-seo": "hecho", "egm": "fallo", "search-console": "hecho"}
    assert hechas[1][:3] == ["plugin", "marketplace", "add"] and hechas[2][1] == "install"  # primero el catálogo, luego el complemento


def test_sin_claude_no_se_queda_colgado():
    p = complementos.PasoHerramientas(ejecutar=lambda o: (0, ""), claude_exe=lambda: None, pausa=0)
    p.instalar(["superpowers"])
    assert p.estado() == {"estados": {"superpowers": "fallo"}, "terminado": True}
