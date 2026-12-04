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
        orden = ["escenas", "vscode", "nexo", "remoto", "crea", "avatar", "perdido", "ias", "video", "empezar",
                 "install", "privacidad", "seguridad", "empresa", "contacto"]
        assert [pos[s] for s in orden] == sorted(pos[s] for s in orden), idioma
        assert p.find('id="contacto"') < p.find('class="cierre"')
        # el dueño (03-dic): «Todo en uno» y «Lo que te ahorras» van lo último de todo, tras el cierre
        assert p.find('class="cierre"') < p.find('id="funciones"') < p.find('id="ahorro"') < p.find('</main>')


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
        assert "InstalarNexoControl.exe" not in p, idioma   # el instalador solo se da tras pagar (página Pro)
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
        assert "pro.html#pago" in instalar, idioma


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
        assert c.count("InstalarNexoControl.exe") == 1, idioma   # solo en lo que sale tras pagar


def test_logos_de_ias_en_color_y_sellos_en_el_pie():
    for f in ("claude", "gemini", "deepseek", "nvidia", "huggingface", "cloudflare"):
        assert "#" in (RAIZ / "docs" / "img" / "ias" / f"{f}.svg").read_text(encoding="utf-8"), f   # con sus colores
    for idioma in ("en", "es", "pt"):
        pie = web_portada.pagina(idioma).split("<footer>")[1]
        assert pie.count('class="sello"') == 4, idioma
        for logo in ("paypal", "letsencrypt", "github"):
            assert f"img/sellos/{logo}.svg" in pie, (idioma, logo)


def test_pago_con_logos_originales_y_sellos():
    import pagina_pro
    for idioma, raiz in (("en", ""), ("es", "../"), ("pt", "../")):
        c = pagina_pro.cuerpo(idioma, "cliente", "plan")
        for logo in ("visa", "mastercard", "paypal"):
            assert f'src="{raiz}img/pago/{logo}.svg"' in c, (idioma, logo)
        assert c.count('class="sello"') == 4, idioma
        assert "gratis" not in pagina_pro.TEXTO[idioma]["entrada"].lower() and "free" not in pagina_pro.TEXTO[idioma]["entrada"].lower()
    for f in ("visa", "mastercard", "paypal"):
        t = (RAIZ / "docs" / "img" / "pago" / f"{f}.svg").read_text(encoding="utf-8")
        assert "<script" not in t and "#" in t, f


OFERTA = {"en": "March 3", "es": "3 de marzo", "pt": "3 de março"}   # precio de lanzamiento del programa hasta esa fecha
VIEJO = {"en": ("first 3 months",), "es": ("3 primeros meses",), "pt": ("3 primeiros meses",)}


def test_oferta_junto_a_cada_boton_de_comprar():
    for idioma in ("en", "es", "pt"):
        p = web_portada.pagina(idioma)
        assert p.count('class="oferta"') >= 3, idioma
        # el dueño (03-dic): arriba nada de comprar ni precio; primero que vean todo
        cabezal = p[:p.find("</section>", p.find('class="portada"'))]
        assert 'class="oferta"' not in cabezal and "pro.html#pago" not in cabezal, idioma
        assert 'href="#video"' in cabezal, idioma
        assert p.count("btn lleno destacado") >= 3, idioma
        assert OFERTA[idioma] in p, idioma


def test_el_precio_viejo_no_queda_en_ningun_sitio():
    import pagina_faq, pagina_pro, paginas_legales
    textos = [(RAIZ / "web" / "configurar.html").read_text(encoding="utf-8"),
              (RAIZ / "herramientas" / "pagina_guia.py").read_text(encoding="utf-8"),
              (RAIZ / "herramientas" / "paginas_legales.py").read_text(encoding="utf-8"),
              (RAIZ / "herramientas" / "pagina_faq.py").read_text(encoding="utf-8")]
    for idioma in ("en", "es", "pt"):
        textos += [web_portada.pagina(idioma), pagina_pro.cuerpo(idioma, "c", "p")]
        for viejo in VIEJO[idioma]:
            assert not any(viejo in t for t in textos), (idioma, viejo)
        assert OFERTA[idioma] in pagina_pro.cuerpo(idioma, "c", "p"), idioma
