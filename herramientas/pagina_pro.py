"""Genera la página de NexoControl Pro (docs/pro.html, docs/es/pro.html, docs/pt/pro.html) con el botón de suscripción
de PayPal. Mismo aspecto que las páginas legales.

    python herramientas/pagina_pro.py

El identificador público de la app de PayPal y el del plan van en config.json («paypal_client_id» y «paypal_plan»;
o en las variables PAYPAL_CLIENT_ID_PUBLICO y PAYPAL_PLAN). Sin ellos, la página sale sin botón («muy pronto»).
"""
import json
import os
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paginas_legales as pl  # noqa: E402

OFERTA = {"en": "Launch offer · until March 3, 2027", "es": "Oferta de lanzamiento · hasta el 3 de marzo de 2027",
          "pt": "Oferta de lançamento · até 3 de março de 2027"}
PRECIO = {"en": "The program for $20", "es": "El programa por 20 $", "pt": "O programa por US$ 20"}
DETALLE = {"en": "Launch price for these three months; it may go up afterwards. The fee is always $5 a month. Cancel any time.",
           "es": "Precio de lanzamiento durante estos tres meses; después podrá subir. La cuota es siempre de 5 $ al mes. Cancela cuando quieras.",
           "pt": "Preço de lançamento durante estes três meses; depois pode subir. A mensalidade é sempre US$ 5. Cancele quando quiser."}

TEXTO = {
    "en": {
        "titulo": "NexoControl Pro", "desc": "Use NexoControl from your phone, anywhere, with no server to set up.",
        "entrada": "With NexoControl Pro you get the program and you reach your PC from your phone when you are away "
                   "from home, through our server, with nothing to set up.",
        "incluye": "What you get",
        "lista": ["Your own private address to open your PC from your phone, from anywhere, with HTTPS.",
                  "No router, ports or server to configure: paste your key and you are done.",
                  "Up to 3 computers per subscription.",
                  "Email help at hola@getnexocontrol.com."],
        "como": "How it works",
        "pasos": ["Subscribe with PayPal below: $20 for the program now, then the $5 monthly fee.",
                  "PayPal gives you a subscription number that starts with <code>I-</code>. That is your key. It also "
                  "appears in your PayPal receipt.",
                  "Download the installer with the button that appears once you have paid, open it and follow the steps.",
                  "On your PC, open NexoControl, go to the Services tab and paste the key in the License box. "
                  "Press Activate, then close NexoControl and open it again."],
        "boton": "Subscribe", "pronto": "Subscriptions open very soon. Write to hola@getnexocontrol.com and we will "
                                        "tell you when they do.",
        "gracias": "Thank you! Your key is:", "copiar": "Copy", "copiado": "Copied",
        "tras": "Keep it safe. Now download the installer and, once NexoControl is open, paste the key in the Services tab.",
        "bajar": "Download the installer", "paga_con": "Pay with a Visa or Mastercard card, or with your PayPal account.",
        "cancelar": "Cancel any time",
        "cancelar_txt": "Cancel from your PayPal account (Settings → Payments → Automatic payments). You keep Pro "
                        "until the end of the month you already paid. Nothing else changes: the free version keeps "
                        "working on your own network.",
    },
    "es": {
        "titulo": "NexoControl Pro", "desc": "Usa NexoControl desde el móvil, estés donde estés, sin montar ningún servidor.",
        "entrada": "Con NexoControl Pro te llevas el programa y llegas a tu PC desde el móvil cuando estás fuera de casa, "
                   "a través de nuestro servidor y sin configurar nada.",
        "incluye": "Qué incluye",
        "lista": ["Tu propia dirección privada para abrir tu PC desde el móvil, desde cualquier sitio, con HTTPS.",
                  "Sin tocar el router, los puertos ni ningún servidor: pegas tu clave y listo.",
                  "Hasta 3 ordenadores por suscripción.",
                  "Ayuda por correo en hola@getnexocontrol.com."],
        "como": "Cómo funciona",
        "pasos": ["Suscríbete con PayPal aquí abajo: 20 $ ahora por el programa y después la cuota de 5 $ al mes.",
                  "PayPal te da un número de suscripción que empieza por <code>I-</code>. Esa es tu clave. También sale "
                  "en el recibo de PayPal.",
                  "Descarga el instalador con el botón que sale nada más pagar, ábrelo y sigue los pasos.",
                  "En tu PC, abre NexoControl, ve a la pestaña Servicios y pega la clave en el recuadro Licencia. "
                  "Pulsa Activar y después cierra NexoControl y vuelve a abrirlo."],
        "boton": "Suscribirme", "pronto": "Las suscripciones se abren muy pronto. Escríbenos a hola@getnexocontrol.com y "
                                          "te avisamos.",
        "gracias": "¡Gracias! Tu clave es:", "copiar": "Copiar", "copiado": "Copiada",
        "tras": "Guárdala. Ahora descarga el instalador y, cuando NexoControl esté abierto, pega la clave en la pestaña Servicios.",
        "bajar": "Descargar el instalador", "paga_con": "Paga con tarjeta Visa o Mastercard, o con tu cuenta de PayPal.",
        "cancelar": "Cancela cuando quieras",
        "cancelar_txt": "Se cancela desde tu cuenta de PayPal (Configuración → Pagos → Pagos automáticos). Sigues con "
                        "Pro hasta que acaba el mes que ya pagaste. Lo demás no cambia: la versión gratis sigue "
                        "funcionando en tu red de casa.",
    },
    "pt": {
        "titulo": "NexoControl Pro", "desc": "Use o NexoControl pelo celular, de qualquer lugar, sem montar servidor.",
        "entrada": "Com o NexoControl Pro você leva o programa e acessa o seu PC pelo celular quando está fora de casa, "
                   "pelo nosso servidor, sem configurar nada.",
        "incluye": "O que inclui",
        "lista": ["O seu próprio endereço privado para abrir o PC pelo celular, de qualquer lugar, com HTTPS.",
                  "Sem mexer no roteador, nas portas nem em servidor: cole a sua chave e pronto.",
                  "Até 3 computadores por assinatura.",
                  "Ajuda por e-mail em hola@getnexocontrol.com."],
        "como": "Como funciona",
        "pasos": ["Assine com o PayPal aqui embaixo: US$ 20 agora pelo programa e depois a mensalidade de US$ 5.",
                  "O PayPal te dá um número de assinatura que começa com <code>I-</code>. Essa é a sua chave. Ele "
                  "também aparece no recibo do PayPal.",
                  "Baixe o instalador pelo botão que aparece assim que você paga, abra e siga os passos.",
                  "No seu PC, abra o NexoControl, vá até a aba Serviços e cole a chave no quadro Licença. "
                  "Toque em Ativar e depois feche o NexoControl e abra de novo."],
        "boton": "Assinar", "pronto": "As assinaturas abrem muito em breve. Escreva para hola@getnexocontrol.com e "
                                      "avisamos você.",
        "gracias": "Obrigado! A sua chave é:", "copiar": "Copiar", "copiado": "Copiada",
        "tras": "Guarde-a. Agora baixe o instalador e, quando o NexoControl estiver aberto, cole a chave na aba Serviços.",
        "bajar": "Baixar o instalador", "paga_con": "Pague com cartão Visa ou Mastercard, ou com a sua conta PayPal.",
        "cancelar": "Cancele quando quiser",
        "cancelar_txt": "Cancele pela sua conta do PayPal (Configurações → Pagamentos → Pagamentos automáticos). Você "
                        "continua com o Pro até o fim do mês já pago. O resto não muda: a versão grátis continua "
                        "funcionando na sua rede de casa.",
    },
}

CSS_EXTRA = """
  .oferta-pro { margin: 26px 0 0; }
  .oferta-pro span { display: inline-block; background: var(--ambar); color: var(--abisal); font-weight: 700; border-radius: 999px;
    padding: 4px 12px; font-size: 13px; letter-spacing: .06em; text-transform: uppercase; }
  .precio { font-family: "Montserrat", sans-serif; font-size: clamp(30px, 4vw, 42px); color: var(--hielo); margin: 8px 0 10px; }
  ol { padding-left: 22px; } ol li { margin-bottom: 12px; }
  .pago { background: var(--hondo); border: 1px solid rgba(127, 231, 242, .45); border-radius: 16px; padding: 24px; margin: 34px 0; max-width: 440px;
    box-shadow: 0 0 0 4px rgba(127, 231, 242, .08), 0 24px 50px -24px rgba(127, 231, 242, .5); }
  .pago p.aviso { margin: 0; color: var(--niebla); }
  .clave { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 10px 0; }
  .clave code { font-size: 20px; padding: 6px 10px; color: #fff; }
  .clave button { font: inherit; font-size: 15px; background: var(--hielo); color: var(--abisal); border: 0; border-radius: 999px; padding: 8px 16px; cursor: pointer; }
  .clave button:active { transform: scale(.97); }
  .tarjetas { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 0 0 10px; }
  .tarjetas span { display: flex; align-items: center; justify-content: center; height: 46px; min-width: 76px; padding: 0 14px;
    background: #fff; border-radius: 10px; box-shadow: 0 8px 20px -14px rgba(0, 0, 0, .9); }
  .tarjetas img { display: block; width: auto; }
  .sellos { margin-top: 40px; }
  .paga-con { margin: 0 0 18px; color: var(--niebla); font-size: 15px; }
  a.bajar { display: inline-block; margin-top: 6px; padding: 10px 20px; border-radius: 999px; background: var(--hielo); color: var(--abisal); font-weight: 600; text-decoration: none; }
  .clave button:focus-visible { outline: 3px solid var(--ambar); outline-offset: 3px; }
"""


def ajustes() -> tuple[str, str]:
    try:
        cfg = json.loads((pl.DOCS.parent / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    return (os.environ.get("PAYPAL_CLIENT_ID_PUBLICO") or cfg.get("paypal_client_id", ""),
            os.environ.get("PAYPAL_PLAN") or cfg.get("paypal_plan", ""))


def tarjetas(t: dict, raiz: str) -> str:
    """Logos originales (en color) de cómo se puede pagar: lo que acepta el botón de PayPal."""
    logos = "".join(f'<span><img src="{raiz}img/pago/{f}.svg" alt="{n}" height="{h}" style="height:{h}px"></span>'
                    for f, n, h in (("visa", "Visa", 20), ("mastercard", "Mastercard", 30), ("paypal", "PayPal", 22)))
    return f'<p class="tarjetas">{logos}</p><p class="paga-con">{t["paga_con"]}</p>'


def cuerpo(idioma: str, cliente: str, plan: str) -> str:
    import web_portada
    t = TEXTO[idioma]
    raiz = "" if idioma == "en" else "../"
    lista = "".join(f"<li>{x}</li>" for x in t["lista"])
    pasos = "".join(f"<li>{x}</li>" for x in t["pasos"])
    if cliente and plan:
        pago = f"""<div class="pago" id="pago">{tarjetas(t, raiz)}<div id="boton-paypal"></div>
<div id="hecho" hidden><p>{t["gracias"]}</p><div class="clave"><code id="clave"></code>
<button type="button" id="copiar">{t["copiar"]}</button></div><p>{t["tras"]}</p>
<p><a class="bajar" href="https://getnexocontrol.com/descargar/InstalarNexoControl.exe">{t["bajar"]}</a></p></div></div>
<script src="https://www.paypal.com/sdk/js?client-id={escape(cliente)}&vault=true&intent=subscription&currency=USD&locale={ {"en": "en_US", "es": "es_ES", "pt": "pt_BR"}[idioma] }"></script>
<script>
paypal.Buttons({{
  style: {{ shape: "pill", color: "blue", label: "subscribe" }},
  createSubscription: (datos, acciones) => acciones.subscription.create({{ plan_id: "{escape(plan)}" }}),
  onApprove: (datos) => {{
    document.getElementById("boton-paypal").hidden = true;
    document.getElementById("clave").textContent = datos.subscriptionID;
    document.getElementById("hecho").hidden = false;
  }}
}}).render("#boton-paypal");
document.getElementById("copiar").addEventListener("click", (e) => {{
  navigator.clipboard.writeText(document.getElementById("clave").textContent).then(() => {{ e.target.textContent = "{t["copiado"]}"; }});
}});
</script>"""
    else:
        pago = f'<div class="pago" id="pago"><p class="aviso">{t["pronto"]}</p></div>'
    return f"""
<p class="entrada">{t["entrada"]}</p>
<p class="oferta-pro"><span>{OFERTA[idioma]}</span></p>
<p class="precio">{PRECIO[idioma]}</p>
<p>{DETALLE[idioma]}</p>
<h2>{t["incluye"]}</h2>
<ul>{lista}</ul>
{pago}
<h2>{t["como"]}</h2>
<ol>{pasos}</ol>
<h2>{t["cancelar"]}</h2>
<p>{t["cancelar_txt"]}</p>
{web_portada.sellos(idioma, raiz)}
"""


def main() -> None:
    cliente, plan = ajustes()
    import web_portada
    extra = CSS_EXTRA + web_portada.CSS_SELLOS
    pl.CSS = pl.CSS + extra if extra not in pl.CSS else pl.CSS
    for idioma in ("en", "es", "pt"):
        t = TEXTO[idioma]
        pl.PAGINAS["pro"] = {idioma: (t["titulo"], t["desc"], cuerpo(idioma, cliente, plan))}
        pl.COMUN[idioma].setdefault("pro", "Pro")
        destino = pl.DOCS / pl.CARPETA[idioma] / "pro.html"
        destino.write_text(pl.pagina("pro", idioma), encoding="utf-8")
        print("Hecha", destino.relative_to(pl.DOCS.parent), "(con botón)" if cliente and plan else "(sin botón: muy pronto)")


if __name__ == "__main__":
    main()
