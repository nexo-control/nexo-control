"""Preguntas frecuentes (docs/faq.html, docs/es/faq.html, docs/pt/faq.html) con datos estructurados FAQPage, con el
mismo aspecto que las páginas legales. Todo lo que dicen está comprobado en el código y en la web.

    python herramientas/pagina_faq.py
"""
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paginas_legales as pl  # noqa: E402

PRO = {"en": "pro.html", "es": "pro.html", "pt": "pro.html"}
FAQ = {
    "en": ("Questions and answers", "Common questions about NexoControl: VS Code from your phone, requirements, price and security.", [
        ("What is NexoControl?", "An open-source app for Windows that lets you control VS Code on your PC from your phone, by voice or text, and watch it code live. It also brings a personal AI agent that uses your other programs."),
        ("Can I control VS Code from my phone when I'm away from home?", "Yes. On your home Wi-Fi it works for free. From anywhere else you need a small server in between: your own (the free setup script does it) or NexoControl Pro, with nothing to set up."),
        ("What do I need?", "A Windows 10 or 11 PC, VS Code and your own Claude subscription, which NexoControl uses through Claude Code. On the phone, just the browser."),
        ("Is it free?", "Yes. NexoControl is free and open source (MIT). NexoControl Pro is optional: $20 for the program (launch price until March 3) plus a $5 monthly fee, and you can cancel any time."),
        ("Is it safe?", "Your passwords stay in your browser and it always asks before paying, deleting or sending anything. The phone only connects with your key or a 6-digit pairing code, and Pro gives each PC its own private HTTPS address."),
        ("Does it work on Mac or Linux?", "Not yet. NexoControl is made for Windows 10 and 11."),
        ("Which languages does it speak?", "English, Spanish and Portuguese, by voice and in writing."),
        ("Can I use several computers?", "Yes. Each PC gets its own tab on the same phone. One Pro subscription covers up to 3 computers."),
        ("How do I cancel Pro?", "From your PayPal account (Settings, Payments, Automatic payments). Pro keeps working until the end of the month you paid; the $20 for the program is not refunded."),
    ]),
    "es": ("Preguntas frecuentes", "Dudas habituales sobre NexoControl: VS Code desde el móvil, requisitos, precio y seguridad.", [
        ("¿Qué es NexoControl?", "Una aplicación de código abierto para Windows que te deja controlar el VS Code de tu PC desde el móvil, con la voz o escribiendo, y verlo programar en directo. Trae además un agente de IA personal que usa tus otros programas."),
        ("¿Puedo controlar VS Code desde el móvil fuera de casa?", "Sí. En el wifi de casa funciona gratis. Desde cualquier otro sitio hace falta un pequeño servidor en medio: el tuyo (lo prepara el guion gratis) o NexoControl Pro, sin configurar nada."),
        ("¿Qué necesito?", "Un PC con Windows 10 u 11, VS Code y tu propia suscripción de Claude, que NexoControl usa a través de Claude Code. En el móvil, solo el navegador."),
        ("¿Es gratis?", "Sí. NexoControl es gratis y de código abierto (MIT). NexoControl Pro es opcional: 20 $ por el programa (precio de lanzamiento hasta el 3 de marzo) más una cuota de 5 $ al mes, y puedes cancelar cuando quieras."),
        ("¿Es seguro?", "Tus contraseñas se quedan en tu navegador y siempre te pregunta antes de pagar, borrar o enviar nada. El móvil solo entra con tu llave o con un código de 6 cifras, y con Pro cada PC tiene su propia dirección privada con HTTPS."),
        ("¿Funciona en Mac o Linux?", "Todavía no. NexoControl está hecho para Windows 10 y 11."),
        ("¿En qué idiomas habla?", "En español, inglés y portugués, por voz y por escrito."),
        ("¿Puedo usar varios ordenadores?", "Sí. Cada PC tiene su pestaña en el mismo móvil. Una suscripción Pro sirve para hasta 3 ordenadores."),
        ("¿Cómo cancelo el Pro?", "Desde tu cuenta de PayPal (Configuración, Pagos, Pagos automáticos). Pro sigue funcionando hasta que acaba el mes que pagaste; los 20 $ del programa no se devuelven."),
    ]),
    "pt": ("Perguntas frequentes", "Dúvidas comuns sobre o NexoControl: VS Code pelo celular, requisitos, preço e segurança.", [
        ("O que é o NexoControl?", "Um aplicativo de código aberto para Windows que permite controlar o VS Code do seu PC pelo celular, por voz ou digitando, e vê-lo programar ao vivo. Também traz um agente de IA pessoal que usa seus outros programas."),
        ("Posso controlar o VS Code pelo celular fora de casa?", "Sim. No Wi-Fi de casa funciona de graça. De qualquer outro lugar é preciso um pequeno servidor no meio: o seu (o script grátis prepara) ou o NexoControl Pro, sem configurar nada."),
        ("Do que eu preciso?", "Um PC com Windows 10 ou 11, o VS Code e a sua própria assinatura do Claude, que o NexoControl usa pelo Claude Code. No celular, só o navegador."),
        ("É grátis?", "Sim. O NexoControl é grátis e de código aberto (MIT). O NexoControl Pro é opcional: US$ 20 pelo programa (preço de lançamento até 3 de março) mais uma mensalidade de US$ 5, e você pode cancelar quando quiser."),
        ("É seguro?", "Suas senhas ficam no navegador e ele sempre pergunta antes de pagar, apagar ou enviar algo. O celular só entra com a sua chave ou com um código de 6 dígitos, e com o Pro cada PC tem o seu próprio endereço privado com HTTPS."),
        ("Funciona no Mac ou no Linux?", "Ainda não. O NexoControl é feito para Windows 10 e 11."),
        ("Em quais idiomas ele fala?", "Português, inglês e espanhol, por voz e por escrito."),
        ("Posso usar vários computadores?", "Sim. Cada PC tem a sua aba no mesmo celular. Uma assinatura Pro serve para até 3 computadores."),
        ("Como cancelo o Pro?", "Pela sua conta do PayPal (Configurações, Pagamentos, Pagamentos automáticos). O Pro continua funcionando até o fim do mês pago; os US$ 20 do programa não são devolvidos."),
    ]),
}


def main() -> None:
    pl.COMUN["en"].setdefault("faq", "FAQ")
    pl.COMUN["es"].setdefault("faq", "Preguntas frecuentes")
    pl.COMUN["pt"].setdefault("faq", "Perguntas frequentes")
    for idioma, (titulo, desc, pares) in FAQ.items():
        cuerpo = "".join(f"<h2>{escape(q)}</h2>\n<p>{escape(a)}</p>\n" for q, a in pares)
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": pl.HTML_LANG[idioma],
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pares]}
        cuerpo += f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
        pl.PAGINAS["faq"] = {idioma: (titulo, desc, cuerpo)}
        destino = pl.DOCS / pl.CARPETA[idioma] / "faq.html"
        destino.write_text(pl.pagina("faq", idioma), encoding="utf-8")
        print("Hecha", destino.relative_to(pl.DOCS.parent))


if __name__ == "__main__":
    main()
