"""(Ya no genera la portada: la hace herramientas/web_portada.py. Se conserva solo por las rutas comunes.)
Genera docs/es/index.html y docs/pt/index.html a partir de docs/index.html (inglés).

    python herramientas/traducir_web.py

Cada texto inglés tiene que estar en la página: si falta alguno, se para con error (para no publicar medias páginas).
"""
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"

DOMINIO = "https://getnexocontrol.com"

COMUN = [
    ('href="img/', 'href="../img/'), ('src="img/', 'src="../img/'), ('content="img/', 'content="../img/'),
    ('href="fuentes/', 'href="../fuentes/'), ('src="video/', 'src="../video/'), ('poster="video/', 'poster="../video/'),
]

ES = [
    ('<html lang="en">', '<html lang="es">'),
    ("<title>NexoControl: talk to your Windows PC</title>", "<title>NexoControl: habla con tu PC con Windows</title>"),
    ('content="An open-source voice assistant for Windows that runs on your PC and uses your own Claude subscription through Claude Code."',
     'content="Asistente de voz de código abierto para Windows. Funciona en tu PC y usa tu propia suscripción de Claude a través de Claude Code."'),
    ('content="NexoControl: talk to your Windows PC"', 'content="NexoControl: habla con tu PC con Windows"'),
    ('content="Open-source voice assistant for Windows, powered by your own Claude subscription."',
     'content="Asistente de voz de código abierto para Windows que funciona con tu propia suscripción de Claude."'),
    ('aria-label="Sections"', 'aria-label="Secciones"'),
    (">What it does</a>", ">Qué hace</a>"), (">How it works</a>", ">Cómo funciona</a>"), (">Install</a>", ">Instalar</a>"),
    ("Talk to your Windows PC. <b>Claude does the rest.</b>", "Habla con tu PC. <b>Claude hace el resto.</b>"),
    ("An open-source voice assistant that runs on your own computer and uses your own Claude\n          subscription. Quick questions get instant answers; everything else, Claude does for you on your PC.",
     "Un asistente de voz de código abierto que funciona en tu ordenador y usa tu propia suscripción de\n          Claude. Lo sencillo lo contesta al momento y lo demás lo hace Claude en tu PC."),
    (">Install it</a>", ">Instalarlo</a>"), (">See the code</a>", ">Ver el código</a>"),
    ("Early preview for Windows 10 and 11. MIT license.", "Versión preliminar para Windows 10 y 11. Licencia MIT."),
    (">Listening</text>", ">Escuchando</text>"),
    ('<span class="quien">You</span>', '<span class="quien">Tú</span>'),
    ('alt="The NexoControl screen on a PC: live processor, memory and disk data around the core, and a conversation with three real answers."',
     'alt="La pantalla de NexoControl en un PC: datos en directo del procesador, la memoria y el disco alrededor del núcleo, y una conversación con tres respuestas reales."'),
    ("A real session: an instant answer about the PC, the local weather, and a question answered by Claude.",
     "Una sesión real: una respuesta al momento sobre el PC, el tiempo de la ciudad y una pregunta que contesta Claude."),
    ("<h2>What it does</h2>", "<h2>Qué hace</h2>"),
    ("Everything works by voice or by typing, in English, Spanish or Portuguese.",
     "Todo funciona hablando o escribiendo, en español, inglés o portugués."),
    ("<h3>Instant answers</h3><p>Memory, disks, temperatures, the time, the date and the local\n          weather, without waiting for Claude.",
     "<h3>Respuestas al momento</h3><p>Memoria, discos, temperaturas, la hora, la fecha y el tiempo de tu\n          ciudad, sin esperar a Claude."),
    ("<h3>Claude for everything else</h3><p>Open programs and files, search the web, fill in forms,\n          drive any app with the mouse and keyboard. It asks before deleting, spending or sending anything.",
     "<h3>Claude para todo lo demás</h3><p>Abre programas y archivos, busca en internet, rellena formularios\n          y maneja cualquier programa con el ratón y el teclado. Antes de borrar, gastar o enviar algo, te pregunta."),
    ("<h3>Fast in any program</h3><p>A half-second screen view, one-step actions and waits that\n          watch the screen instead of fixed delays. A WhatsApp message goes out in about two seconds.",
     "<h3>Rápido en cualquier programa</h3><p>Mira la pantalla en medio segundo, hace un paso cada vez y espera a\n          que la pantalla cambie en vez de esperar un tiempo fijo. Un WhatsApp sale en unos dos segundos."),
    ("<h3>Gmail, timers and lists</h3><p>Read and search your email, set alarms, reminders and\n          shopping lists, and hear them when it's time.",
     "<h3>Gmail, alarmas y listas</h3><p>Lee y busca en tu correo, pone alarmas y recordatorios, lleva la\n          lista de la compra y te avisa en voz alta cuando toca."),
    ('<h3>From your phone <span class="etiqueta">optional</span></h3><p>Talk to it, see\n          the screen, use the phone as a trackpad, and get a notification when a long task is done.',
     '<h3>Desde el móvil <span class="etiqueta">opcional</span></h3><p>Háblale, mira la\n          pantalla, usa el móvil como ratón y recibe un aviso cuando acabe una tarea larga.'),
    ('<h3>AI images and videos <span class="etiqueta">optional</span></h3><p>The cheapest\n          good model first, switching service on its own when one runs out of credits. It tells you the cost first.',
     '<h3>Imágenes y vídeos con IA <span class="etiqueta">opcional</span></h3><p>Primero el\n          modelo bueno más barato, y si un servicio se queda sin saldo pasa solo a otro. Antes te dice lo que cuesta.'),
    ("<h2>How it works</h2>", "<h2>Cómo funciona</h2>"),
    ("Your voice never leaves the PC as audio. Only the text of what you ask Claude goes out, through your\n        own Claude Code account.",
     "Tu voz no sale del PC como audio (salvo que actives la transcripción por internet). Solo sale el texto de\n        lo que le pides a Claude, por tu propia cuenta de Claude Code."),
    ("<h3>You speak</h3><p>Say “Nexo” and what you want, press the hotkey, or type.",
     "<h3>Hablas</h3><p>Di «Nexo» y lo que quieres, pulsa el atajo de teclado o escribe."),
    ("<h3>It listens locally</h3><p>faster-whisper and Vosk turn your voice into text on your own PC.",
     "<h3>Te escucha en tu PC</h3><p>faster-whisper y Vosk pasan tu voz a texto en tu propio ordenador."),
    ("<h3>Quick or Claude</h3><p>Simple questions are answered on the spot; the rest goes to Claude Code.",
     "<h3>Rápido o Claude</h3><p>Lo sencillo lo contesta al momento y lo demás va a Claude Code."),
    ("<h3>It acts and answers</h3><p>Claude uses your PC's tools, then Nexo tells you what it did, out loud.",
     "<h3>Lo hace y te lo cuenta</h3><p>Claude usa las herramientas de tu PC y Nexo te dice en voz alta lo que ha hecho."),
    ("<h2>Install</h2>", "<h2>Instalar</h2>"),
    ("<p>You need:</p>", "<p>Necesitas:</p>"),
    ("<li>Windows 10 or 11 and Python 3.12</li>", "<li>Windows 10 u 11 y Python 3.12</li>"),
    (">Claude Code</a>, signed in with your Claude subscription</li>", ">Claude Code</a>, con tu suscripción de Claude</li>"),
    ("<li>ffmpeg, for audio from the phone</li>", "<li>ffmpeg, para el audio del móvil</li>"),
    ("<li>A microphone, or just type</li>", "<li>Un micrófono, o escribir</li>"),
    ("<p>Or simply download the ZIP and right-click <b>instalar.ps1</b> &gt; Run with PowerShell: it installs what is\n            missing and sets everything up. The first time, a setup page asks for your language, name, wake word, city and\n            folders.",
     "<p>O descarga el ZIP y haz clic derecho en <b>instalar.ps1</b> &gt; Ejecutar con PowerShell: instala lo que\n            falte y lo deja todo listo. La primera vez, una página te pide el idioma, tu nombre, la palabra para llamarlo,\n            tu ciudad y tus carpetas."),
    (">Full guide</a>", ">Guía completa</a>"),
    ("# speech model for your language: en, es or pt", "# modelo de voz de tu idioma: es, en o pt"),
    ("herramientas\\descargar_modelos.py en", "herramientas\\descargar_modelos.py es"),
    ("<h2>Yours, on your PC</h2>", "<h2>Tuyo, en tu PC</h2>"),
    ("<b>Your own accounts</b>It uses your Claude subscription and your own Gmail or services. No middleman account.",
     "<b>Tus propias cuentas</b>Usa tu suscripción de Claude y tu Gmail o tus servicios. Sin cuentas de intermediarios."),
    ("<b>Keys stay outside</b>Keys and personal data live in your user folder, never in the project.",
     "<b>Las claves, aparte</b>Las claves y los datos personales se guardan en tu carpeta de usuario, nunca en el proyecto."),
    ("<b>Open source</b>MIT license. Read every line, change what you want.",
     "<b>Código abierto</b>Licencia MIT. Puedes leer cada línea y cambiar lo que quieras."),
    ("NexoControl · MIT license · An independent project, not affiliated with Anthropic. It runs Claude Code;\n      Claude is a trademark of Anthropic.",
     "NexoControl · Licencia MIT · Proyecto independiente, sin relación con Anthropic. Usa Claude Code;\n      Claude es una marca de Anthropic."),
    ('["What\'s the weather like?", "In Lisbon it\'s 12 degrees now, partly cloudy."]',
     '["¿Qué tiempo hace?", "En Lisboa ahora hace 12 grados, parcialmente nublado."]'),
    ('["What can you do for me?", "I can run this computer for you by voice: open and close programs, manage files and windows…"]',
     '["¿Qué puedes hacer por mí?", "Puedo manejar este ordenador por ti con la voz: abrir y cerrar programas, ordenar archivos y ventanas…"]'),
    ('["Send me the video on WhatsApp.", "Done, I\'ve sent it to your WhatsApp chat."]',
     '["Mándame el vídeo por WhatsApp.", "Hecho, te lo he mandado a tu chat de WhatsApp."]'),
    ('estado.textContent = "Listening";', 'estado.textContent = "Escuchando";'),
    ('estado.textContent = "Thinking";', 'estado.textContent = "Pensando";'),
    ('estado.textContent = "Speaking";', 'estado.textContent = "Hablando";'),
    # sección del vídeo y pie (29-nov-2026)
    (">Video</a>", ">Vídeo</a>"),
    ("nexocontrol-en.mp4", "nexocontrol-es.mp4"), ("portada-en.jpg", "portada-es.jpg"),
    ('aria-label="NexoControl ad, 92 seconds, with voice-over"', 'aria-label="Anuncio de NexoControl, 92 segundos, con voz"'),
    ("<h2>See it in 90 seconds</h2>", "<h2>Míralo en 90 segundos</h2>"),
    ("The phone and computer screens are the real app. Some scenes around them were created with AI to show\n          where you might be.",
     "Las pantallas del móvil y del ordenador son las del programa de verdad. Algunas escenas de alrededor\n          están hechas con IA para mostrar dónde podrías estar."),
    ("Give VS Code a task from your phone and watch it code at home.", "Le das una tarea a VS Code desde el móvil y ves cómo programa en casa."),
    ("The Nexo tab: your PC's temperatures, status and Claude usage, live.", "La pestaña Nexo: temperaturas, estado del PC y uso de Claude, en directo."),
    ("Ask Nexo for something else while VS Code keeps working.", "Le pides otra cosa a Nexo mientras VS Code sigue trabajando."),
    ("Your PC on any TV, with the phone as a trackpad and keyboard.", "Tu PC en cualquier tele, con el móvil como trackpad y teclado."),
    ('aria-label="About and legal"><a href="about.html">About and contact</a><a href="privacy.html">Privacy</a><a href="code-signing.html">Code signing policy</a><a href="terms.html">Terms of use</a>',
     'aria-label="Sobre el proyecto y legal"><a href="about.html">Quiénes somos y contacto</a><a href="privacy.html">Privacidad</a><a href="code-signing.html">Firma de código</a><a href="terms.html">Condiciones de uso</a>'),
]

PT = [
    ('<html lang="en">', '<html lang="pt-BR">'),
    ("<title>NexoControl: talk to your Windows PC</title>", "<title>NexoControl: fale com o seu PC com Windows</title>"),
    ('content="An open-source voice assistant for Windows that runs on your PC and uses your own Claude subscription through Claude Code."',
     'content="Assistente de voz de código aberto para Windows. Roda no seu PC e usa a sua própria assinatura do Claude pelo Claude Code."'),
    ('content="NexoControl: talk to your Windows PC"', 'content="NexoControl: fale com o seu PC com Windows"'),
    ('content="Open-source voice assistant for Windows, powered by your own Claude subscription."',
     'content="Assistente de voz de código aberto para Windows que funciona com a sua própria assinatura do Claude."'),
    ('aria-label="Sections"', 'aria-label="Seções"'),
    (">What it does</a>", ">O que faz</a>"), (">How it works</a>", ">Como funciona</a>"), (">Install</a>", ">Instalar</a>"),
    ("Talk to your Windows PC. <b>Claude does the rest.</b>", "Fale com o seu PC. <b>O Claude faz o resto.</b>"),
    ("An open-source voice assistant that runs on your own computer and uses your own Claude\n          subscription. Quick questions get instant answers; everything else, Claude does for you on your PC.",
     "Um assistente de voz de código aberto que roda no seu computador e usa a sua própria assinatura do\n          Claude. O que é simples ele responde na hora, e o resto o Claude faz no seu PC."),
    (">Install it</a>", ">Instalar</a>"), (">See the code</a>", ">Ver o código</a>"),
    ("Early preview for Windows 10 and 11. MIT license.", "Versão preliminar para Windows 10 e 11. Licença MIT."),
    (">Listening</text>", ">Ouvindo</text>"),
    ('<span class="quien">You</span>', '<span class="quien">Você</span>'),
    ('alt="The NexoControl screen on a PC: live processor, memory and disk data around the core, and a conversation with three real answers."',
     'alt="A tela do NexoControl num PC: dados ao vivo do processador, da memória e do disco em volta do núcleo, e uma conversa com três respostas reais."'),
    ("A real session: an instant answer about the PC, the local weather, and a question answered by Claude.",
     "Uma sessão real: uma resposta na hora sobre o PC, o tempo na cidade e uma pergunta respondida pelo Claude."),
    ("<h2>What it does</h2>", "<h2>O que faz</h2>"),
    ("Everything works by voice or by typing, in English, Spanish or Portuguese.",
     "Tudo funciona falando ou digitando, em português, inglês ou espanhol."),
    ("<h3>Instant answers</h3><p>Memory, disks, temperatures, the time, the date and the local\n          weather, without waiting for Claude.",
     "<h3>Respostas na hora</h3><p>Memória, discos, temperaturas, a hora, a data e o tempo na sua\n          cidade, sem esperar o Claude."),
    ("<h3>Claude for everything else</h3><p>Open programs and files, search the web, fill in forms,\n          drive any app with the mouse and keyboard. It asks before deleting, spending or sending anything.",
     "<h3>O Claude para o resto</h3><p>Abre programas e arquivos, pesquisa na internet, preenche formulários\n          e usa qualquer programa com o mouse e o teclado. Antes de apagar, gastar ou enviar algo, ele pergunta."),
    ("<h3>Fast in any program</h3><p>A half-second screen view, one-step actions and waits that\n          watch the screen instead of fixed delays. A WhatsApp message goes out in about two seconds.",
     "<h3>Rápido em qualquer programa</h3><p>Olha a tela em meio segundo, faz um passo de cada vez e espera a\n          tela mudar em vez de esperar um tempo fixo. Uma mensagem de WhatsApp sai em uns dois segundos."),
    ("<h3>Gmail, timers and lists</h3><p>Read and search your email, set alarms, reminders and\n          shopping lists, and hear them when it's time.",
     "<h3>Gmail, alarmes e listas</h3><p>Lê e pesquisa o seu e-mail, põe alarmes e lembretes, cuida da\n          lista de compras e avisa em voz alta na hora certa."),
    ('<h3>From your phone <span class="etiqueta">optional</span></h3><p>Talk to it, see\n          the screen, use the phone as a trackpad, and get a notification when a long task is done.',
     '<h3>Pelo celular <span class="etiqueta">opcional</span></h3><p>Fale com ele, veja a\n          tela, use o celular como mouse e receba um aviso quando uma tarefa longa terminar.'),
    ('<h3>AI images and videos <span class="etiqueta">optional</span></h3><p>The cheapest\n          good model first, switching service on its own when one runs out of credits. It tells you the cost first.',
     '<h3>Imagens e vídeos com IA <span class="etiqueta">opcional</span></h3><p>Primeiro o\n          modelo bom mais barato, e se um serviço fica sem crédito ele passa sozinho para outro. Antes diz quanto custa.'),
    ("<h2>How it works</h2>", "<h2>Como funciona</h2>"),
    ("Your voice never leaves the PC as audio. Only the text of what you ask Claude goes out, through your\n        own Claude Code account.",
     "A sua voz não sai do PC como áudio (a não ser que você ative a transcrição pela internet). Só sai o texto\n        do que você pede ao Claude, pela sua própria conta do Claude Code."),
    ("<h3>You speak</h3><p>Say “Nexo” and what you want, press the hotkey, or type.",
     "<h3>Você fala</h3><p>Diga “Nexo” e o que quer, aperte o atalho de teclado ou digite."),
    ("<h3>It listens locally</h3><p>faster-whisper and Vosk turn your voice into text on your own PC.",
     "<h3>Ele ouve no seu PC</h3><p>faster-whisper e Vosk transformam a sua voz em texto no seu próprio computador."),
    ("<h3>Quick or Claude</h3><p>Simple questions are answered on the spot; the rest goes to Claude Code.",
     "<h3>Rápido ou Claude</h3><p>O que é simples ele responde na hora, e o resto vai para o Claude Code."),
    ("<h3>It acts and answers</h3><p>Claude uses your PC's tools, then Nexo tells you what it did, out loud.",
     "<h3>Faz e conta</h3><p>O Claude usa as ferramentas do seu PC e o Nexo diz em voz alta o que fez."),
    ("<h2>Install</h2>", "<h2>Instalar</h2>"),
    ("<p>You need:</p>", "<p>Você precisa de:</p>"),
    ("<li>Windows 10 or 11 and Python 3.12</li>", "<li>Windows 10 ou 11 e Python 3.12</li>"),
    (">Claude Code</a>, signed in with your Claude subscription</li>", ">Claude Code</a>, com a sua assinatura do Claude</li>"),
    ("<li>ffmpeg, for audio from the phone</li>", "<li>ffmpeg, para o áudio do celular</li>"),
    ("<li>A microphone, or just type</li>", "<li>Um microfone, ou digitar</li>"),
    ("<p>Or simply download the ZIP and right-click <b>instalar.ps1</b> &gt; Run with PowerShell: it installs what is\n            missing and sets everything up. The first time, a setup page asks for your language, name, wake word, city and\n            folders.",
     "<p>Ou baixe o ZIP e clique com o botão direito em <b>instalar.ps1</b> &gt; Executar com o PowerShell: ele instala\n            o que falta e deixa tudo pronto. Na primeira vez, uma página pede o idioma, o seu nome, a palavra para chamá-lo,\n            a sua cidade e as suas pastas."),
    (">Full guide</a>", ">Guia completo</a>"),
    ("# speech model for your language: en, es or pt", "# modelo de voz do seu idioma: pt, en ou es"),
    ("herramientas\\descargar_modelos.py en", "herramientas\\descargar_modelos.py pt"),
    ("<h2>Yours, on your PC</h2>", "<h2>Seu, no seu PC</h2>"),
    ("<b>Your own accounts</b>It uses your Claude subscription and your own Gmail or services. No middleman account.",
     "<b>As suas contas</b>Usa a sua assinatura do Claude e o seu Gmail ou os seus serviços. Sem conta de intermediário."),
    ("<b>Keys stay outside</b>Keys and personal data live in your user folder, never in the project.",
     "<b>As chaves ficam fora</b>As chaves e os dados pessoais ficam na sua pasta de usuário, nunca no projeto."),
    ("<b>Open source</b>MIT license. Read every line, change what you want.",
     "<b>Código aberto</b>Licença MIT. Você pode ler cada linha e mudar o que quiser."),
    ("NexoControl · MIT license · An independent project, not affiliated with Anthropic. It runs Claude Code;\n      Claude is a trademark of Anthropic.",
     "NexoControl · Licença MIT · Projeto independente, sem ligação com a Anthropic. Usa o Claude Code;\n      Claude é uma marca da Anthropic."),
    ('["What\'s the weather like?", "In Lisbon it\'s 12 degrees now, partly cloudy."]',
     '["Como está o tempo?", "Em Lisboa agora faz 12 graus, parcialmente nublado."]'),
    ('["What can you do for me?", "I can run this computer for you by voice: open and close programs, manage files and windows…"]',
     '["O que você pode fazer por mim?", "Posso usar este computador por você com a voz: abrir e fechar programas, organizar arquivos e janelas…"]'),
    ('["Send me the video on WhatsApp.", "Done, I\'ve sent it to your WhatsApp chat."]',
     '["Me manda o vídeo pelo WhatsApp.", "Pronto, mandei para o seu chat do WhatsApp."]'),
    ('estado.textContent = "Listening";', 'estado.textContent = "Ouvindo";'),
    ('estado.textContent = "Thinking";', 'estado.textContent = "Pensando";'),
    ('estado.textContent = "Speaking";', 'estado.textContent = "Falando";'),
    # seção do vídeo e rodapé (29-nov-2026)
    (">Video</a>", ">Vídeo</a>"),
    ("nexocontrol-en.mp4", "nexocontrol-es.mp4"), ("portada-en.jpg", "portada-es.jpg"),
    ('aria-label="NexoControl ad, 92 seconds, with voice-over"', 'aria-label="Anúncio do NexoControl, 92 segundos, narrado em espanhol"'),
    ("<h2>See it in 90 seconds</h2>", "<h2>Veja em 90 segundos</h2>"),
    ("The phone and computer screens are the real app. Some scenes around them were created with AI to show\n          where you might be.",
     "As telas do celular e do computador são do programa de verdade. Algumas cenas ao redor foram feitas\n          com IA para mostrar onde você pode estar. Narração em espanhol."),
    ("Give VS Code a task from your phone and watch it code at home.", "Você dá uma tarefa ao VS Code pelo celular e vê ele programar em casa."),
    ("The Nexo tab: your PC's temperatures, status and Claude usage, live.", "A aba Nexo: temperaturas, estado do PC e uso do Claude, ao vivo."),
    ("Ask Nexo for something else while VS Code keeps working.", "Você pede outra coisa ao Nexo enquanto o VS Code continua trabalhando."),
    ("Your PC on any TV, with the phone as a trackpad and keyboard.", "Seu PC em qualquer TV, com o celular como trackpad e teclado."),
    ('aria-label="About and legal"><a href="about.html">About and contact</a><a href="privacy.html">Privacy</a><a href="code-signing.html">Code signing policy</a><a href="terms.html">Terms of use</a>',
     'aria-label="Sobre o projeto e legal"><a href="about.html">Quem somos e contato</a><a href="privacy.html">Privacidade</a><a href="code-signing.html">Assinatura de código</a><a href="terms.html">Termos de uso</a>'),
]

IDIOMAS = {"es": ES, "pt": PT}


def selector(actual: str, raiz: str) -> str:
    """Enlaces EN · ES · PT para la barra (raiz: «» en la inglesa, «../» en las otras)."""
    enlaces = []
    for codigo, ruta in (("en", f"{raiz}index.html" if raiz else "index.html"), ("es", f"{raiz}es/"), ("pt", f"{raiz}pt/")):
        if codigo == actual:
            enlaces.append(f'<a aria-current="page" lang="{codigo}">{codigo.upper()}</a>')
        else:
            enlaces.append(f'<a href="{ruta}" lang="{codigo}" hreflang="{codigo}">{codigo.upper()}</a>')
    return '<span class="idiomas">' + " ".join(enlaces) + "</span>"


def traducir(ingles: str, pares: list) -> str:
    t = ingles
    for viejo, nuevo in COMUN:  # rutas: solo si están
        t = t.replace(viejo, nuevo)
    for viejo, nuevo in pares:
        if viejo not in t:
            raise ValueError(f"No está en la página inglesa: {viejo[:70]!r}")
        t = t.replace(viejo, nuevo)
    return t


def main() -> None:
    ingles = (DOCS / "index.html").read_text(encoding="utf-8")
    for codigo, pares in IDIOMAS.items():
        t = traducir(ingles, pares)
        viejo = '<span class="idiomas"><a aria-current="page" lang="en">EN</a> <a href="es/" lang="es" hreflang="es">ES</a> <a href="pt/" lang="pt" hreflang="pt">PT</a></span>'
        if viejo not in t:
            raise ValueError("Falta el selector de idioma en la página inglesa")
        t = t.replace(viejo, selector(codigo, "../")).replace('hreflang="en" href="index.html"', 'hreflang="en" href="../"')
        t = t.replace('hreflang="es" href="es/"', 'hreflang="es" href="../es/"').replace('hreflang="pt-BR" href="pt/"', 'hreflang="pt-BR" href="../pt/"')
        for etiqueta in ('<link rel="canonical" href="{}/">', '<meta property="og:url" content="{}/">'):  # la dirección propia de cada idioma
            t = t.replace(etiqueta.format(DOMINIO), etiqueta.format(f"{DOMINIO}/{codigo}"))
        destino = DOCS / codigo / "index.html"
        destino.parent.mkdir(exist_ok=True)
        destino.write_text(t, encoding="utf-8")
        print("Hecha", destino.relative_to(DOCS.parent))


if __name__ == "__main__":
    main()
