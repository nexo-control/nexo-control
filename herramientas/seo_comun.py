"""Lo que comparten todas las páginas de la web para buscadores y redes: iconos, tarjeta para compartir (Open Graph y
X) y datos estructurados (JSON-LD). Lo usan web_portada.py, paginas_legales.py y pagina_pro.py."""
import json
from html import escape

DOMINIO = "https://getnexocontrol.com"
REPO = "https://github.com/nexo-control/nexo-control"
X = "https://x.com/getnexocontrol"
FACEBOOK = "https://www.facebook.com/people/NexoControl/61597019523471/"
INSTAGRAM = "https://www.instagram.com/vsnexocontrol/"
BLUESKY = "https://bsky.app/profile/getnexocontrol.com"
YOUTUBE = "https://www.youtube.com/@getnexocontrol"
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
            "logo": f"{DOMINIO}/icon-512.png", "email": CORREO, "sameAs": [REPO, X, INSTAGRAM, YOUTUBE, BLUESKY, FACEBOOK, ALTERNATIVETO]}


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
ICONO_INSTAGRAM = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.16c3.2 0 3.58 0 4.85.07 1.17.05 1.8.25 2.23.41.56.22.96.48 1.38.9.42.42.68.82.9 1.38.16.42.36 1.06.41 2.23.06 1.27.07 1.65.07 4.85s0 3.58-.07 4.85c-.05 1.17-.25 1.8-.41 2.23-.22.56-.48.96-.9 1.38-.42.42-.82.68-1.38.9-.42.16-1.06.36-2.23.41-1.27.06-1.65.07-4.85.07s-3.58 0-4.85-.07c-1.17-.05-1.8-.25-2.23-.41a3.7 3.7 0 0 1-1.38-.9 3.7 3.7 0 0 1-.9-1.38c-.16-.42-.36-1.06-.41-2.23C2.17 15.58 2.16 15.2 2.16 12s0-3.58.07-4.85c.05-1.17.25-1.8.41-2.23.22-.56.48-.96.9-1.38.42-.42.82-.68 1.38-.9.42-.16 1.06-.36 2.23-.41C8.42 2.17 8.8 2.16 12 2.16ZM12 0C8.74 0 8.33 0 7.05.07 5.78.13 4.9.33 4.14.63a5.9 5.9 0 0 0-2.13 1.38A5.9 5.9 0 0 0 .63 4.14C.33 4.9.13 5.78.07 7.05 0 8.33 0 8.74 0 12s0 3.67.07 4.95c.06 1.27.26 2.15.56 2.91.3.79.72 1.46 1.38 2.13a5.9 5.9 0 0 0 2.13 1.38c.76.3 1.64.5 2.91.56C8.33 24 8.74 24 12 24s3.67 0 4.95-.07c1.27-.06 2.15-.26 2.91-.56a5.9 5.9 0 0 0 2.13-1.38 5.9 5.9 0 0 0 1.38-2.13c.3-.76.5-1.64.56-2.91.06-1.28.07-1.69.07-4.95s0-3.67-.07-4.95c-.06-1.27-.26-2.15-.56-2.91a5.9 5.9 0 0 0-1.38-2.13A5.9 5.9 0 0 0 19.86.63C19.1.33 18.22.13 16.95.07 15.67 0 15.26 0 12 0Zm0 5.84a6.16 6.16 0 1 0 0 12.32 6.16 6.16 0 0 0 0-12.32ZM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8Zm6.4-11.85a1.44 1.44 0 1 0 0 2.88 1.44 1.44 0 0 0 0-2.88Z"/></svg>'
ICONO_BLUESKY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M5.2 3.3C7.9 5.4 10.9 9.5 12 11.8c1.1-2.3 4.1-6.4 6.8-8.5 2-1.5 5.2-2.6 5.2 1 0 .7-.4 6-.6 6.9-.8 3-3.8 3.7-6.5 3.3 4.7.8 5.9 3.4 3.3 6.1-4.9 5-7.1-1.3-7.6-2.9l-.6-1.8-.6 1.8c-.5 1.6-2.7 7.9-7.6 2.9-2.6-2.7-1.4-5.3 3.3-6.1-2.7.4-5.7-.3-6.5-3.3C.4 10.3 0 5 0 4.3c0-3.6 3.2-2.5 5.2-1Z"/></svg>'
ICONO_YOUTUBE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8ZM9.6 15.6V8.4l6.3 3.6-6.3 3.6Z"/></svg>'
ICONO_LINKEDIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5ZM3 9.5h4V21H3V9.5Zm7 0h3.8v1.6h.06c.53-1 1.83-2.06 3.77-2.06 4.03 0 4.77 2.65 4.77 6.1V21h-4v-5.1c0-1.22-.02-2.78-1.7-2.78-1.7 0-1.96 1.33-1.96 2.7V21h-4V9.5Z"/></svg>'


def redes_enlaces() -> list:
    """(nombre, url, icono) de las redes que existen. Instagram y Facebook se añaden cuando estén abiertas."""
    # LinkedIn: solo el perfil personal del dueño (su nombre está en la lista privada): no va en la web
    return [("Instagram", INSTAGRAM, ICONO_INSTAGRAM), ("YouTube", YOUTUBE, ICONO_YOUTUBE), ("X", X, ICONO_X), ("Bluesky", BLUESKY, ICONO_BLUESKY), ("Facebook", FACEBOOK, ICONO_FACEBOOK)]
