"""La portada de la web (herramientas/web_portada.py): secciones nuevas en los tres idiomas y sin medios rotos."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
import web_portada  # noqa: E402

NUEVAS = ["remoto", "crea", "avatar", "perdido", "funciones", "empezar", "seguridad", "empresa", "contacto", "ahorro", "ias"]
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
        orden = ["escenas", "vscode", "nexo", "remoto", "crea", "avatar", "perdido", "funciones", "ahorro", "ias", "video", "empezar",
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


def _texto_visible(p: str) -> str:
    p = re.sub(r"<head>.*?</head>|<script.*?</script>|<svg.*?</svg>", " ", p, flags=re.S)
    return re.sub(r"<[^>]+>", " ", p)


def test_comprar_lleva_al_pago_y_nada_de_github_para_instalar():
    for idioma in ("en", "es", "pt"):
        p = web_portada.pagina(idioma)
        assert p.count('href="pro.html#pago"') >= 3, idioma          # barra, portada y cierre
        assert 'href="#install"' not in p.split('id="install"')[0].split("<main")[1].split('class="acciones"')[1][:300]
        assert "git clone" not in p and "instalar.ps1" not in p, idioma
        instalar = p.split('id="install"')[1].split("</section>")[0]
        assert web_portada.EXE in instalar and "pro.html#pago" in instalar, idioma


def test_claude_solo_en_requisitos_y_logos():
    for idioma in ("en", "es", "pt"):
        p = web_portada.pagina(idioma)
        sin = p.split('id="ias"')[0] + p.split('id="ias"')[1].split("</section>", 1)[1]
        sin = sin.replace(web_portada.T[idioma]["inst_list"][1], "")
        assert "Claude" not in _texto_visible(sin), (idioma, [m.start() for m in re.finditer("Claude", _texto_visible(sin))][:3])


def test_logos_de_las_ias():
    for idioma in ("en", "es", "pt"):
        ias = web_portada.pagina(idioma).split('id="ias"')[1].split("</section>")[0]
        assert ias.count("<svg") == len(web_portada.IAS) >= 10, idioma
        for nombre in ("Claude", "ChatGPT", "Gemini", "Grok", "DeepSeek"):
            assert f">{nombre}<" in ias, (idioma, nombre)
        assert "<script" not in ias and "href=" not in ias.split('class="logos"')[1]


def test_mas_explicacion():
    for idioma in ("en", "es", "pt"):
        t = web_portada.T[idioma]
        assert len(t["funciones"]) >= 12 and len(t["ahorro"]) >= 4, idioma


def test_pro_da_el_instalador_al_pagar():
    import pagina_pro
    for idioma in ("en", "es", "pt"):
        c = pagina_pro.cuerpo(idioma, "cliente", "plan")
        hecho = c.split('id="hecho"')[1].split("</div></div>")[0]
        assert "InstalarNexoControl.exe" in hecho, idioma
        assert "paso 3" not in c and "step 3" not in c and "passo 3" not in c
        assert any("InstalarNexoControl.exe" in x for x in pagina_pro.TEXTO[idioma]["pasos"]), idioma
