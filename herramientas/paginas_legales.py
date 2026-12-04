"""Genera las páginas «Quiénes somos y contacto», «Privacidad» y «Condiciones de uso» de la web, en inglés, español y
portugués (docs/about.html, docs/es/about.html, docs/pt/about.html…), con el mismo aspecto que la portada.

    python herramientas/paginas_legales.py

Todo lo que dicen está comprobado en el código (a qué servicios se conecta el programa) y en el servidor (sin registros de
visitas, letras y vídeo alojados aquí). Si cambia algo de eso, hay que cambiar el texto.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_comun  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent / "docs"
DOMINIO = "https://getnexocontrol.com"
CORREO = "hola@getnexocontrol.com"
REPO = "https://github.com/nexo-control/nexo-control"
FECHA = {"en": "3 December 2026", "es": "3 de diciembre de 2026", "pt": "3 de dezembro de 2026"}
CARPETA = {"en": "", "es": "es/", "pt": "pt/"}
HTML_LANG = {"en": "en", "es": "es", "pt": "pt-BR"}

COMUN = {
    "en": {"volver": "Back to the home page", "actualizado": "Last updated", "nav": "About and legal", "pro": "NexoControl Pro", "faq": "FAQ", "guia-vscode-movil": "VS Code from your phone",
           "about": "About and contact", "privacy": "Privacy", "code-signing": "Code signing policy", "terms": "Terms of use",
           "pie": "NexoControl · MIT license · An independent project, not affiliated with Anthropic or Microsoft. "
                  "Claude is a trademark of Anthropic; VS Code is a trademark of Microsoft."},
    "es": {"volver": "Volver a la portada", "actualizado": "Última actualización", "nav": "Sobre el proyecto y legal", "pro": "NexoControl Pro", "faq": "Preguntas frecuentes", "guia-vscode-movil": "VS Code desde el móvil",
           "about": "Quiénes somos y contacto", "privacy": "Privacidad", "code-signing": "Firma de código", "terms": "Condiciones de uso",
           "pie": "NexoControl · Licencia MIT · Proyecto independiente, sin relación con Anthropic ni Microsoft. "
                  "Claude es una marca de Anthropic; VS Code es una marca de Microsoft."},
    "pt": {"volver": "Voltar à página inicial", "actualizado": "Última atualização", "nav": "Sobre o projeto e legal", "pro": "NexoControl Pro", "faq": "Perguntas frequentes", "guia-vscode-movil": "VS Code pelo celular",
           "about": "Quem somos e contato", "privacy": "Privacidade", "code-signing": "Assinatura de código", "terms": "Termos de uso",
           "pie": "NexoControl · Licença MIT · Projeto independente, sem ligação com a Anthropic nem a Microsoft. "
                  "Claude é uma marca da Anthropic; VS Code é uma marca da Microsoft."},
}

# ---------------------------------------------------------------- contenido
PAGINAS = {
    "about": {
        "en": ("About NexoControl", "Who makes NexoControl, what it is for and how to reach us.", f"""
<p class="entrada">NexoControl is an open-source voice assistant for Windows. You talk to your PC, or to your phone when
you are away, and Claude does the work on your own computer.</p>
<h2>Who makes it</h2>
<p>NexoControl is an independent project built by one developer, who uses it every day. It started as a personal
assistant and is now being opened up so anyone can install it. There is no company and no investors behind it yet.</p>
<h2>What it is for</h2>
<p>For people who want their computer to keep working while they are somewhere else: give VS Code a coding task from
your phone, check the PC's temperatures and Claude usage, ask for research or a website, or put the screen on a TV and
use the phone as a trackpad.</p>
<h2>How it is made</h2>
<p>It runs on your own computer and uses your own Claude subscription through Claude Code. Speech recognition and the
voice run locally. The code is public under the MIT license, so anyone can read it, check it and change it.</p>
<h2>Contact</h2>
<p>Write to <a href="mailto:{CORREO}">{CORREO}</a> for questions, bugs, ideas or press. You can also open an issue on
<a href="{REPO}">GitHub</a>. We usually answer within a few days.</p>
"""),
        "es": ("Quiénes somos", "Quién hace NexoControl, para qué sirve y cómo contactar.", f"""
<p class="entrada">NexoControl es un asistente de voz de código abierto para Windows. Le hablas a tu PC, o al móvil
cuando estás fuera, y Claude hace el trabajo en tu propio ordenador.</p>
<h2>Quién lo hace</h2>
<p>NexoControl es un proyecto independiente de una sola persona, que lo usa a diario. Empezó como un asistente personal
y ahora se abre para que cualquiera pueda instalarlo. De momento no hay empresa ni inversores detrás.</p>
<h2>Para qué sirve</h2>
<p>Para quien quiere que su ordenador siga trabajando mientras está en otro sitio: darle a VS Code una tarea de
programación desde el móvil, ver las temperaturas del PC y el uso de Claude, pedir que busque información o que cree
una web, o poner la pantalla en la tele y usar el móvil como trackpad.</p>
<h2>Cómo está hecho</h2>
<p>Funciona en tu ordenador y usa tu propia suscripción de Claude a través de Claude Code. El reconocimiento de voz y la
voz funcionan en el propio PC. El código es público con licencia MIT: cualquiera puede leerlo, revisarlo y cambiarlo.</p>
<h2>Contacto</h2>
<p>Escribe a <a href="mailto:{CORREO}">{CORREO}</a> para dudas, fallos, ideas o prensa. También puedes abrir una
incidencia en <a href="{REPO}">GitHub</a>. Solemos contestar en unos días.</p>
"""),
        "pt": ("Quem somos", "Quem faz o NexoControl, para que serve e como entrar em contato.", f"""
<p class="entrada">O NexoControl é um assistente de voz de código aberto para Windows. Você fala com o seu PC, ou com o
celular quando está fora, e o Claude faz o trabalho no seu próprio computador.</p>
<h2>Quem faz</h2>
<p>O NexoControl é um projeto independente de uma única pessoa, que o usa todos os dias. Começou como um assistente
pessoal e agora está sendo aberto para que qualquer um possa instalá-lo. Por enquanto não há empresa nem investidores.</p>
<h2>Para que serve</h2>
<p>Para quem quer que o computador continue trabalhando enquanto está em outro lugar: dar ao VS Code uma tarefa de
programação pelo celular, ver as temperaturas do PC e o uso do Claude, pedir uma pesquisa ou um site, ou colocar a tela
na TV e usar o celular como trackpad.</p>
<h2>Como é feito</h2>
<p>Funciona no seu computador e usa a sua própria assinatura do Claude por meio do Claude Code. O reconhecimento de voz e
a voz funcionam no próprio PC. O código é público com licença MIT: qualquer pessoa pode ler, revisar e alterar.</p>
<h2>Contato</h2>
<p>Escreva para <a href="mailto:{CORREO}">{CORREO}</a> com dúvidas, erros, ideias ou imprensa. Você também pode abrir uma
issue no <a href="{REPO}">GitHub</a>. Costumamos responder em poucos dias.</p>
"""),
    },
    "privacy": {
        "en": ("Privacy", "What data NexoControl and this website handle, and where it goes.", f"""
<p class="entrada">Short version: this website collects nothing about you, and the program keeps your data on your own
computer. When it needs an outside service, it uses your own account with that service.</p>
<h2>This website</h2>
<ul>
<li>No cookies, no analytics, no ads and no tracking.</li>
<li>Fonts and the video are served from our own server, so your browser does not contact Google or anyone else.</li>
<li>Our server does not keep a log of visits.</li>
<li>If you email us, your message reaches our inbox through Cloudflare's email forwarding. We use it only to answer you
and do not share it.</li>
</ul>
<h2>The program</h2>
<p>NexoControl runs on your PC. We, the people who make it, never receive your voice, your files, your conversations or
your keys. It only sends our server the anonymous data explained below, and you can turn that off. Your settings and keys
are stored in your Windows user folder.</p>
<p>Some features need an outside service. Each one only works if you use it, and it goes straight from your PC to that
service, with your own account:</p>
<ul>
<li><b>Claude (Anthropic).</b> What you ask Claude, and what Claude needs to do the task, goes to Anthropic through your
Claude Code account. Anthropic's own privacy policy applies.</li>
<li><b>Speech.</b> Recognition and the voice run on your PC. If you turn on Groq transcription, your recorded audio is
sent to Groq. If the local voice is not available, the backup voice sends the text to be spoken to Microsoft's speech
service.</li>
<li><b>Weather.</b> Your city's coordinates are sent to Open-Meteo to get the forecast.</li>
<li><b>Gmail.</b> If you connect it, NexoControl talks to Google with an app password stored on your PC.</li>
<li><b>Phone and remote screen.</b> They go through a small server that you own and set up. Nobody else's server is in
the middle.</li>
<li><b>AI images and videos.</b> If you use them, your prompt goes to the service you chose (for example KIE, fal.ai,
Runway or Higgsfield). It always tells you the cost and waits for your yes.</li>
<li><b>Our server (anonymous data).</b> Every few minutes the program sends our server a random installation number
that is not linked to you, the version, your Windows version, the language and how many times each feature was used (only
counts). It also sends error messages with personal data removed, and a one-line summary of each case handled by the
support assistant, never the conversation. You can turn this off when installing or later in Services &gt; Version. With
Pro, the installation number, the version and your Pro key are still sent to check your licence.</li>
<li><b>Updates.</b> Every few hours the program asks getnexocontrol.com whether there is a new version. Nothing about you
is sent. Updates are signed and are only installed when you press Update.</li>
<li><b>Pro.</b> With Pro, your phone reaches your PC through our server, over HTTPS.</li>
<li><b>Downloads.</b> During installation, speech and voice models are downloaded from Hugging Face.</li>
</ul>
<h2>Your rights</h2>
<p>We only hold the random installation number with its anonymous counts and, with Pro, your PayPal subscription
number. To have them deleted, write to us. To remove everything the program
stored, run <code>desinstalar.ps1</code> and delete the NexoControl folder and <code>%USERPROFILE%\\.jarvis</code>. For
any question, write to <a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
        "es": ("Privacidad", "Qué datos manejan NexoControl y esta web, y adónde van.", f"""
<p class="entrada">En resumen: esta web no recoge nada sobre ti, y el programa guarda tus datos en tu propio ordenador.
Cuando necesita un servicio de fuera, usa tu propia cuenta en ese servicio.</p>
<h2>Esta web</h2>
<ul>
<li>Sin cookies, sin estadísticas, sin anuncios y sin seguimiento.</li>
<li>Las letras y el vídeo salen de nuestro propio servidor: tu navegador no se conecta a Google ni a nadie más.</li>
<li>Nuestro servidor no guarda registro de las visitas.</li>
<li>Si nos escribes, tu mensaje llega a nuestro correo a través del reenvío de Cloudflare. Solo lo usamos para
contestarte y no lo compartimos.</li>
</ul>
<h2>El programa</h2>
<p>NexoControl funciona en tu PC. Quienes lo hacemos nunca recibimos tu voz, tus archivos, tus conversaciones ni tus
claves. Solo manda a nuestro servidor los datos anónimos que se explican abajo, y puedes apagarlos. Tu configuración y
tus claves se guardan en tu carpeta de usuario de Windows.</p>
<p>Algunas funciones necesitan un servicio de fuera. Cada una solo actúa si la usas, y va directa de tu PC a ese servicio
con tu propia cuenta:</p>
<ul>
<li><b>Claude (Anthropic).</b> Lo que le pides a Claude, y lo que Claude necesita para hacerlo, va a Anthropic a través de
tu cuenta de Claude Code. Se aplica la política de privacidad de Anthropic.</li>
<li><b>Voz.</b> El reconocimiento y la voz funcionan en tu PC. Si activas la transcripción de Groq, el audio grabado se
envía a Groq. Si la voz local no está disponible, la voz de reserva manda el texto que va a decir al servicio de voz de
Microsoft.</li>
<li><b>El tiempo.</b> Se envían las coordenadas de tu ciudad a Open-Meteo para saber la previsión.</li>
<li><b>Gmail.</b> Si lo conectas, NexoControl habla con Google con una contraseña de aplicación guardada en tu PC.</li>
<li><b>Móvil y pantalla a distancia.</b> Pasan por un servidor pequeño que es tuyo y que configuras tú. No hay ningún
servidor de otra persona en medio.</li>
<li><b>Imágenes y vídeos con IA.</b> Si los usas, lo que pides va al servicio que elijas (por ejemplo KIE, fal.ai, Runway
o Higgsfield). Siempre te dice antes lo que cuesta y espera a tu sí.</li>
<li><b>Nuestro servidor (datos anónimos).</b> Cada pocos minutos el programa manda a nuestro servidor un número de
instalación al azar que no va unido a ti, la versión, la versión de Windows, el idioma y cuántas veces se ha usado cada
función (solo cuentas). También manda los errores, quitando los datos personales, y una línea de resumen de cada caso que
atiende el asistente técnico, nunca la conversación. Puedes apagarlo al instalar o después en Servicios &gt; Versión. Con
Pro se siguen mandando el número de instalación, la versión y tu clave de Pro para comprobar la licencia.</li>
<li><b>Actualizaciones.</b> Cada pocas horas el programa pregunta a getnexocontrol.com si hay una versión nueva. No se
manda nada tuyo. Las actualizaciones van firmadas y solo se instalan cuando pulsas Actualizar.</li>
<li><b>Pro.</b> Con Pro, el móvil llega a tu PC a través de nuestro servidor, por HTTPS.</li>
<li><b>Descargas.</b> Al instalarlo, los modelos de voz se descargan de Hugging Face.</li>
</ul>
<h2>Tus derechos</h2>
<p>Solo guardamos el número de instalación al azar con sus cuentas anónimas y, con Pro, tu número de suscripción de
PayPal. Para que los borremos, escríbenos. Para quitar todo lo que guardó el
programa, ejecuta <code>desinstalar.ps1</code> y borra la carpeta de NexoControl y <code>%USERPROFILE%\\.jarvis</code>.
Para cualquier duda, escribe a <a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
        "pt": ("Privacidade", "Quais dados o NexoControl e este site tratam, e para onde vão.", f"""
<p class="entrada">Em resumo: este site não coleta nada sobre você, e o programa guarda os seus dados no seu próprio
computador. Quando precisa de um serviço externo, usa a sua própria conta nesse serviço.</p>
<h2>Este site</h2>
<ul>
<li>Sem cookies, sem estatísticas, sem anúncios e sem rastreamento.</li>
<li>As fontes e o vídeo vêm do nosso próprio servidor: o seu navegador não se conecta ao Google nem a mais ninguém.</li>
<li>O nosso servidor não guarda registro das visitas.</li>
<li>Se você nos escrever, a mensagem chega ao nosso e-mail pelo encaminhamento da Cloudflare. Só a usamos para responder
e não a compartilhamos.</li>
</ul>
<h2>O programa</h2>
<p>O NexoControl funciona no seu PC. Quem o faz nunca recebe a sua voz, os seus arquivos, as suas conversas nem as suas
chaves. Ele só envia ao nosso servidor os dados anônimos explicados abaixo, e você pode desligar isso. A sua configuração
e as suas chaves ficam na sua pasta de usuário do Windows.</p>
<p>Algumas funções precisam de um serviço externo. Cada uma só age se você a usar, e vai direto do seu PC para esse
serviço com a sua própria conta:</p>
<ul>
<li><b>Claude (Anthropic).</b> O que você pede ao Claude, e o que o Claude precisa para fazer, vai para a Anthropic pela
sua conta do Claude Code. Vale a política de privacidade da Anthropic.</li>
<li><b>Voz.</b> O reconhecimento e a voz funcionam no seu PC. Se você ativar a transcrição do Groq, o áudio gravado é
enviado ao Groq. Se a voz local não estiver disponível, a voz reserva envia o texto a ser falado ao serviço de voz da
Microsoft.</li>
<li><b>Tempo.</b> As coordenadas da sua cidade são enviadas ao Open-Meteo para obter a previsão.</li>
<li><b>Gmail.</b> Se você conectar, o NexoControl fala com o Google com uma senha de app guardada no seu PC.</li>
<li><b>Celular e tela remota.</b> Passam por um pequeno servidor que é seu e que você configura. Não há servidor de outra
pessoa no meio.</li>
<li><b>Imagens e vídeos com IA.</b> Se você usar, o pedido vai ao serviço que escolher (por exemplo KIE, fal.ai, Runway ou
Higgsfield). Ele sempre informa o custo antes e espera o seu sim.</li>
<li><b>Nosso servidor (dados anônimos).</b> A cada poucos minutos o programa envia ao nosso servidor um número de
instalação aleatório que não está ligado a você, a versão, a versão do Windows, o idioma e quantas vezes cada função foi
usada (só contagens). Também envia os erros, sem dados pessoais, e uma linha de resumo de cada caso atendido pelo
assistente técnico, nunca a conversa. Você pode desligar isso ao instalar ou depois em Serviços &gt; Versão. Com o Pro,
continuam indo o número de instalação, a versão e a sua chave do Pro para conferir a licença.</li>
<li><b>Atualizações.</b> A cada poucas horas o programa pergunta ao getnexocontrol.com se há uma versão nova. Nada seu é
enviado. As atualizações são assinadas e só são instaladas quando você toca em Atualizar.</li>
<li><b>Pro.</b> Com o Pro, o celular chega ao seu PC pelo nosso servidor, por HTTPS.</li>
<li><b>Downloads.</b> Na instalação, os modelos de voz são baixados do Hugging Face.</li>
</ul>
<h2>Seus direitos</h2>
<p>Só guardamos o número de instalação aleatório com suas contagens anônimas e, com o Pro, o seu número de assinatura
do PayPal. Para apagá-los, escreva para nós. Para remover tudo o que o programa
guardou, rode <code>desinstalar.ps1</code> e apague a pasta do NexoControl e <code>%USERPROFILE%\\.jarvis</code>. Para
qualquer dúvida, escreva para <a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
    },
    "terms": {
        "en": ("Terms of use", "The terms for using NexoControl and this website.", f"""
<p class="entrada">NexoControl is free, open-source software under the MIT license. These are the plain-language rules
that come with it.</p>
<h2>The license</h2>
<p>You can use, copy, change and share NexoControl, including for commercial use, as long as you keep the copyright and
license notice. The full text is in the <a href="{REPO}/blob/main/LICENSE">LICENSE file</a>.</p>
<h2>No warranty</h2>
<p>It is an early preview, provided "as is", without any warranty. It controls your computer on your behalf, so keep
backups and check what it does with important files. We are not liable for any damage or loss caused by using it.</p>
<h2>Your accounts and costs</h2>
<ul>
<li>You need your own Claude subscription or Anthropic API key, and you must follow
<a href="https://www.anthropic.com/legal">Anthropic's terms</a>.</li>
<li>Paid services you connect (AI images and videos, your own server) are billed by those providers, not by us. The
program always shows the cost and waits for your yes before spending.</li>
<li>You are responsible for what you ask it to do, and for using other people's websites and services according to their
rules.</li>
</ul>
<h2>NexoControl Pro (paid plan)</h2>
<p>Pro is an optional subscription paid through PayPal: $20 for the program when you subscribe (launch price), then a $5 monthly fee. It gives your PC a private address on our
server so you can reach it from your phone anywhere, for up to 3 computers. You can cancel at any time from your PayPal
account; the $20 for the program is not refunded, Pro keeps working until the end of the month you already paid, and the free version keeps working as before.
If something is wrong with a charge, write to <a href="mailto:{CORREO}">{CORREO}</a> and we will sort it out with you.</p>
<h2>Trademarks</h2>
<p>NexoControl is an independent project. It is not affiliated with, endorsed by or sponsored by Anthropic or Microsoft.
Claude is a trademark of Anthropic. VS Code and Windows are trademarks of Microsoft.</p>
<h2>Changes and contact</h2>
<p>We may update these terms; the date below shows the latest version. Questions:
<a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
        "es": ("Condiciones de uso", "Las condiciones para usar NexoControl y esta web.", f"""
<p class="entrada">NexoControl es software libre y de código abierto con licencia MIT. Estas son, en lenguaje sencillo,
las reglas que lo acompañan.</p>
<h2>La licencia</h2>
<p>Puedes usar, copiar, cambiar y compartir NexoControl, también con fines comerciales, siempre que mantengas el aviso de
derechos de autor y de licencia. El texto completo está en el <a href="{REPO}/blob/main/LICENSE">archivo LICENSE</a>.</p>
<h2>Sin garantía</h2>
<p>Es una versión preliminar y se ofrece «tal cual», sin garantía de ningún tipo. Maneja tu ordenador por ti, así que
guarda copias de seguridad y revisa lo que hace con archivos importantes. No respondemos de daños o pérdidas causados por
su uso.</p>
<h2>Tus cuentas y gastos</h2>
<ul>
<li>Necesitas tu propia suscripción de Claude o una clave de la API de Anthropic, y debes cumplir las
<a href="https://www.anthropic.com/legal">condiciones de Anthropic</a>.</li>
<li>Los servicios de pago que conectes (imágenes y vídeos con IA, tu propio servidor) los cobran esos proveedores, no
nosotros. El programa siempre enseña el coste y espera a tu sí antes de gastar.</li>
<li>Eres responsable de lo que le pides y de usar webs y servicios de otros según sus normas.</li>
</ul>
<h2>NexoControl Pro (plan de pago)</h2>
<p>Pro es una suscripción opcional que se paga con PayPal: 20 $ por el programa al suscribirte (precio de lanzamiento) y después una cuota de 5 $ al mes. Le da a tu PC una dirección privada en
nuestro servidor para llegar a él desde el móvil estés donde estés, para hasta 3 ordenadores. Puedes cancelarla cuando
quieras desde tu cuenta de PayPal; los 20 $ del programa no se devuelven, Pro sigue funcionando hasta que acaba el mes que ya pagaste, y la versión gratis sigue
igual que antes. Si hay algún problema con un cobro, escribe a <a href="mailto:{CORREO}">{CORREO}</a> y lo resolvemos
contigo.</p>
<h2>Marcas</h2>
<p>NexoControl es un proyecto independiente. No tiene relación con Anthropic ni con Microsoft, ni está respaldado o
patrocinado por ellas. Claude es una marca de Anthropic. VS Code y Windows son marcas de Microsoft.</p>
<h2>Cambios y contacto</h2>
<p>Podemos actualizar estas condiciones; la fecha de abajo indica la última versión. Dudas:
<a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
        "pt": ("Termos de uso", "Os termos para usar o NexoControl e este site.", f"""
<p class="entrada">O NexoControl é software livre e de código aberto com licença MIT. Estas são, em linguagem simples,
as regras que o acompanham.</p>
<h2>A licença</h2>
<p>Você pode usar, copiar, alterar e compartilhar o NexoControl, inclusive para fins comerciais, desde que mantenha o aviso
de direitos autorais e de licença. O texto completo está no <a href="{REPO}/blob/main/LICENSE">arquivo LICENSE</a>.</p>
<h2>Sem garantia</h2>
<p>É uma versão preliminar, oferecida «no estado em que se encontra», sem garantia de nenhum tipo. Ele controla o seu
computador por você, então faça backups e confira o que ele faz com arquivos importantes. Não respondemos por danos ou
perdas causados pelo uso.</p>
<h2>Suas contas e custos</h2>
<ul>
<li>Você precisa da sua própria assinatura do Claude ou de uma chave da API da Anthropic, e deve seguir os
<a href="https://www.anthropic.com/legal">termos da Anthropic</a>.</li>
<li>Os serviços pagos que você conectar (imagens e vídeos com IA, o seu próprio servidor) são cobrados por esses
fornecedores, não por nós. O programa sempre mostra o custo e espera o seu sim antes de gastar.</li>
<li>Você é responsável pelo que pede e por usar sites e serviços de terceiros segundo as regras deles.</li>
</ul>
<h2>NexoControl Pro (plano pago)</h2>
<p>O Pro é uma assinatura opcional paga pelo PayPal: US$ 20 pelo programa ao assinar (preço de lançamento) e depois uma mensalidade de US$ 5. Ele dá ao seu PC um endereço privado no nosso
servidor para você acessá-lo pelo celular de qualquer lugar, para até 3 computadores. Você pode cancelar quando quiser
pela sua conta do PayPal; os US$ 20 do programa não são devolvidos, o Pro continua funcionando até o fim do mês já pago, e a versão grátis continua igual. Se
houver algum problema com uma cobrança, escreva para <a href="mailto:{CORREO}">{CORREO}</a> e resolvemos com você.</p>
<h2>Marcas</h2>
<p>O NexoControl é um projeto independente. Não tem ligação com a Anthropic nem com a Microsoft, nem é apoiado ou
patrocinado por elas. Claude é uma marca da Anthropic. VS Code e Windows são marcas da Microsoft.</p>
<h2>Mudanças e contato</h2>
<p>Podemos atualizar estes termos; a data abaixo indica a versão mais recente. Dúvidas:
<a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
    },
    "code-signing": {
        "en": ("Code signing policy", "How NexoControl's Windows installer is built and signed, and who approves each release.", f"""
<p class="entrada">The Windows installer of NexoControl is meant to be signed, so Windows can check that it really comes
from this project and that nobody changed it on the way.</p>
<p><b>Free code signing provided by <a href="https://signpath.io">SignPath.io</a>, certificate by
<a href="https://signpath.org">SignPath Foundation</a>.</b></p>
<p>Status: our application to the SignPath Foundation programme is under review. Until it is accepted, the installer you
download is not signed yet and Windows SmartScreen may show a warning. This page will say so when signing starts.</p>
<h2>What gets signed</h2>
<p>Only the installer built from the public source code in <a href="{REPO}">{REPO}</a>, by an automated build on
GitHub, from a tagged release. Nothing built on a personal computer is sent for signing.</p>
<h2>Team roles</h2>
<ul>
<li><b>Committers and reviewers:</b> <a href="https://github.com/orgs/nexo-control/people">members of the nexo-control
organisation on GitHub</a>.</li>
<li><b>Approvers:</b> <a href="https://github.com/orgs/nexo-control/people">owners of the nexo-control organisation</a>.
Every signing request is approved by hand.</li>
</ul>
<p>Everyone with access to the repository or to signing uses multi-factor authentication.</p>
<h2>Privacy</h2>
<p>Apart from what it needs to do what you ask, the program sends our server an anonymous status message and error
reports, never your conversations, files or voice. Both can be turned off while installing and later in the program. All the details are in the <a href="privacy.html">privacy policy</a>.</p>
<h2>Contact</h2>
<p>Questions about a signed file or a possible problem: <a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
        "es": ("Política de firma de código", "Cómo se construye y se firma el instalador de NexoControl para Windows y quién aprueba cada versión.", f"""
<p class="entrada">El instalador de NexoControl para Windows se firma para que Windows pueda comprobar que de verdad viene
de este proyecto y que nadie lo ha cambiado por el camino.</p>
<p><b>Free code signing provided by <a href="https://signpath.io">SignPath.io</a>, certificate by
<a href="https://signpath.org">SignPath Foundation</a>.</b> (Firma de código gratuita de SignPath.io, con certificado de
SignPath Foundation.)</p>
<p>Estado: la solicitud al programa de SignPath Foundation está en revisión. Hasta que la acepten, el instalador que
descargas aún no va firmado y Windows SmartScreen puede enseñar un aviso. Esta página lo dirá cuando empiece la firma.</p>
<h2>Qué se firma</h2>
<p>Solo el instalador hecho a partir del código público de <a href="{REPO}">{REPO}</a>, construido de forma automática en
GitHub a partir de una versión etiquetada. Nada construido en un ordenador personal se manda a firmar.</p>
<h2>Quién hace qué</h2>
<ul>
<li><b>Quienes escriben y revisan el código:</b> <a href="https://github.com/orgs/nexo-control/people">los miembros de la
organización nexo-control en GitHub</a>.</li>
<li><b>Quienes aprueban:</b> <a href="https://github.com/orgs/nexo-control/people">los dueños de la organización
nexo-control</a>. Cada firma se aprueba a mano.</li>
</ul>
<p>Todas las personas con acceso al repositorio o a la firma usan verificación en dos pasos.</p>
<h2>Privacidad</h2>
<p>Aparte de lo que necesita para hacer lo que le pides, el programa manda a nuestro servidor un mensaje de estado
anónimo y avisos de fallos, nunca tus conversaciones, archivos ni tu voz. Las dos cosas se pueden apagar al instalar y
luego en el programa. Todo el detalle está en la <a href="privacy.html">política de privacidad</a>.</p>
<h2>Contacto</h2>
<p>Dudas sobre un archivo firmado o un posible problema: <a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
        "pt": ("Política de assinatura de código", "Como o instalador do NexoControl para Windows é construído e assinado e quem aprova cada versão.", f"""
<p class="entrada">O instalador do NexoControl para Windows é assinado para que o Windows possa confirmar que ele vem
mesmo deste projeto e que ninguém o alterou no caminho.</p>
<p><b>Free code signing provided by <a href="https://signpath.io">SignPath.io</a>, certificate by
<a href="https://signpath.org">SignPath Foundation</a>.</b> (Assinatura de código gratuita da SignPath.io, com
certificado da SignPath Foundation.)</p>
<p>Situação: o pedido ao programa da SignPath Foundation está em análise. Até ser aceito, o instalador que você baixa
ainda não é assinado e o Windows SmartScreen pode mostrar um aviso. Esta página vai avisar quando a assinatura começar.</p>
<h2>O que é assinado</h2>
<p>Só o instalador feito a partir do código público em <a href="{REPO}">{REPO}</a>, construído automaticamente no GitHub
a partir de uma versão marcada. Nada construído num computador pessoal é enviado para assinatura.</p>
<h2>Quem faz o quê</h2>
<ul>
<li><b>Quem escreve e revisa o código:</b> <a href="https://github.com/orgs/nexo-control/people">os membros da
organização nexo-control no GitHub</a>.</li>
<li><b>Quem aprova:</b> <a href="https://github.com/orgs/nexo-control/people">os donos da organização nexo-control</a>.
Cada assinatura é aprovada manualmente.</li>
</ul>
<p>Todas as pessoas com acesso ao repositório ou à assinatura usam verificação em duas etapas.</p>
<h2>Privacidade</h2>
<p>Além do que precisa para fazer o que você pede, o programa envia ao nosso servidor uma mensagem de estado anônima e
relatórios de erro, nunca as suas conversas, arquivos nem a sua voz. Os dois podem ser desligados na instalação e
depois no programa. Todos os detalhes estão na <a href="privacy.html">política de privacidade</a>.</p>
<h2>Contato</h2>
<p>Dúvidas sobre um arquivo assinado ou um possível problema: <a href="mailto:{CORREO}">{CORREO}</a>.</p>
"""),
    },
}

CSS = """
  :root { --abisal: #06141B; --hondo: #0A1F29; --borde: #1B4252; --hielo: #7FE7F2; --niebla: #D3E6EA; --baja: #8FAEB6;
    --ambar: #F5B44A; }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--abisal); color: var(--niebla); font: 18px/1.65 "Atkinson Hyperlegible", "Segoe UI", system-ui, sans-serif; }
  a { color: var(--hielo); text-underline-offset: .18em; }
  a:focus-visible { outline: 3px solid var(--ambar); outline-offset: 3px; }
  ::selection { background: var(--hielo); color: var(--abisal); }
  html { scrollbar-color: var(--borde) var(--abisal); }
  .envoltura { max-width: 1120px; margin: 0 auto; padding: 0 24px; }
  header.barra { display: flex; align-items: center; justify-content: space-between; padding: 22px 0; gap: 20px; }
  .marca { font-family: "Montserrat", sans-serif; font-weight: 300; letter-spacing: .32em; color: var(--hielo); font-size: 18px; text-decoration: none; }
  .idiomas { display: flex; gap: 10px; font-size: 15px; }
  .idiomas a { color: var(--baja); text-decoration: none; padding: 4px 2px; }
  .idiomas a[href]:hover { color: var(--hielo); }
  .idiomas a[aria-current] { color: #fff; font-weight: 700; }
  article { max-width: 68ch; padding: 48px 0 88px; }
  h1, h2 { font-family: "Montserrat", "Segoe UI", sans-serif; color: #fff; line-height: 1.15; text-wrap: balance; }
  h1 { font-weight: 300; font-size: clamp(36px, 5vw, 54px); margin: 0 0 18px; letter-spacing: -.01em; }
  h2 { font-weight: 500; font-size: 24px; margin: 44px 0 10px; }
  p { margin: 0 0 14px; }
  p.entrada { font-size: 21px; color: #fff; margin-bottom: 8px; }
  ul { padding-left: 22px; margin: 0 0 14px; }
  li { margin-bottom: 10px; }
  li b { color: #fff; }
  code { font: 15px Consolas, "Cascadia Mono", monospace; background: var(--hondo); border: 1px solid var(--borde); padding: 1px 6px; border-radius: 4px; }
  .fecha { color: var(--baja); font-size: 15px; margin-top: 40px; }
  .volver { display: inline-block; margin-top: 8px; }
  footer { border-top: 1px solid var(--borde); padding: 30px 0 48px; color: var(--baja); font-size: 15px; }
  footer .envoltura { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px 28px; }
  footer nav { display: flex; gap: 22px; flex-wrap: wrap; }
  footer nav a { color: var(--niebla); }
  footer nav a[aria-current] { color: #fff; text-decoration: none; }
"""


def pagina(nombre: str, idioma: str) -> str:
    titulo, descripcion, cuerpo = PAGINAS[nombre][idioma]
    c = COMUN[idioma]
    raiz = "" if idioma == "en" else "../"
    url = f"{DOMINIO}/{CARPETA[idioma]}{nombre}.html"
    selector = " ".join(
        f'<a aria-current="page" lang="{i}">{i.upper()}</a>' if i == idioma
        else f'<a href="{raiz}{CARPETA[i]}{nombre}.html" lang="{i}" hreflang="{HTML_LANG[i]}">{i.upper()}</a>'
        for i in ("en", "es", "pt"))
    alternos = "\n".join(f'<link rel="alternate" hreflang="{HTML_LANG[i]}" href="{DOMINIO}/{CARPETA[i]}{nombre}.html">'
                         for i in ("en", "es", "pt"))
    actual = ' aria-current="page"'
    enlaces = "".join(f'<a href="{n}.html"{actual if n == nombre else ""}>{c[n]}</a>'
                      for n in ("pro", "guia-vscode-movil", "faq", "about", "privacy", "code-signing", "terms"))
    return f"""<!doctype html>
<html lang="{HTML_LANG[idioma]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo} · NexoControl</title>
<meta name="description" content="{descripcion}">
<link rel="canonical" href="{url}">
{alternos}
{seo_comun.ICONOS}
<meta name="theme-color" content="#06141B">
{seo_comun.compartir(idioma, f"{titulo} · NexoControl", descripcion, url)}
{seo_comun.datos(idioma, descripcion)}
<link rel="stylesheet" href="{raiz}fuentes/fuentes.css">
<style>{CSS}</style>
</head>
<body>
<div class="envoltura">
  <header class="barra">
    <a class="marca" href="./">NEXOCONTROL</a>
    <span class="idiomas">{selector}</span>
  </header>
  <main>
    <article>
      <h1>{titulo}</h1>
{cuerpo.strip()}
      <p class="fecha">{c["actualizado"]}: {FECHA[idioma]}</p>
      <a class="volver" href="./">{c["volver"]}</a>
    </article>
  </main>
</div>
<footer>
  <div class="envoltura">
    <span>{c["pie"]}</span>
    <nav aria-label="{c["nav"]}">{enlaces}</nav>
    <nav aria-label="Redes">{" ".join(f'<a href="{u}" rel="me noopener" target="_blank">{n}</a>' for n, u, _ in [("GitHub", REPO, "")] + seo_comun.redes_enlaces())}</nav>
  </div>
</footer>
</body>
</html>
"""


def main() -> None:
    for nombre in PAGINAS:
        for idioma in ("en", "es", "pt"):
            destino = DOCS / CARPETA[idioma] / f"{nombre}.html"
            destino.parent.mkdir(exist_ok=True)
            destino.write_text(pagina(nombre, idioma), encoding="utf-8")
            print("Hecha", destino.relative_to(DOCS.parent))


if __name__ == "__main__":
    main()
