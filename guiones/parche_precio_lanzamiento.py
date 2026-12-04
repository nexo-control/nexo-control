"""Corrección del dueño (03-dic-2026): la oferta es el PRECIO DEL PROGRAMA, 20 $ durante estos 3 meses (lanzamiento, hasta
el 3-mar-2027; después podrá subir). La cuota es siempre 5 $ al mes. Vuelve al plan de PayPal de 20 $ de alta + 5 $/mes."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def editar(ruta: str, cambios: list) -> None:
    f = RAIZ / ruta
    crudo = f.read_bytes().decode("utf-8")
    crlf = "\r\n" in crudo
    s = crudo.replace("\r\n", "\n")
    for viejo, nuevo in cambios:
        assert s.count(viejo) == 1, (ruta, s.count(viejo), viejo[:80])
        s = s.replace(viejo, nuevo)
    f.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


editar("herramientas/web_portada.py", [
    ('"oferta_eti": "Offer", "oferta_txt": "$20 for the first 3 months, then $5 a month"',
     '"oferta_eti": "Launch offer", "oferta_txt": "The program for $20 until March 3 · $5 a month"'),
    ('"oferta_eti": "Oferta", "oferta_txt": "20 $ los 3 primeros meses, después 5 $ al mes"',
     '"oferta_eti": "Oferta de lanzamiento", "oferta_txt": "El programa por 20 $ hasta el 3 de marzo · cuota de 5 $ al mes"'),
    ('"oferta_eti": "Oferta", "oferta_txt": "US$ 20 nos 3 primeiros meses, depois US$ 5 por mês"',
     '"oferta_eti": "Oferta de lançamento", "oferta_txt": "O programa por US$ 20 até 3 de março · mensalidade de US$ 5"'),
    (': $20 for the first 3 months, then $5 a month."', ': $20 for the program (launch price until March 3) and $5 a month."'),
    (': 20 $ los 3 primeros meses y después 5 $ al mes."', ': 20 $ por el programa (precio de lanzamiento hasta el 3 de marzo) y 5 $ al mes."'),
    (': US$ 20 nos 3 primeiros meses e depois US$ 5 por mês."', ': US$ 20 pelo programa (preço de lançamento até 3 de março) e US$ 5 por mês."'),
])

editar("herramientas/pagina_pro.py", [
    ('OFERTA = {"en": "Offer", "es": "Oferta", "pt": "Oferta"}',
     'OFERTA = {"en": "Launch offer · until March 3, 2027", "es": "Oferta de lanzamiento · hasta el 3 de marzo de 2027",\n'
     '          "pt": "Oferta de lançamento · até 3 de março de 2027"}'),
    ('PRECIO = {"en": "$20 for the first 3 months", "es": "20 $ los 3 primeros meses", "pt": "US$ 20 nos 3 primeiros meses"}',
     'PRECIO = {"en": "The program for $20", "es": "El programa por 20 $", "pt": "O programa por US$ 20"}'),
    ('DETALLE = {"en": "One payment of $20 covers your first 3 months. After that, $5 a month. Cancel any time.",',
     'DETALLE = {"en": "Launch price for these three months; it may go up afterwards. The fee is always $5 a month. Cancel any time.",'),
    ('           "es": "Un solo pago de 20 $ cubre tus 3 primeros meses. Después, 5 $ al mes. Cancela cuando quieras.",',
     '           "es": "Precio de lanzamiento durante estos tres meses; después podrá subir. La cuota es siempre de 5 $ al mes. Cancela cuando quieras.",'),
    ('           "pt": "Um único pagamento de US$ 20 cobre os seus 3 primeiros meses. Depois, US$ 5 por mês. Cancele quando quiser."}',
     '           "pt": "Preço de lançamento durante estes três meses; depois pode subir. A mensalidade é sempre US$ 5. Cancele quando quiser."}'),
    ('"pasos": ["Subscribe with PayPal below: $20 now for the first 3 months, then $5 a month.",',
     '"pasos": ["Subscribe with PayPal below: $20 for the program now, then the $5 monthly fee.",'),
    ('"pasos": ["Suscríbete con PayPal aquí abajo: 20 $ ahora por los 3 primeros meses y después 5 $ al mes.",',
     '"pasos": ["Suscríbete con PayPal aquí abajo: 20 $ ahora por el programa y después la cuota de 5 $ al mes.",'),
    ('"pasos": ["Assine com o PayPal aqui embaixo: US$ 20 agora pelos 3 primeiros meses e depois US$ 5 por mês.",',
     '"pasos": ["Assine com o PayPal aqui embaixo: US$ 20 agora pelo programa e depois a mensalidade de US$ 5.",'),
])

editar("herramientas/paginas_legales.py", [
    ("$20 for the first 3 months, then $5 a month.", "$20 for the program when you subscribe (launch price), then a $5 monthly fee."),
    ("the $20 payment for the first 3 months is not refunded, Pro keeps working until the end of the period you already paid",
     "the $20 for the program is not refunded, Pro keeps working until the end of the month you already paid"),
    ("20 $ los 3 primeros meses y después 5 $ al mes.", "20 $ por el programa al suscribirte (precio de lanzamiento) y después una cuota de 5 $ al mes."),
    ("los 20 $ de los 3 primeros meses no se devuelven, Pro sigue funcionando hasta que acaba el periodo que ya pagaste",
     "los 20 $ del programa no se devuelven, Pro sigue funcionando hasta que acaba el mes que ya pagaste"),
    ("US$ 20 nos 3 primeiros meses e depois US$ 5 por mês.", "US$ 20 pelo programa ao assinar (preço de lançamento) e depois uma mensalidade de US$ 5."),
    ("os US$ 20 dos 3 primeiros meses não são devolvidos, o Pro continua funcionando até o fim do período já pago",
     "os US$ 20 do programa não são devolvidos, o Pro continua funcionando até o fim do mês já pago"),
])

editar("herramientas/pagina_faq.py", [
    ("$20 for the first 3 months, then $5 a month, and you can cancel any time.",
     "$20 for the program (launch price until March 3) plus a $5 monthly fee, and you can cancel any time."),
    ("Pro keeps working until the end of the period you paid; the $20 for the first 3 months is not refunded.",
     "Pro keeps working until the end of the month you paid; the $20 for the program is not refunded."),
    ("20 $ los 3 primeros meses y después 5 $ al mes, y puedes cancelar cuando quieras.",
     "20 $ por el programa (precio de lanzamiento hasta el 3 de marzo) más una cuota de 5 $ al mes, y puedes cancelar cuando quieras."),
    ("Pro sigue funcionando hasta que acaba el periodo que pagaste; los 20 $ de los 3 primeros meses no se devuelven.",
     "Pro sigue funcionando hasta que acaba el mes que pagaste; los 20 $ del programa no se devuelven."),
    ("US$ 20 nos 3 primeiros meses e depois US$ 5 por mês, e você pode cancelar quando quiser.",
     "US$ 20 pelo programa (preço de lançamento até 3 de março) mais uma mensalidade de US$ 5, e você pode cancelar quando quiser."),
    ("O Pro continua funcionando até o fim do período pago; os US$ 20 dos 3 primeiros meses não são devolvidos.",
     "O Pro continua funcionando até o fim do mês pago; os US$ 20 do programa não são devolvidos."),
])

editar("herramientas/pagina_guia.py", [
    ("($20 for the first 3 months, then $5 a month)", "($20 for the program at launch price, then $5 a month)"),
    ("(20 $ los 3 primeros meses y después 5 $ al mes)", "(20 $ por el programa a precio de lanzamiento y 5 $ al mes)"),
    ("(US$ 20 nos 3 primeiros meses e depois US$ 5 por mês)", "(US$ 20 pelo programa a preço de lançamento e US$ 5 por mês)"),
])

editar("web/configurar.html", [
    ("<b>$20 for the first 3 months, then $5 a month</b>", "<b>$20 for the program (launch price) and $5 a month</b>"),
    ("<b>20 $ los 3 primeros meses y después 5 $ al mes</b>", "<b>20 $ por el programa (precio de lanzamiento) y 5 $ al mes</b>"),
    ("<b>US$ 20 nos 3 primeiros meses e depois US$ 5 por mês</b>", "<b>US$ 20 pelo programa (preço de lançamento) e US$ 5 por mês</b>"),
])
print("hecho")
