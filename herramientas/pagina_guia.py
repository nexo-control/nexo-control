"""Guía «Cómo controlar VS Code desde el móvil» (docs/guia-vscode-movil.html en en/es/pt), con datos estructurados
HowTo y el aspecto de las páginas legales. Todo lo que dice está comprobado en el código (instalador, vincular con
código de 6 cifras, pestaña VS Code, preparar_vps.py, Pro).

    python herramientas/pagina_guia.py
"""
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paginas_legales as pl  # noqa: E402

NOMBRE = "guia-vscode-movil"
REPO = "https://github.com/nexo-control/nexo-control"

GUIA = {
    "en": ("How to control VS Code from your phone", "Step-by-step guide to give VS Code on your Windows PC tasks from your phone and watch it code live, at home or away.",
           "You can leave VS Code working on your Windows PC and keep an eye on it from your phone: give it a task by voice or text, see what it is doing, and send the next step. This guide shows how to set it up with NexoControl, which is free and open source.",
           [("Check what you need", "A Windows 10 or 11 PC with VS Code, and your own Claude subscription (NexoControl uses it through Claude Code). On the phone you only need the browser: there is nothing to install from an app store."),
            ("Install NexoControl on the PC", f"Download it from GitHub ({REPO}) and run the installer. It installs only what is missing and starts NexoControl when it finishes."),
            ("Pair your phone", "On the PC, click «Link phone»: it shows a 6-digit code. Open the address on your phone and type the code. The phone stays paired, so you only do this once."),
            ("Open the VS Code tab", "On your phone, tap the VS Code tab. Type or say what you want VS Code to do, for example «add a dark mode to the website», and send it."),
            ("Watch it work", "The tab shows what VS Code is doing right now, the file it is working on and how much of your Claude plan is left. You can change the model and how hard it thinks."),
            ("Use it away from home", "At home it works on your Wi-Fi for free. To reach your PC from anywhere you need a small server in between: your own (the free script herramientas/preparar_vps.py sets it up) or NexoControl Pro, which gives your PC a private address with nothing to set up ($20 for the program at launch price, then $5 a month).")],
           "Tip: put your PC on the TV and use the phone as trackpad and keyboard to review the code on a big screen."),
    "es": ("Cómo controlar VS Code desde el móvil", "Guía paso a paso para darle tareas al VS Code de tu PC con Windows desde el móvil y verlo programar en directo, en casa o fuera.",
           "Puedes dejar VS Code trabajando en tu PC con Windows y vigilarlo desde el móvil: le das una tarea con la voz o escribiendo, ves lo que está haciendo y le mandas el siguiente paso. Esta guía explica cómo prepararlo con NexoControl, que es gratis y de código abierto.",
           [("Mira lo que necesitas", "Un PC con Windows 10 u 11 con VS Code y tu propia suscripción de Claude (NexoControl la usa a través de Claude Code). En el móvil solo hace falta el navegador: no hay que instalar nada de la tienda."),
            ("Instala NexoControl en el PC", f"Descárgalo de GitHub ({REPO}) y ejecuta el instalador. Instala solo lo que falta y arranca NexoControl al terminar."),
            ("Vincula el móvil", "En el PC, abre «Vincular móvil»: sale un código de 6 cifras. Abre la dirección en el móvil y escribe el código. El móvil se queda vinculado, así que solo se hace una vez."),
            ("Abre la pestaña VS Code", "En el móvil, toca la pestaña VS Code. Escribe o di lo que quieres que haga VS Code, por ejemplo «añade un modo oscuro a la web», y envíalo."),
            ("Míralo trabajar", "La pestaña enseña lo que está haciendo VS Code en ese momento, el archivo que toca y cuánto te queda de tu plan de Claude. Puedes cambiar el modelo y cuánto piensa."),
            ("Úsalo fuera de casa", "En casa funciona gratis con tu wifi. Para llegar a tu PC desde cualquier sitio hace falta un pequeño servidor en medio: el tuyo (lo prepara gratis el guion herramientas/preparar_vps.py) o NexoControl Pro, que le da a tu PC una dirección privada sin configurar nada (20 $ por el programa a precio de lanzamiento y 5 $ al mes).")],
           "Consejo: pon tu PC en la tele y usa el móvil de trackpad y teclado para revisar el código en grande."),
    "pt": ("Como controlar o VS Code pelo celular", "Guia passo a passo para dar tarefas ao VS Code do seu PC com Windows pelo celular e vê-lo programar ao vivo, em casa ou fora.",
           "Você pode deixar o VS Code trabalhando no seu PC com Windows e acompanhar pelo celular: dá uma tarefa por voz ou digitando, vê o que ele está fazendo e manda o próximo passo. Este guia mostra como preparar isso com o NexoControl, que é grátis e de código aberto.",
           [("Veja o que você precisa", "Um PC com Windows 10 ou 11 com o VS Code e a sua própria assinatura do Claude (o NexoControl usa pelo Claude Code). No celular só precisa do navegador: não há nada para instalar da loja."),
            ("Instale o NexoControl no PC", f"Baixe do GitHub ({REPO}) e execute o instalador. Ele instala só o que falta e abre o NexoControl ao terminar."),
            ("Vincule o celular", "No PC, clique em «Conectar celular»: aparece um código de 6 dígitos. Abra o endereço no celular e digite o código. O celular fica vinculado, então é só uma vez."),
            ("Abra a aba VS Code", "No celular, toque na aba VS Code. Digite ou fale o que quer que o VS Code faça, por exemplo «adicione um modo escuro ao site», e envie."),
            ("Veja ele trabalhar", "A aba mostra o que o VS Code está fazendo agora, o arquivo em que está mexendo e quanto resta do seu plano do Claude. Você pode mudar o modelo e quanto ele pensa."),
            ("Use fora de casa", "Em casa funciona de graça no seu Wi-Fi. Para acessar o PC de qualquer lugar é preciso um pequeno servidor no meio: o seu (o script grátis herramientas/preparar_vps.py prepara) ou o NexoControl Pro, que dá ao seu PC um endereço privado sem configurar nada (US$ 20 pelo programa a preço de lançamento e US$ 5 por mês).")],
           "Dica: coloque o PC na TV e use o celular de trackpad e teclado para revisar o código na tela grande."),
}


def main() -> None:
    for idioma, (titulo, desc, entrada, pasos, consejo) in GUIA.items():
        cuerpo = f'<p class="entrada">{escape(entrada)}</p>\n'
        cuerpo += "".join(f"<h2>{n}. {escape(t)}</h2>\n<p>{escape(x)}</p>\n" for n, (t, x) in enumerate(pasos, 1))
        cuerpo += f"<p><b>{escape(consejo)}</b></p>\n"
        mas = {"en": ("Questions and answers", "faq.html"), "es": ("Preguntas frecuentes", "faq.html"), "pt": ("Perguntas frequentes", "faq.html")}[idioma]
        art = {"en": "How to code with AI from your phone", "es": "Cómo programar con IA desde el móvil",
               "pt": "Como programar com IA pelo celular"}[idioma]
        cc = {"en": "How to use Claude Code from your phone", "es": "Cómo usar Claude Code desde el móvil",
              "pt": "Como usar o Claude Code pelo celular"}[idioma]
        cuerpo += (f'<p><a href="programar-ia-movil.html">{escape(art)}</a> · <a href="claude-code-movil.html">{escape(cc)}</a> · '
                   f'<a href="{mas[1]}">{escape(mas[0])}</a> · '
                   f'<a href="pro.html">NexoControl Pro</a> · <a href="{REPO}">GitHub</a></p>\n')
        ld = {"@context": "https://schema.org", "@type": "HowTo", "name": titulo, "description": desc, "inLanguage": pl.HTML_LANG[idioma],
              "tool": ["Windows 10/11", "VS Code", "NexoControl"],
              "step": [{"@type": "HowToStep", "position": n, "name": t, "text": x} for n, (t, x) in enumerate(pasos, 1)]}
        cuerpo += f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
        pl.PAGINAS[NOMBRE] = {idioma: (titulo, desc, cuerpo)}
        destino = pl.DOCS / pl.CARPETA[idioma] / f"{NOMBRE}.html"
        destino.write_text(pl.pagina(NOMBRE, idioma), encoding="utf-8")
        print("Hecha", destino.relative_to(pl.DOCS.parent))


if __name__ == "__main__":
    main()
