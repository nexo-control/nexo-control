"""Lo que comparten todas las páginas de la web para buscadores y redes: iconos, tarjeta para compartir (Open Graph y
X) y datos estructurados (JSON-LD). Lo usan web_portada.py, paginas_legales.py y pagina_pro.py."""
import json
from html import escape

DOMINIO = "https://getnexocontrol.com"
REPO = "https://github.com/nexo-control/nexo-control"
X = "https://x.com/getnexocontrol"
CORREO = "hola@getnexocontrol.com"
LOCALE = {"en": "en_US", "es": "es_ES", "pt": "pt_BR"}

ICONOS = """<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">"""


def imagen(idioma: str) -> str:
    return f"{DOMINIO}/img/compartir_{idioma}.jpg"


def compartir(idioma: str, titulo: str, desc: str, url: str, tipo: str = "website") -> str:
    e = escape
    otros = "\n".join(f'<meta property="og:locale:alternate" content="{v}">' for k, v in LOCALE.items() if k != idioma)
    return f"""<meta property="og:type" content="{tipo}">
<meta property="og:site_name" content="NexoControl">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{imagen(idioma)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(titulo)}">
<meta property="og:locale" content="{LOCALE[idioma]}">
{otros}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@getnexocontrol">
<meta name="twitter:title" content="{e(titulo)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{imagen(idioma)}">"""


def organizacion() -> dict:
    return {"@type": "Organization", "@id": f"{DOMINIO}/#org", "name": "NexoControl", "url": f"{DOMINIO}/",
            "logo": f"{DOMINIO}/icon-512.png", "email": CORREO, "sameAs": [REPO, X]}


def datos(idioma: str, desc: str, portada: bool = False) -> str:
    grafo = [organizacion()]
    if portada:
        grafo += [
            {"@type": "WebSite", "@id": f"{DOMINIO}/#web", "url": f"{DOMINIO}/", "name": "NexoControl",
             "inLanguage": ["en", "es", "pt-BR"], "publisher": {"@id": f"{DOMINIO}/#org"}},
            {"@type": "SoftwareApplication", "name": "NexoControl", "url": f"{DOMINIO}/", "description": desc,
             "applicationCategory": "UtilitiesApplication", "operatingSystem": "Windows 10, Windows 11",
             "inLanguage": ["en", "es", "pt-BR"], "downloadUrl": REPO, "license": f"{REPO}/blob/main/LICENSE",
             "isAccessibleForFree": True, "screenshot": imagen(idioma),
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
             "publisher": {"@id": f"{DOMINIO}/#org"}},
        ]
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@graph": grafo}, ensure_ascii=False) + "</script>")
