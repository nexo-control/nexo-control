"""Artículo «Cómo usar Claude Code desde el móvil» (docs/claude-code-movil.html en en/es/pt), con datos Article.
Solo dice lo que ya está comprobado en el producto y en la guía (pestaña VS Code, voz o texto, modelo y potencia,
uso del plan, wifi de casa gratis, VPS propio o Pro, solo Windows).

    python herramientas/pagina_claude_code_movil.py
"""
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paginas_legales as pl  # noqa: E402

NOMBRE = "claude-code-movil"
ENLACES = {"guia-vscode-movil.html", "pro.html", "faq.html"}

ART = {
    "en": ("How to use Claude Code from your phone", "Use Claude Code from your phone: it keeps running on your Windows PC with your own subscription, and you send tasks and follow its work from anywhere.", [
        (None, "Claude Code is at its best on your own computer, with your projects and tools. The problem starts when you leave the desk: the task is half done and you can't see what it's doing. With NexoControl, Claude Code keeps running on your Windows PC and your phone becomes the remote: you send the next task and watch the work as it happens."),
        ("What you can do from the phone", "Send a task by voice or text. See what Claude Code is doing right now and the file it is working on. Change the model and how hard it thinks. Check how much of your Claude plan is left before the next task, so you don't run out halfway."),
        ("What you need", "A Windows 10 or 11 PC with VS Code and your own Claude subscription. NexoControl uses that subscription through Claude Code, so there is no extra AI bill. On the phone you only need the browser."),
        ("At home and away", "On your home Wi-Fi it works for free. To reach your PC from anywhere you need a small server in between: your own, set up with the free script, or NexoControl Pro, which gives your PC a private HTTPS address with nothing to set up (more on pro.html)."),
        ("Set it up in a few minutes", "Install NexoControl on the PC, pair your phone with the 6-digit code and open the VS Code tab. Every step is in the guia-vscode-movil.html, and the faq.html cover the usual doubts."),
    ]),
    "es": ("Cómo usar Claude Code desde el móvil", "Usa Claude Code desde el móvil: sigue en tu PC con Windows con tu suscripción, y tú le mandas tareas y miras su trabajo desde cualquier sitio.", [
        (None, "Claude Code rinde mejor en tu propio ordenador, con tus proyectos y tus herramientas. El problema llega cuando te levantas de la mesa: la tarea va por la mitad y no ves qué está haciendo. Con NexoControl, Claude Code sigue funcionando en tu PC con Windows y el móvil hace de mando: le mandas la siguiente tarea y ves el trabajo mientras pasa."),
        ("Qué puedes hacer desde el móvil", "Mandarle una tarea con la voz o escribiendo. Ver lo que está haciendo Claude Code en ese momento y el archivo que toca. Cambiar el modelo y cuánto piensa. Mirar cuánto te queda de tu plan de Claude antes de la siguiente tarea, para no quedarte sin uso a medias."),
        ("Qué necesitas", "Un PC con Windows 10 u 11 con VS Code y tu propia suscripción de Claude. NexoControl usa esa suscripción a través de Claude Code, así que no hay otra factura de IA. En el móvil basta con el navegador."),
        ("En casa y fuera", "Con el wifi de casa funciona gratis. Para llegar a tu PC desde cualquier sitio hace falta un pequeño servidor en medio: el tuyo, preparado con el guion gratis, o NexoControl Pro, que le da a tu PC una dirección privada con HTTPS sin configurar nada (más en pro.html)."),
        ("Prepáralo en unos minutos", "Instala NexoControl en el PC, vincula el móvil con el código de 6 cifras y abre la pestaña VS Code. Tienes cada paso en la guia-vscode-movil.html, y las dudas habituales en las faq.html."),
    ]),
    "pt": ("Como usar o Claude Code pelo celular", "Use o Claude Code pelo celular: ele segue no seu PC com Windows com a sua assinatura, e você manda tarefas e acompanha tudo de qualquer lugar.", [
        (None, "O Claude Code rende mais no seu próprio computador, com seus projetos e ferramentas. O problema aparece quando você sai da mesa: a tarefa está pela metade e você não vê o que ele está fazendo. Com o NexoControl, o Claude Code continua rodando no seu PC com Windows e o celular vira o controle: você manda a próxima tarefa e vê o trabalho enquanto acontece."),
        ("O que dá para fazer pelo celular", "Mandar uma tarefa por voz ou digitando. Ver o que o Claude Code está fazendo agora e o arquivo em que está mexendo. Mudar o modelo e quanto ele pensa. Ver quanto resta do seu plano do Claude antes da próxima tarefa, para não ficar sem uso no meio."),
        ("Do que você precisa", "Um PC com Windows 10 ou 11 com o VS Code e a sua própria assinatura do Claude. O NexoControl usa essa assinatura pelo Claude Code, então não há outra conta de IA. No celular basta o navegador."),
        ("Em casa e fora", "No Wi-Fi de casa funciona de graça. Para acessar o PC de qualquer lugar é preciso um pequeno servidor no meio: o seu, preparado com o script grátis, ou o NexoControl Pro, que dá ao seu PC um endereço privado com HTTPS sem configurar nada (mais em pro.html)."),
        ("Prepare em poucos minutos", "Instale o NexoControl no PC, vincule o celular com o código de 6 dígitos e abra a aba VS Code. Cada passo está no guia-vscode-movil.html, e as dúvidas comuns nas faq.html."),
    ]),
}


NOMBRES = {"en": {"guia-vscode-movil.html": "step-by-step guide", "pro.html": "NexoControl Pro", "faq.html": "questions and answers"},
           "es": {"guia-vscode-movil.html": "guía paso a paso", "pro.html": "NexoControl Pro", "faq.html": "preguntas frecuentes"},
           "pt": {"guia-vscode-movil.html": "guia passo a passo", "pro.html": "NexoControl Pro", "faq.html": "perguntas frequentes"}}


def enlazar(texto: str, idioma: str) -> str:
    texto = escape(texto)
    for e in ENLACES:
        texto = texto.replace(e, f'<a href="{e}">{NOMBRES[idioma][e]}</a>')
    return texto


def main() -> None:
    for idioma, (titulo, desc, partes) in ART.items():
        cuerpo = ""
        for h, p in partes:
            cuerpo += f'<p class="entrada">{enlazar(p, idioma)}</p>\n' if h is None else f"<h2>{escape(h)}</h2>\n<p>{enlazar(p, idioma)}</p>\n"
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": titulo, "description": desc,
              "inLanguage": pl.HTML_LANG[idioma], "author": {"@type": "Organization", "name": "NexoControl"},
              "publisher": {"@id": "https://getnexocontrol.com/#org"}, "datePublished": "2026-11-30",
              "image": f"https://getnexocontrol.com/img/compartir_{idioma}.jpg"}
        cuerpo += f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
        pl.PAGINAS[NOMBRE] = {idioma: (titulo, desc, cuerpo)}
        destino = pl.DOCS / pl.CARPETA[idioma] / f"{NOMBRE}.html"
        destino.write_text(pl.pagina(NOMBRE, idioma), encoding="utf-8")
        print("Hecha", destino.relative_to(pl.DOCS.parent))


if __name__ == "__main__":
    main()
