"""La portada de la web (herramientas/web_portada.py): secciones nuevas en los tres idiomas y sin medios rotos."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
import web_portada  # noqa: E402

NUEVAS = ["remoto", "crea", "avatar", "perdido", "funciones", "empezar", "seguridad", "empresa", "contacto"]
VIEJAS = ["escenas", "vscode", "nexo", "video", "install", "privacidad"]


def test_mismas_claves_en_los_tres_idiomas():
    claves = {i: set(web_portada.T[i]) for i in ("en", "es", "pt")}
    assert claves["en"] == claves["es"] == claves["pt"]
    for k in web_portada.T["en"]:
        if isinstance(web_portada.T["en"][k], list):
            assert len(web_portada.T["en"][k]) == len(web_portada.T["es"][k]) == len(web_portada.T["pt"][k]), k


def test_secciones_nuevas_entre_las_de_siempre_y_en_orden():
    for idioma in ("en", "es", "pt"):
        p = web_portada.pagina(idioma)
        pos = {s: p.find(f'id="{s}"') for s in NUEVAS + VIEJAS}
        assert all(v > 0 for v in pos.values()), (idioma, [s for s, v in pos.items() if v < 0])
        orden = ["escenas", "vscode", "nexo", "remoto", "crea", "avatar", "perdido", "funciones", "video", "empezar",
                 "install", "privacidad", "seguridad", "empresa", "contacto"]
        assert [pos[s] for s in orden] == sorted(pos[s] for s in orden), idioma
        assert p.find('id="contacto"') < p.find('class="cierre"')


def test_los_medios_que_usa_existen():
    docs = RAIZ / "docs"
    for idioma in ("en", "es", "pt"):
        p = web_portada.pagina(idioma)
        base = docs / web_portada.CARPETA[idioma]
        rutas = set(re.findall(r'(?:src|poster|srcset)="([^"]*media/[^"]+)"', p))
        assert rutas, idioma
        for r in rutas:
            for trozo in r.split(","):
                f = (base / trozo.strip().split(" ")[0]).resolve()
                assert f.is_file(), (idioma, trozo)


def test_descarga_del_instalador_y_avisos_de_ia():
    for idioma in ("en", "es", "pt"):
        p = web_portada.pagina(idioma)
        assert "https://getnexocontrol.com/descargar/InstalarNexoControl.exe" in p
        assert p.count('class="nota-ia') >= 4, idioma   # el anuncio y los tres bloques de escenas hechas con IA
        assert "kie.ai" in p   # el avatar dice con qué servicio se hace y quién lo paga
