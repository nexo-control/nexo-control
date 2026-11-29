"""Cada texto de la pantalla del PC existe en los tres idiomas (es, en, pt) y no queda español escrito a mano."""
import json
import re
from pathlib import Path

WEB = Path(__file__).parent.parent / "web"
IDIOMAS = ("es", "en", "pt")


def diccionarios() -> dict:
    t = (WEB / "textos.js").read_text(encoding="utf-8")
    m = re.search(r"/\*TEXTOS\*/(\{.*\})/\*FIN\*/", t, re.S)
    assert m, "textos.js debe llevar el diccionario entre /*TEXTOS*/ y /*FIN*/"
    return json.loads(m.group(1))


def claves_usadas() -> set:
    html = "".join((WEB / f).read_text(encoding="utf-8") for f in ("index.html", "movil.html", "escritorio.html", "vincular.html"))
    js = "".join((WEB / f).read_text(encoding="utf-8") for f in ("nexo.js", "movil.js", "escritorio.html", "vincular.html"))
    return (set(re.findall(r'data-t(?:-ph|-aria)?="([\w.-]+)"', html)) | set(re.findall(r'\btr\("([\w.-]+)"', js)))


def test_todas_las_claves_en_los_tres_idiomas():
    d = diccionarios()
    usadas = claves_usadas()
    assert len(usadas) > 120
    for idioma in IDIOMAS:
        faltan = sorted(usadas - set(d[idioma]))
        assert not faltan, f"{idioma}: faltan {faltan}"


def test_mismas_variables_en_cada_idioma():
    d = diccionarios()
    for clave, texto in d["es"].items():
        vars_es = set(re.findall(r"\{(\w+)\}", texto))
        for idioma in ("en", "pt"):
            assert set(re.findall(r"\{(\w+)\}", d[idioma][clave])) == vars_es, f"{idioma}.{clave}"


def test_sin_espanol_escrito_a_mano_en_el_js():
    js = (WEB / "nexo.js").read_text(encoding="utf-8")
    for frase in ["En reposo", "Te escucho", "Conectado", "Sí, hazlo", "Se renueva", "Escribiendo ", "Pídeme algo"]:
        assert frase not in js, frase


def test_sin_espanol_escrito_a_mano_en_el_movil():
    js = (WEB / "movil.js").read_text(encoding="utf-8")
    for frase in ["Toca el núcleo", "Te escucho", "Abriendo el micrófono", "Avisos activados", "Organización",
                  "No encuentro ninguna tele", "Todavía no habéis hablado", "Se renueva"]:
        assert frase not in js, frase
    html = (WEB / "movil.html").read_text(encoding="utf-8")
    assert '<script src="textos.js' in html
    for frase in ["Compartir en la tele", "Dejar de compartir", "Uso de Claude", "Activar avisos", "Ver la conversación escrita"]:
        assert frase not in html, frase


def test_las_paginas_pequenas_sin_espanol_fijo():
    for f, frases in {"escritorio.html": ["Conectando con tu ordenador", "Pantalla completa", "Calidad normal"],
                      "vincular.html": ["Vincular este móvil", "Demasiados intentos", "la tele"],
                      "tv.html": []}.items():
        t = (WEB / f).read_text(encoding="utf-8")
        assert 'lang="en"' in t, f
        for frase in frases:
            assert frase not in t, (f, frase)


def test_textos_se_puede_cargar_antes_de_vincular():
    from nexo import movil
    assert "/textos.js" in movil.PUBLICOS
