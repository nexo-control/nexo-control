"""Artículo «Cómo programar con IA desde el móvil» (docs/programar-ia-movil.html en en/es/pt), con datos Article.
Todo lo que dice está comprobado en el producto (pestaña VS Code, modelo y potencia, uso de Claude, segundo plano).

    python herramientas/pagina_articulo_ia.py
"""
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paginas_legales as pl  # noqa: E402

NOMBRE = "programar-ia-movil"

ART = {
    "en": ("How to code with AI from your phone", "Code with an AI agent from your phone: leave VS Code working on your PC, give it tasks by voice or text and check the result from anywhere.", [
        (None, "Coding on a phone screen is slow. Telling an AI what to build, and letting it write the code on your own computer, is not. That is the idea behind coding with AI from your phone: the work happens in VS Code on your PC, and the phone is where you give instructions and check progress."),
        ("Why not code on the phone itself?", "Your projects, tools and passwords live on your computer. Copying them to a phone or to a cloud service is slow and not always safe. If the AI works on your PC, it uses your real setup, and the phone only needs a browser."),
        ("What a good setup looks like", "You write or say a clear task (\"add a contact form and test it\"), the AI works in VS Code on your PC, and your phone shows every step: the file it opens, the code it writes and when it finishes. You can change the model and how hard it thinks, and see how much of your plan is left before the next task."),
        ("How to get started", "Install NexoControl on your Windows PC (free and open source), pair your phone with the 6-digit code and open the VS Code tab. It uses your own Claude subscription through Claude Code, so there is no separate bill. The step-by-step guide is here: guia-vscode-movil.html. More on Claude Code from the phone: claude-code-movil.html."),
        ("Tips for good results", "Give one task at a time, say how to check it (\"run the tests\"), and look at the result before the next step. For big reviews, put your PC on the TV and use the phone as trackpad and keyboard."),
    ]),
    "es": ("Cómo programar con IA desde el móvil", "Programa con un agente de IA desde el móvil: deja VS Code trabajando en tu PC, dale tareas con la voz o escribiendo y revisa el resultado desde cualquier sitio.", [
        (None, "Programar en la pantalla de un móvil es lento. Decirle a una IA qué quieres y dejar que escriba el código en tu propio ordenador, no. Esa es la idea de programar con IA desde el móvil: el trabajo se hace en el VS Code de tu PC, y el móvil es donde das las instrucciones y miras cómo va."),
        ("¿Por qué no programar en el propio móvil?", "Tus proyectos, tus herramientas y tus contraseñas están en tu ordenador. Copiarlos al móvil o a un servicio en la nube es lento y no siempre seguro. Si la IA trabaja en tu PC, usa todo lo que ya tienes, y al móvil le basta el navegador."),
        ("Cómo es una buena forma de hacerlo", "Escribes o dices una tarea clara («añade un formulario de contacto y pruébalo»), la IA trabaja en el VS Code de tu PC y el móvil te enseña cada paso: el archivo que abre, el código que escribe y cuándo termina. Puedes cambiar el modelo y cuánto piensa, y ver cuánto te queda del plan antes de la siguiente tarea."),
        ("Cómo empezar", "Instala NexoControl en tu PC con Windows (gratis y de código abierto), vincula el móvil con el código de 6 cifras y abre la pestaña VS Code. Usa tu propia suscripción de Claude a través de Claude Code, así que no hay factura aparte. La guía paso a paso está aquí: guia-vscode-movil.html. Más sobre Claude Code desde el móvil: claude-code-movil.html."),
        ("Consejos para que salga bien", "Da una tarea cada vez, dile cómo comprobarla («pasa las pruebas») y mira el resultado antes del siguiente paso. Para revisiones grandes, pon tu PC en la tele y usa el móvil de trackpad y teclado."),
    ]),
    "pt": ("Como programar com IA pelo celular", "Programe com um agente de IA pelo celular: deixe o VS Code trabalhando no seu PC, dê tarefas por voz ou digitando e confira o resultado de qualquer lugar.", [
        (None, "Programar na tela do celular é lento. Dizer a uma IA o que você quer e deixar ela escrever o código no seu próprio computador, não. Essa é a ideia de programar com IA pelo celular: o trabalho acontece no VS Code do seu PC, e o celular é onde você dá as instruções e acompanha."),
        ("Por que não programar no próprio celular?", "Seus projetos, ferramentas e senhas estão no computador. Copiar tudo para o celular ou para a nuvem é lento e nem sempre seguro. Se a IA trabalha no seu PC, ela usa o que você já tem, e o celular só precisa do navegador."),
        ("Como é um bom jeito de fazer", "Você escreve ou fala uma tarefa clara («adicione um formulário de contato e teste»), a IA trabalha no VS Code do seu PC e o celular mostra cada passo: o arquivo que abre, o código que escreve e quando termina. Dá para mudar o modelo e quanto ele pensa, e ver quanto resta do plano antes da próxima tarefa."),
        ("Como começar", "Instale o NexoControl no seu PC com Windows (grátis e de código aberto), vincule o celular com o código de 6 dígitos e abra a aba VS Code. Ele usa a sua própria assinatura do Claude pelo Claude Code, então não há conta à parte. O guia passo a passo está aqui: guia-vscode-movil.html. Mais sobre o Claude Code pelo celular: claude-code-movil.html."),
        ("Dicas para dar certo", "Dê uma tarefa por vez, diga como conferir («rode os testes») e veja o resultado antes do próximo passo. Para revisões grandes, coloque o PC na TV e use o celular de trackpad e teclado."),
    ]),
}


def main() -> None:
    for idioma, (titulo, desc, partes) in ART.items():
        cuerpo = ""
        for h, p in partes:
            p = escape(p).replace("guia-vscode-movil.html", '<a href="guia-vscode-movil.html">guia-vscode-movil.html</a>')
            p = p.replace("claude-code-movil.html", '<a href="claude-code-movil.html">claude-code-movil.html</a>')
            cuerpo += (f'<p class="entrada">{p}</p>\n' if h is None else f"<h2>{escape(h)}</h2>\n<p>{p}</p>\n")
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
