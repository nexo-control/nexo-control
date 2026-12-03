"""Ventana del instalador: siempre cabe en la pantalla (con la escala de Windows) y sale centrada."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lanzador  # noqa: E402


def test_cabe_en_pantallas_con_escala_y_sale_centrada():
    for ancho, alto in ((1280, 720), (1366, 768), (1536, 864), (1920, 1080), (2560, 1440)):
        w, h, x, y = lanzador.medidas(ancho, alto)
        assert w <= ancho and y + h <= alto - 48 and x >= 0 and y >= 0, (ancho, alto)
        assert abs((ancho - w) - 2 * x) <= 1 and w <= 1280 and h <= 780


def test_idioma_de_windows_a_uno_de_los_tres():
    assert lanzador.idioma_windows() in ("es", "en", "pt")


def test_textos_y_audios_en_los_tres_idiomas():
    import json
    pagina = Path(lanzador.__file__).resolve().parent / "pagina"
    t = json.loads((pagina / "textos.json").read_text(encoding="utf-8"))
    assert set(t) == {"es", "en", "pt"}
    claves = {k for k in t["es"]}
    for idioma, d in t.items():
        assert set(d) == claves, idioma  # nada sin traducir
        assert len(d["pasos"]) == 10
        for pantalla, v in d.items():
            if isinstance(v, dict) and v.get("voz"):
                assert (pagina / "voz" / idioma / f"{pantalla}.mp3").is_file(), (idioma, pantalla)


def test_al_cliente_solo_va_el_programa():
    import zipfile
    import construir
    z = construir.zip_programa()
    nombres = zipfile.ZipFile(z).namelist()
    assert "iniciar.pyw" in nombres and "instalar.ps1" in nombres and "nexo/__main__.py" in nombres
    assert "docs/asistente/guia.md" in nombres and "herramientas/descargar_modelos.py" in nombres
    for prohibido in ("config.json", "sesion.json", "datos/", "pro/", "tests/", "instalador/", "docs/index.html",
                      "herramientas/preparar_vps.py", "herramientas/correos_empresas.py"):
        assert not any(n == prohibido or n.startswith(prohibido) for n in nombres), prohibido
