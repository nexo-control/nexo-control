"""Lo que comparten todas las páginas de la web para buscadores y redes: iconos, tarjeta para compartir (Open Graph y
X) y datos estructurados (JSON-LD). Lo usan web_portada.py, paginas_legales.py y pagina_pro.py."""
import json
from html import escape

DOMINIO = "https://getnexocontrol.com"
REPO = "https://github.com/nexo-control/nexo-control"
X = "https://x.com/getnexocontrol"
FACEBOOK = "https://www.facebook.com/people/NexoControl/61597019523471/"
ALTERNATIVETO = "https://alternativeto.net/software/nexocontrol/"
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
            "logo": f"{DOMINIO}/icon-512.png", "email": CORREO, "sameAs": [REPO, X, FACEBOOK, ALTERNATIVETO]}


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


ICONO_X = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18.9 2H22l-7.6 8.7L23 22h-6.8l-5.3-6.9L4.8 22H1.7l8.1-9.3L1 2h7l4.8 6.3L18.9 2Zm-1.2 18h1.7L7.4 3.9H5.6L17.7 20Z"/></svg>'
ICONO_FACEBOOK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M24 12.07C24 5.4 18.63 0 12 0S0 5.4 0 12.07C0 18.1 4.39 23.1 10.13 24v-8.44H7.08v-3.49h3.05V9.41c0-3.02 1.79-4.69 4.53-4.69 1.31 0 2.68.24 2.68.24v2.97h-1.51c-1.49 0-1.96.93-1.96 1.89v2.25h3.33l-.53 3.49h-2.8V24C19.61 23.1 24 18.1 24 12.07Z"/></svg>'
ICONO_LINKEDIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5ZM3 9.5h4V21H3V9.5Zm7 0h3.8v1.6h.06c.53-1 1.83-2.06 3.77-2.06 4.03 0 4.77 2.65 4.77 6.1V21h-4v-5.1c0-1.22-.02-2.78-1.7-2.78-1.7 0-1.96 1.33-1.96 2.7V21h-4V9.5Z"/></svg>'


def redes_enlaces() -> list:
    """(nombre, url, icono) de las redes que existen. Instagram y Facebook se añaden cuando estén abiertas."""
    # LinkedIn: solo el perfil personal del dueño (su nombre está en la lista privada): no va en la web
    return [("X", X, ICONO_X), ("Facebook", FACEBOOK, ICONO_FACEBOOK)]
