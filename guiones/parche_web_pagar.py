"""Pedido del dueño (03-dic-2026, noche, 2.ª vuelta): el instalador solo tras pagar (fuera los botones de descarga de la
portada), logos de pago originales en color, sellos con logo al pie (solo los ciertos: PayPal, HTTPS de Let's Encrypt,
código abierto en GitHub y cancelar cuando quieras). Los logos de las IAs en color van en docs/img/ias."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def abrir(f: Path):
    crudo = f.read_bytes().decode("utf-8")
    return crudo.replace("\r\n", "\n"), "\r\n" in crudo


def guardar(f: Path, s: str, crlf: bool):
    f.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


def cambiar(s: str, viejo: str, nuevo: str, veces: int = 1) -> str:
    assert s.count(viejo) == veces, (s.count(viejo), viejo[:90])
    return s.replace(viejo, nuevo)


F = RAIZ / "herramientas" / "web_portada.py"
s, crlf = abrir(F)

s = cambiar(s, '"proof": "Free to use at home. Pro, to reach it from anywhere: $20 to start, then $5 a month. Windows 10 and 11."',
            '"proof": "Pro: $20 to start, then $5 a month. Cancel any time. Windows 10 and 11."')
s = cambiar(s, '"proof": "Gratis para usarlo en casa. Pro, para llegar desde cualquier sitio: 20 $ al empezar y 5 $ al mes. Windows 10 y 11."',
            '"proof": "Pro: 20 $ al empezar y 5 $ al mes. Cancela cuando quieras. Windows 10 y 11."')
s = cambiar(s, '"proof": "Grátis para usar em casa. Pro, para acessar de qualquer lugar: US$ 20 para começar e US$ 5 por mês. Windows 10 e 11."',
            '"proof": "Pro: US$ 20 para começar e US$ 5 por mês. Cancele quando quiser. Windows 10 e 11."')

s = cambiar(s, '''        "inst_pasos": ["<b>Buy Pro</b> with PayPal or a card, or start with the free version.",
                       "<b>Download the installer</b>, a single file for Windows.",''',
            '''        "inst_pasos": ["<b>Buy Pro</b> with PayPal or a Visa or Mastercard card.",
                       "<b>Download the installer</b> right after paying: the button appears on the same page.",''')
s = cambiar(s, '''        "inst_pasos": ["<b>Compra Pro</b> con PayPal o con tarjeta, o empieza con la versión gratis.",
                       "<b>Descarga el instalador</b>, un único archivo para Windows.",''',
            '''        "inst_pasos": ["<b>Compra Pro</b> con PayPal o con tarjeta Visa o Mastercard.",
                       "<b>Descarga el instalador</b> nada más pagar: el botón sale en la misma página.",''')
s = cambiar(s, '''        "inst_pasos": ["<b>Compre o Pro</b> com PayPal ou cartão, ou comece com a versão grátis.",
                       "<b>Baixe o instalador</b>, um único arquivo para Windows.",''',
            '''        "inst_pasos": ["<b>Compre o Pro</b> com PayPal ou cartão Visa ou Mastercard.",
                       "<b>Baixe o instalador</b> logo depois de pagar: o botão aparece na mesma página.",''')

# Sellos (textos)
SELLOS = {
    "en": '''        "sellos": [("Payment protected", "by PayPal"), ("Encrypted website", "HTTPS · Let's Encrypt"),
                   ("Open source", "MIT license on GitHub"), ("Cancel any time", "No lock-in, from PayPal")],
''',
    "es": '''        "sellos": [("Pago protegido", "por PayPal"), ("Web cifrada", "HTTPS · Let's Encrypt"),
                   ("Código abierto", "Licencia MIT en GitHub"), ("Cancela cuando quieras", "Sin permanencia, desde PayPal")],
''',
    "pt": '''        "sellos": [("Pagamento protegido", "pelo PayPal"), ("Site criptografado", "HTTPS · Let's Encrypt"),
                   ("Código aberto", "Licença MIT no GitHub"), ("Cancele quando quiser", "Sem fidelidade, pelo PayPal")],
''',
}
for idioma, bloque in SELLOS.items():
    clave = {"en": '        "contacto_h": "Got a project?"', "es": '        "contacto_h": "¿Tienes un proyecto?"',
             "pt": '        "contacto_h": "Tem um projeto?"'}[idioma]
    s = cambiar(s, clave, bloque + clave)

s = cambiar(s, '\n\ndef _clips(nombres: list, m: str) -> str:', '''

CHECK = ('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="#0E6B76"/>'
         '<path d="m7 12.5 3.2 3.2L17 9" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
CSS_SELLOS = """
.sellos { display: flex; flex-wrap: wrap; gap: 12px; padding: 0; margin: 0 0 28px; list-style: none; }
.sello { display: flex; align-items: center; gap: 12px; background: #F4FAFB; color: #0D2530; border-radius: 14px; padding: 10px 16px 10px 14px;
  min-height: 58px; box-shadow: 0 10px 24px -16px rgba(0, 0, 0, .8); line-height: 1.25; }
.sello img, .sello svg { height: 28px; width: auto; flex: none; display: block; }
.sello b { display: block; font-size: 14px; color: #06141B; font-weight: 600; }
.sello small { display: block; font-size: 12.5px; color: #3B5A66; }
"""


def sellos(idioma: str, raiz: str) -> str:
    """Los sellos del pie: solo cosas ciertas (cobra PayPal, la web va por HTTPS de Let's Encrypt, el código es MIT)."""
    t = T[idioma]
    logos = [f'<img src="{raiz}img/sellos/paypal.svg" alt="PayPal" width="74" height="20" style="height:20px">',
             f'<img src="{raiz}img/sellos/letsencrypt.svg" alt="Let\\'s Encrypt" width="28" height="28">',
             f'<img src="{raiz}img/sellos/github.svg" alt="GitHub" width="28" height="28">', CHECK]
    return '<ul class="sellos">' + "".join(f'<li class="sello">{l}<span><b>{e(a)}</b><small>{e(b)}</small></span></li>'
                                           for l, (a, b) in zip(logos, t["sellos"])) + "</ul>"


def _clips(nombres: list, m: str) -> str:''')

# Fuera las descargas gratis de la portada
s = cambiar(s, '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["inst_comprar"])}</a><a class="btn" href="{EXE}">{e(t["inst_gratis"])}</a></div>',
            '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["inst_comprar"])}</a><a class="btn" href="pro.html">{e(t["ver_pro"])}</a></div>')
s = cambiar(s, '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="{EXE}">{e(t["inst_gratis"])}</a></div>',
            '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="#video">{e(t["cta2"])}</a></div>')
s = cambiar(s, '<div class="acciones"><a class="btn lleno" href="{EXE}">{e(t["descargar"])}</a><a class="btn" href="pro.html">{e(t["ver_pro"])}</a></div>',
            '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="pro.html">{e(t["ver_pro"])}</a></div>')

# Sellos en el pie de la portada
s = cambiar(s, '''  <div class="wrap pie-abajo">''', '''  <div class="wrap">{sellos(idioma, raiz)}</div>
  <div class="wrap pie-abajo">''')
s = cambiar(s, '<style>{CSS}</style>', '<style>{CSS}{CSS_SELLOS}</style>')
guardar(F, s, crlf)

# ---------------------------------------------------------------- página Pro
F = RAIZ / "herramientas" / "pagina_pro.py"
s, crlf = abrir(F)
s = cambiar(s, '''        "entrada": "NexoControl is free and stays free. Pro adds one thing that is hard to do yourself: reaching your PC "
                   "from your phone when you are away from home, through our server, with nothing to set up.",''',
            '''        "entrada": "With NexoControl Pro you get the program and you reach your PC from your phone when you are away "
                   "from home, through our server, with nothing to set up.",''')
s = cambiar(s, '''        "entrada": "NexoControl es gratis y lo seguirá siendo. Pro añade una cosa que cuesta hacer por tu cuenta: llegar a "
                   "tu PC desde el móvil cuando estás fuera de casa, a través de nuestro servidor y sin configurar nada.",''',
            '''        "entrada": "Con NexoControl Pro te llevas el programa y llegas a tu PC desde el móvil cuando estás fuera de casa, "
                   "a través de nuestro servidor y sin configurar nada.",''')
s = cambiar(s, '''        "entrada": "O NexoControl é grátis e vai continuar grátis. O Pro acrescenta uma coisa difícil de fazer sozinho: "
                   "acessar o seu PC pelo celular quando você está fora de casa, pelo nosso servidor, sem configurar nada.",''',
            '''        "entrada": "Com o NexoControl Pro você leva o programa e acessa o seu PC pelo celular quando está fora de casa, "
                   "pelo nosso servidor, sem configurar nada.",''')

s = cambiar(s, '''def tarjetas(t: dict) -> str:
    """Logos de cómo se puede pagar (lo que acepta el botón de PayPal), en línea para que tomen el color del texto."""
    import web_portada
    carpeta = pl.DOCS / "img" / "pago"
    logos = "".join(f'<span title="{n}">{web_portada.svg_logo(carpeta / (f + ".svg"))}</span>'
                    for f, n in (("visa", "Visa"), ("mastercard", "Mastercard"), ("paypal", "PayPal")))
    return f'<p class="tarjetas" aria-label="{escape(t["paga_con"])}">{logos}</p><p class="paga-con">{t["paga_con"]}</p>\'''',
            '''def tarjetas(t: dict, raiz: str) -> str:
    """Logos originales (en color) de cómo se puede pagar: lo que acepta el botón de PayPal."""
    logos = "".join(f'<span><img src="{raiz}img/pago/{f}.svg" alt="{n}" height="{h}" style="height:{h}px"></span>'
                    for f, n, h in (("visa", "Visa", 20), ("mastercard", "Mastercard", 30), ("paypal", "PayPal", 22)))
    return f'<p class="tarjetas">{logos}</p><p class="paga-con">{t["paga_con"]}</p>\'''')
s = cambiar(s, '''    t = TEXTO[idioma]
    lista = "".join(f"<li>{x}</li>" for x in t["lista"])''', '''    import web_portada
    t = TEXTO[idioma]
    raiz = "" if idioma == "en" else "../"
    lista = "".join(f"<li>{x}</li>" for x in t["lista"])''')
s = cambiar(s, '{tarjetas(t)}', '{tarjetas(t, raiz)}')
s = cambiar(s, '''<h2>{t["cancelar"]}</h2>
<p>{t["cancelar_txt"]}</p>
"""''', '''<h2>{t["cancelar"]}</h2>
<p>{t["cancelar_txt"]}</p>
{web_portada.sellos(idioma, raiz)}
"""''')
s = cambiar(s, '''  .tarjetas { display: flex; gap: 18px; align-items: center; margin: 0 0 8px; color: #fff; }
  .tarjetas svg { width: 42px; height: 42px; fill: currentColor; display: block; }''',
            '''  .tarjetas { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 0 0 10px; }
  .tarjetas span { display: flex; align-items: center; justify-content: center; height: 46px; min-width: 76px; padding: 0 14px;
    background: #fff; border-radius: 10px; box-shadow: 0 8px 20px -14px rgba(0, 0, 0, .9); }
  .tarjetas img { display: block; width: auto; }
  .sellos { margin-top: 40px; }''')
s = cambiar(s, '    pl.CSS = pl.CSS + CSS_EXTRA if CSS_EXTRA not in pl.CSS else pl.CSS',
            '    import web_portada\n    extra = CSS_EXTRA + web_portada.CSS_SELLOS\n    pl.CSS = pl.CSS + extra if extra not in pl.CSS else pl.CSS')
guardar(F, s, crlf)
print("hecho")
