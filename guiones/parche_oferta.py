"""Oferta pedida por el dueño (03-dic-2026): 20 $ los 3 primeros meses y después 5 $ al mes (plan de PayPal con ciclo de
prueba de 3 meses). Etiqueta de oferta junto a cada «Comprar», botón destacado, y el precio nuevo en todas partes."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def editar(ruta: str, cambios: list) -> None:
    f = RAIZ / ruta
    crudo = f.read_bytes().decode("utf-8")
    crlf = "\r\n" in crudo
    s = crudo.replace("\r\n", "\n")
    for viejo, nuevo, *veces in cambios:
        n = veces[0] if veces else 1
        assert s.count(viejo) == n, (ruta, s.count(viejo), viejo[:80])
        s = s.replace(viejo, nuevo)
    f.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# Portada
editar("herramientas/web_portada.py", [
    ('"proof": "Pro: $20 to start, then $5 a month. Cancel any time. Windows 10 and 11."',
     '"proof": "Cancel any time. Windows 10 and 11.",\n        "oferta_eti": "Offer", "oferta_txt": "$20 for the first 3 months, then $5 a month"'),
    ('"proof": "Pro: 20 $ al empezar y 5 $ al mes. Cancela cuando quieras. Windows 10 y 11."',
     '"proof": "Cancela cuando quieras. Windows 10 y 11.",\n        "oferta_eti": "Oferta", "oferta_txt": "20 $ los 3 primeros meses, después 5 $ al mes"'),
    ('"proof": "Pro: US$ 20 para começar e US$ 5 por mês. Cancele quando quiser. Windows 10 e 11."',
     '"proof": "Cancele quando quiser. Windows 10 e 11.",\n        "oferta_eti": "Oferta", "oferta_txt": "US$ 20 nos 3 primeiros meses, depois US$ 5 por mês"'),
    ('    x = secciones_nuevas(idioma, raiz)\n',
     '    x = secciones_nuevas(idioma, raiz)\n'
     '    oferta = f\'<p class="oferta"><span>{e(t["oferta_eti"])}</span>{e(t["oferta_txt"])}</p>\'\n'),
    ('<div class="acciones"><a class="btn lleno" href="pro.html#pago">',
     '{oferta}<div class="acciones"><a class="btn lleno destacado" href="pro.html#pago">', 4),
    ('#contacto { min-height: auto; padding-bottom: 40px; }\n', '''#contacto { min-height: auto; padding-bottom: 40px; }
.oferta { display: inline-flex; align-items: center; gap: 10px; margin: 0 0 16px; padding: 5px 14px 5px 5px; border-radius: 999px;
  background: rgba(245, 180, 74, .1); border: 1px solid rgba(245, 180, 74, .45); color: #fff; font-size: 15px; line-height: 1.3; }
.oferta span { flex: none; background: var(--ambar); color: var(--abisal); font-weight: 700; border-radius: 999px; padding: 3px 11px;
  font-size: 12.5px; letter-spacing: .06em; text-transform: uppercase; }
.btn.destacado { min-height: 54px; padding: 14px 30px; font-size: 17px;
  box-shadow: 0 0 0 4px rgba(127, 231, 242, .14), 0 18px 40px -16px rgba(127, 231, 242, .85); }
.btn.destacado:hover { box-shadow: 0 0 0 5px rgba(127, 231, 242, .2), 0 22px 46px -16px rgba(127, 231, 242, .95); }
'''),
    ('"<b>Buy Pro</b> with PayPal or a Visa or Mastercard card."',
     '"<b>Buy Pro</b> with PayPal or a Visa or Mastercard card: $20 for the first 3 months, then $5 a month."'),
    ('"<b>Compra Pro</b> con PayPal o con tarjeta Visa o Mastercard."',
     '"<b>Compra Pro</b> con PayPal o con tarjeta Visa o Mastercard: 20 $ los 3 primeros meses y después 5 $ al mes."'),
    ('"<b>Compre o Pro</b> com PayPal ou cartão Visa ou Mastercard."',
     '"<b>Compre o Pro</b> com PayPal ou cartão Visa ou Mastercard: US$ 20 nos 3 primeiros meses e depois US$ 5 por mês."'),
])

# Página Pro
editar("herramientas/pagina_pro.py", [
    ('PRECIO = {"en": "$20 to start, then $5 a month", "es": "20 $ al empezar y 5 $ al mes", "pt": "US$ 20 para começar e US$ 5 por mês"}',
     'OFERTA = {"en": "Offer", "es": "Oferta", "pt": "Oferta"}\n'
     'PRECIO = {"en": "$20 for the first 3 months", "es": "20 $ los 3 primeros meses", "pt": "US$ 20 nos 3 primeiros meses"}'),
    ('DETALLE = {"en": "One payment of $20 when you subscribe, then $5 every month. Cancel any time.",',
     'DETALLE = {"en": "One payment of $20 covers your first 3 months. After that, $5 a month. Cancel any time.",'),
    ('           "es": "Un pago de 20 $ al suscribirte y después 5 $ cada mes. Cancela cuando quieras.",',
     '           "es": "Un solo pago de 20 $ cubre tus 3 primeros meses. Después, 5 $ al mes. Cancela cuando quieras.",'),
    ('           "pt": "Um pagamento de US$ 20 ao assinar e depois US$ 5 por mês. Cancele quando quiser."}',
     '           "pt": "Um único pagamento de US$ 20 cobre os seus 3 primeiros meses. Depois, US$ 5 por mês. Cancele quando quiser."}'),
    ('"pasos": ["Subscribe with PayPal below: $20 now, then $5 a month.",',
     '"pasos": ["Subscribe with PayPal below: $20 now for the first 3 months, then $5 a month.",'),
    ('"pasos": ["Suscríbete con PayPal aquí abajo: 20 $ ahora y después 5 $ al mes.",',
     '"pasos": ["Suscríbete con PayPal aquí abajo: 20 $ ahora por los 3 primeros meses y después 5 $ al mes.",'),
    ('"pasos": ["Assine com o PayPal aqui embaixo: US$ 20 agora e depois US$ 5 por mês.",',
     '"pasos": ["Assine com o PayPal aqui embaixo: US$ 20 agora pelos 3 primeiros meses e depois US$ 5 por mês.",'),
    ('<p class="precio">{PRECIO[idioma]}</p>',
     '<p class="oferta-pro"><span>{OFERTA[idioma]}</span></p>\n<p class="precio">{PRECIO[idioma]}</p>'),
    ('  .precio { font-family: "Montserrat", sans-serif; font-size: 34px; color: var(--hielo); margin: 6px 0 22px; }',
     '  .oferta-pro { margin: 26px 0 0; }\n'
     '  .oferta-pro span { display: inline-block; background: var(--ambar); color: var(--abisal); font-weight: 700; border-radius: 999px;\n'
     '    padding: 4px 12px; font-size: 13px; letter-spacing: .06em; text-transform: uppercase; }\n'
     '  .precio { font-family: "Montserrat", sans-serif; font-size: clamp(30px, 4vw, 42px); color: var(--hielo); margin: 8px 0 10px; }'),
    ('  .pago { background: var(--hondo); border: 1px solid var(--borde); border-radius: 14px; padding: 22px; margin: 34px 0; max-width: 420px; }',
     '  .pago { background: var(--hondo); border: 1px solid rgba(127, 231, 242, .45); border-radius: 16px; padding: 24px; margin: 34px 0; max-width: 440px;\n'
     '    box-shadow: 0 0 0 4px rgba(127, 231, 242, .08), 0 24px 50px -24px rgba(127, 231, 242, .5); }'),
])

# Condiciones de uso
editar("herramientas/paginas_legales.py", [
    ("$20 when you subscribe, then $5 a month.", "$20 for the first 3 months, then $5 a month."),
    ("the $20 sign-up payment is not refunded, Pro keeps working until the end of the month you already paid",
     "the $20 payment for the first 3 months is not refunded, Pro keeps working until the end of the period you already paid"),
    ("20 $ al suscribirte y después 5 $ al mes.", "20 $ los 3 primeros meses y después 5 $ al mes."),
    ("los 20 $ del alta no se devuelven, Pro sigue funcionando hasta que acaba el mes que ya pagaste",
     "los 20 $ de los 3 primeros meses no se devuelven, Pro sigue funcionando hasta que acaba el periodo que ya pagaste"),
    ("US$ 20 ao assinar e depois US$ 5 por mês.", "US$ 20 nos 3 primeiros meses e depois US$ 5 por mês."),
    ("os US$ 20 da adesão não são devolvidos, o Pro continua funcionando até o fim do mês já pago",
     "os US$ 20 dos 3 primeiros meses não são devolvidos, o Pro continua funcionando até o fim do período já pago"),
])

# Preguntas frecuentes
editar("herramientas/pagina_faq.py", [
    ("$20 when you subscribe, then $5 a month, and you can cancel any time.", "$20 for the first 3 months, then $5 a month, and you can cancel any time."),
    ("Pro keeps working until the end of the month you paid; the $20 sign-up payment is not refunded.",
     "Pro keeps working until the end of the period you paid; the $20 for the first 3 months is not refunded."),
    ("20 $ al suscribirte y después 5 $ al mes, y puedes cancelar cuando quieras.", "20 $ los 3 primeros meses y después 5 $ al mes, y puedes cancelar cuando quieras."),
    ("Pro sigue funcionando hasta que acaba el mes que pagaste; los 20 $ del alta no se devuelven.",
     "Pro sigue funcionando hasta que acaba el periodo que pagaste; los 20 $ de los 3 primeros meses no se devuelven."),
    ("US$ 20 ao assinar e depois US$ 5 por mês, e você pode cancelar quando quiser.", "US$ 20 nos 3 primeiros meses e depois US$ 5 por mês, e você pode cancelar quando quiser."),
    ("O Pro continua funcionando até o fim do mês pago; os US$ 20 da adesão não são devolvidos.",
     "O Pro continua funcionando até o fim do período pago; os US$ 20 dos 3 primeiros meses não são devolvidos."),
])

# Guía
editar("herramientas/pagina_guia.py", [
    ("($20 to start, then $5 a month)", "($20 for the first 3 months, then $5 a month)"),
    ("(20 $ al empezar y 5 $ al mes)", "(20 $ los 3 primeros meses y después 5 $ al mes)"),
    ("(US$ 20 para começar e US$ 5 por mês)", "(US$ 20 nos 3 primeiros meses e depois US$ 5 por mês)"),
])

# Programa: pantalla de configuración
editar("web/configurar.html", [
    ("<b>$20 when you subscribe, then $5 a month</b>", "<b>$20 for the first 3 months, then $5 a month</b>"),
    ("<b>20 $ al suscribirte y después 5 $ al mes</b>", "<b>20 $ los 3 primeros meses y después 5 $ al mes</b>"),
    ("<b>US$ 20 ao assinar e depois US$ 5 por mês</b>", "<b>US$ 20 nos 3 primeiros meses e depois US$ 5 por mês</b>"),
])

# Servidor Pro: el comentario del plan
editar("pro/paypal.py", [
    ("PAYPAL_PLAN (P-…, el plan de 20 $ de alta y 5 $/mes)",
     "PAYPAL_PLAN (P-…; varios separados por comas: la oferta de 20 $ los 3 primeros meses y el de 20 $ de alta y 5 $/mes)"),
])
print("hecho")
