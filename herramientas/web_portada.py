"""Genera la portada de getnexocontrol.com (en, es, pt) con movimiento: entrada de la portada, escenas que cambian al
bajar con vídeos de fondo, VS Code de verdad, la pestaña Nexo, el anuncio, instalar y privacidad.

    python herramientas/web_portada.py [carpeta]     (por defecto: docs)

Todo lo que dice está comprobado: hoy funciona con Claude a través de Claude Code (se dice claro en Instalar), los vídeos
del móvil y de VS Code son grabaciones reales, y las escenas de fondo están hechas con IA (se avisa junto al anuncio).
Nada se carga de fuera: letras y vídeos salen del propio servidor.
"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import seo_comun  # noqa: E402
import html
import sys
from pathlib import Path

DOMINIO = "https://getnexocontrol.com"
REPO = "https://github.com/nexo-control/nexo-control"
CORREO = "hola@getnexocontrol.com"
CARPETA = {"en": "", "es": "es/", "pt": "pt/"}
LANG = {"en": "en", "es": "es", "pt": "pt-BR"}
VIDEO_ANUNCIO = {"en": "en", "es": "es", "pt": "es"}
BS = "\\"  # barra invertida de las rutas de Windows en el bloque de código

T = {
    "en": {
        "title": "NexoControl: control VS Code from your phone, anywhere",
        "desc": "Control VS Code on your Windows PC from your phone, by voice or text, and watch it code live. Plus a personal AI agent. Free and open source.",
        "nav": [("#escenas", "What it does"), ("#vscode", "VS Code"), ("#video", "Video"), ("#install", "Install")],
        "cta": "Buy now", "cta2": "Watch the video", "star": "Star it on GitHub",
        "h1": "Control VS Code from your phone, from anywhere.",
        "lead": "Give VS Code on your Windows PC a task by voice or text, then watch it code live from your phone while you're out. NexoControl also brings a personal AI agent for everything else, runs on your own computer and is open source.",
        "proof": "Cancel any time. Windows 10 and 11.",
        "oferta_eti": "Launch offer", "oferta_txt": "The program for $20 until March 3 · $5 a month",
        "nota": ["Task sent from your phone", "VS Code is coding at home", "Done: dark mode added"],
        "nota_t": "Add dark mode to the website",
        "escenas_h": "What it does",
        "escenas": [
            ("A_calle", "Your PC keeps working when you leave.", "Send it tasks from your phone and check on it from anywhere, at home or away."),
            ("E_cerebro", "It comes ready to work.", "Coding, apps, images and video, any program, your email and WhatsApp. By voice or by typing."),
            ("F_tienda", "It uses websites for you.", "It signs you up, fills in forms and compares prices. Before it pays for anything, it asks you."),
            ("M_reservas", "Tickets, flights and shopping.", "It finds tickets, lines up your flights and fills the cart. The last click, paying, is always yours."),
            ("L_seguridad", "Your security comes first.", "Your passwords stay in your browser, and it always asks before paying or sending anything."),
            ("I_tele", "Your PC on any TV.", "Share the screen and drive it from your phone, as a trackpad with a keyboard."),
        ],
        "pausa": "Pause videos", "seguir": "Play videos",
        "vs_h": "A remote control for VS Code",
        "vs_p": "Write the task in the VS Code tab on your phone. At home, VS Code opens the file and writes the code, and you follow each step on the phone.",
        "vs_alt": "VS Code writing a dark mode stylesheet, recorded on a real PC",
        "nx_h": "Your PC's vital signs, on your phone",
        "nx_list": ["Processor and graphics temperatures, memory and disks, live.",
                    "How much of your AI plan you have used this session and this week.",
                    "Ask Nexo for research, a message or a website while VS Code keeps working.",
                    "More than one computer? Each one gets its own tab."],
        "nx_alt": "The Nexo tab of the phone app with the temperature rings moving",
        "vid_h": "See it in 90 seconds",
        "vid_p": "The phone and computer screens are the real app. Some scenes around them were created with AI to show where you might be.",
        "vid_label": "NexoControl ad, 92 seconds, with voice-over",
        "inst_h": "Install it in a few minutes",
        "inst_need": "You need",
        "inst_list": ["Windows 10 or 11",
                      "A Claude account with Claude Code, the engine that Nexo runs on",
                      "A microphone, or just type"],
        "inst_p": "Three steps, no technical knowledge needed:",
        "inst_guia": "Full guide",
        "priv_h": "Yours, on your PC",
        "priv": [("Your own accounts", "It uses your own AI plan and your own services. No middleman account."),
                 ("Nothing sent to us", "No telemetry. Your voice, files and keys stay on your computer."),
                 ("Open source", "MIT license. Read every line and change what you want.")],
        "priv_mas": "Read the privacy page",
        "close_h": "Don't waste time while you're away.",
        "close_p": "Install NexoControl and give your PC its first task today.",
        "pie": "NexoControl · MIT license · An independent project. The brands and logos shown belong to their owners; VS Code is a trademark of Microsoft.",
        "legal": [("pro.html", "NexoControl Pro"), ("guia-vscode-movil.html", "VS Code from your phone"), ("faq.html", "FAQ"), ("about.html", "About and contact"), ("privacy.html", "Privacy"), ("code-signing.html", "Code signing policy"), ("terms.html", "Terms of use")],
        "skip": "Skip to content", "menu": "Menu",
    },
    "es": {
        "title": "NexoControl: controla VS Code desde el móvil",
        "desc": "Controla el VS Code de tu PC con Windows desde el móvil, por voz o escribiendo, y míralo programar en directo. Con agente de IA. Gratis y libre.",
        "nav": [("#escenas", "Qué hace"), ("#vscode", "VS Code"), ("#video", "Vídeo"), ("#install", "Instalar")],
        "cta": "Comprar", "cta2": "Ver el vídeo", "star": "Dale una estrella en GitHub",
        "h1": "Controla VS Code desde el móvil, estés donde estés.",
        "lead": "Dale una tarea al VS Code de tu PC con la voz o escribiendo, y míralo programar en directo desde el móvil mientras estás fuera. NexoControl trae además un agente de IA para todo lo demás, funciona en tu propio ordenador y es de código abierto.",
        "proof": "Cancela cuando quieras. Windows 10 y 11.",
        "oferta_eti": "Oferta de lanzamiento", "oferta_txt": "El programa por 20 $ hasta el 3 de marzo · cuota de 5 $ al mes",
        "nota": ["Tarea enviada desde el móvil", "VS Code programa en casa", "Hecho: modo oscuro añadido"],
        "nota_t": "Añade el modo oscuro a la web",
        "escenas_h": "Qué hace",
        "escenas": [
            ("A_calle", "Tu PC sigue trabajando cuando sales.", "Mándale tareas desde el móvil y vigílalo desde donde estés, en casa o fuera."),
            ("E_cerebro", "Viene preparado para trabajar.", "Programar, apps, imágenes y vídeo, cualquier programa, tu correo y WhatsApp. Con la voz o escribiendo."),
            ("F_tienda", "Usa las webs por ti.", "Te da de alta, rellena formularios y compara precios. Antes de pagar nada, te pregunta."),
            ("M_reservas", "Entradas, vuelos y compras.", "Busca entradas, prepara tus vuelos y llena el carrito. El último clic, el de pagar, siempre es tuyo."),
            ("L_seguridad", "Tu seguridad, lo primero.", "Tus contraseñas se quedan en tu navegador, y siempre te pregunta antes de pagar o enviar nada."),
            ("I_tele", "Tu PC en cualquier tele.", "Comparte la pantalla y manéjala desde el móvil, como un trackpad con teclado."),
        ],
        "pausa": "Pausar vídeos", "seguir": "Seguir vídeos",
        "vs_h": "Un mando a distancia para VS Code",
        "vs_p": "Escribe la tarea en la pestaña VS Code del móvil. En casa, VS Code abre el archivo y escribe el código, y tú ves cada paso en el móvil.",
        "vs_alt": "VS Code escribiendo un modo oscuro, grabado en un PC de verdad",
        "nx_h": "Las constantes de tu PC, en el móvil",
        "nx_list": ["Temperatura del procesador y de la gráfica, memoria y discos, en directo.",
                    "Cuánto has gastado de tu plan de IA en la sesión y en la semana.",
                    "Pídele a Nexo que busque información, mande un mensaje o te haga una web mientras VS Code sigue trabajando.",
                    "¿Más de un ordenador? Cada uno tiene su pestaña."],
        "nx_alt": "La pestaña Nexo de la app del móvil con los anillos de temperatura en movimiento",
        "vid_h": "Míralo en 90 segundos",
        "vid_p": "Las pantallas del móvil y del ordenador son las del programa de verdad. Algunas escenas de alrededor están hechas con IA para mostrar dónde podrías estar.",
        "vid_label": "Anuncio de NexoControl, 92 segundos, con voz",
        "inst_h": "Se instala en unos minutos",
        "inst_need": "Necesitas",
        "inst_list": ["Windows 10 u 11",
                      "Una cuenta de Claude con Claude Code, el motor con el que funciona Nexo",
                      "Un micrófono, o simplemente escribir"],
        "inst_p": "Tres pasos, sin saber nada de informática:",
        "inst_guia": "Guía completa",
        "priv_h": "Tuyo, en tu PC",
        "priv": [("Tus propias cuentas", "Usa tu propio plan de IA y tus servicios. Sin cuentas de intermediarios."),
                 ("No nos llega nada", "No envía estadísticas. Tu voz, tus archivos y tus claves se quedan en tu ordenador."),
                 ("Código abierto", "Licencia MIT. Puedes leer cada línea y cambiar lo que quieras.")],
        "priv_mas": "Leer la página de privacidad",
        "close_h": "No pierdas tiempo mientras estás fuera de casa.",
        "close_p": "Instala NexoControl y dale hoy la primera tarea a tu PC.",
        "pie": "NexoControl · Licencia MIT · Proyecto independiente. Las marcas y logos que aparecen son de sus dueños; VS Code es una marca de Microsoft.",
        "legal": [("pro.html", "NexoControl Pro"), ("guia-vscode-movil.html", "VS Code desde el móvil"), ("faq.html", "Preguntas frecuentes"), ("about.html", "Quiénes somos y contacto"), ("privacy.html", "Privacidad"), ("code-signing.html", "Firma de código"), ("terms.html", "Condiciones de uso")],
        "skip": "Ir al contenido", "menu": "Menú",
    },
    "pt": {
        "title": "NexoControl: controle o VS Code pelo celular",
        "desc": "Controle o VS Code do seu PC com Windows pelo celular, por voz ou digitando, e veja programar ao vivo. Com agente de IA. Grátis e aberto.",
        "nav": [("#escenas", "O que faz"), ("#vscode", "VS Code"), ("#video", "Vídeo"), ("#install", "Instalar")],
        "cta": "Comprar", "cta2": "Ver o vídeo", "star": "Dê uma estrela no GitHub",
        "h1": "Controle o VS Code pelo celular, de qualquer lugar.",
        "lead": "Dê uma tarefa ao VS Code do seu PC pela voz ou digitando, e veja ele programar ao vivo pelo celular enquanto você está fora. O NexoControl ainda traz um agente de IA para todo o resto, funciona no seu próprio computador e é de código aberto.",
        "proof": "Cancele quando quiser. Windows 10 e 11.",
        "oferta_eti": "Oferta de lançamento", "oferta_txt": "O programa por US$ 20 até 3 de março · mensalidade de US$ 5",
        "nota": ["Tarefa enviada do celular", "O VS Code programa em casa", "Pronto: modo escuro adicionado"],
        "nota_t": "Adicione o modo escuro ao site",
        "escenas_h": "O que faz",
        "escenas": [
            ("A_calle", "Seu PC continua trabalhando quando você sai.", "Mande tarefas pelo celular e acompanhe de onde estiver, em casa ou fora."),
            ("E_cerebro", "Ele já vem pronto para trabalhar.", "Programar, apps, imagens e vídeo, qualquer programa, seu e-mail e WhatsApp. Pela voz ou digitando."),
            ("F_tienda", "Ele usa os sites por você.", "Faz cadastros, preenche formulários e compara preços. Antes de pagar qualquer coisa, pergunta a você."),
            ("M_reservas", "Ingressos, voos e compras.", "Procura ingressos, prepara seus voos e enche o carrinho. O último clique, o de pagar, é sempre seu."),
            ("L_seguridad", "Sua segurança em primeiro lugar.", "Suas senhas ficam no seu navegador, e ele sempre pergunta antes de pagar ou enviar algo."),
            ("I_tele", "Seu PC em qualquer TV.", "Compartilhe a tela e controle pelo celular, como um trackpad com teclado."),
        ],
        "pausa": "Pausar vídeos", "seguir": "Continuar vídeos",
        "vs_h": "Um controle remoto para o VS Code",
        "vs_p": "Escreva a tarefa na aba VS Code do celular. Em casa, o VS Code abre o arquivo e escreve o código, e você acompanha cada passo no celular.",
        "vs_alt": "O VS Code escrevendo um modo escuro, gravado em um PC de verdade",
        "nx_h": "Os sinais vitais do seu PC, no celular",
        "nx_list": ["Temperatura do processador e da placa de vídeo, memória e discos, ao vivo.",
                    "Quanto do seu plano de IA você usou na sessão e na semana.",
                    "Peça ao Nexo uma pesquisa, uma mensagem ou um site enquanto o VS Code continua trabalhando.",
                    "Mais de um computador? Cada um tem a sua aba."],
        "nx_alt": "A aba Nexo do app do celular com os anéis de temperatura em movimento",
        "vid_h": "Veja em 90 segundos",
        "vid_p": "As telas do celular e do computador são do programa de verdade. Algumas cenas ao redor foram criadas com IA para mostrar onde você pode estar. Narração em espanhol.",
        "vid_label": "Anúncio do NexoControl, 92 segundos, narrado em espanhol",
        "inst_h": "Instala em poucos minutos",
        "inst_need": "Você precisa de",
        "inst_list": ["Windows 10 ou 11",
                      "Uma conta do Claude com o Claude Code, o motor com que o Nexo funciona",
                      "Um microfone, ou simplesmente digitar"],
        "inst_p": "Três passos, sem saber nada de informática:",
        "inst_guia": "Guia completo",
        "priv_h": "Seu, no seu PC",
        "priv": [("Suas próprias contas", "Usa o seu próprio plano de IA e os seus serviços. Sem contas de intermediários."),
                 ("Nada chega até nós", "Não envia estatísticas. Sua voz, seus arquivos e suas chaves ficam no seu computador."),
                 ("Código aberto", "Licença MIT. Leia cada linha e altere o que quiser.")],
        "priv_mas": "Ler a página de privacidade",
        "close_h": "Não perca tempo enquanto está fora de casa.",
        "close_p": "Instale o NexoControl e dê hoje a primeira tarefa ao seu PC.",
        "pie": "NexoControl · Licença MIT · Projeto independente. As marcas e logos que aparecem pertencem aos seus donos; VS Code é uma marca da Microsoft.",
        "legal": [("pro.html", "NexoControl Pro"), ("guia-vscode-movil.html", "VS Code pelo celular"), ("faq.html", "Perguntas frequentes"), ("about.html", "Quem somos e contato"), ("privacy.html", "Privacidade"), ("code-signing.html", "Assinatura de código"), ("terms.html", "Termos de uso")],
        "skip": "Pular para o conteúdo", "menu": "Menu",
    },
}

# Lo añadido en dic-2026 (lo que traía la web estilo Apple y la antigua no tenía, y el avatar). Va aparte para no tocar T.
EXE = f"{DOMINIO}/descargar/InstalarNexoControl.exe"
CLIPS_REMOTO = ["A1_E01", "A1_E02", "A1_E03", "A1_E04", "A1_E05"]
CLIPS_CREA = ["A3_E01", "A3_E02", "A3_E03", "A3_E04", "A3_E05", "A3_E06"]
CLIPS_PERDIDO = ["A2_E03", "A2_E04", "A2_E05"]
IAS = [("claude", "Claude"), ("openai", "ChatGPT"), ("gemini", "Gemini"), ("grok", "Grok"), ("deepseek", "DeepSeek"),
       ("mistral", "Mistral"), ("groq", "Groq"), ("cerebras", "Cerebras"), ("openrouter", "OpenRouter"), ("nvidia", "NVIDIA"),
       ("huggingface", "Hugging Face"), ("cloudflare", "Cloudflare")]
NUEVO = {
    "en": {
        "remoto_h": "Work from wherever you are.",
        "remoto_p": "Your computer doesn't know you've left. It carries on with the task at home while you check in from the beach, the street or the sofa.",
        "ia_escenas": "Scenes made with AI to show where you might be.",
        "crea_h": "Ask for it out loud. It builds it.",
        "crea_p": "With Nexo on your PC, ask for whatever you want and it starts building it. A website for your workshop, a tool for your job or a game for your kids.",
        "perdido_h": "Lose your phone. Keep control.",
        "perdido_p": "Your computer stays at home, working. What you asked for gets finished anyway, even if your phone dies or goes missing.",
        "avatar_h": "Your avatar, talking for you.",
        "avatar_p": "Upload a photo of yourself and record your voice on your phone, or type the text and a built-in voice reads it. NexoControl gives you back a video of you talking.",
        "avatar_list": ["Up to one minute of video, in 480p or 720p.",
                        "Before it starts, it tells you the price and waits for your yes.",
                        "It runs on your own kie.ai key, so you pay the provider directly with no middleman (from $0.015 a second).",
                        "Watch it on your phone and on your computer, ready for social media."],
        "avatar_nota_t": "Your avatar", "avatar_nota": ["Photo uploaded", "Voice recorded", "Video ready"], "avatar_eti": "Video",
        "funciones_h": "All in one.",
        "funciones": [("VS Code control", "Send the task from your phone and watch it code, live."),
                      ("By voice", "Talk, or type, and it gets to work."),
                      ("An agent for everything else", "Email, WhatsApp, websites, images and video."),
                      ("Away from home", "It reaches your PC over an encrypted connection, wherever you are."),
                      ("Phone alerts", "It lets you know when it finishes or needs you."),
                      ("Your PC on the TV", "Share the screen and drive it from your phone."),
                      ("Your screen on your phone", "See and drive your computer from your phone, like remote desktop, with nothing else to install."),
                      ("Your PC's vital signs", "Temperatures, memory and disks live, with an alert if something goes wrong."),
                      ("Alarms, reminders and lists", "Timers, your shopping list and your to-dos, by voice."),
                      ("What you spend on AI", "The Spending tab shows what each connected service has cost you."),
                      ("Several computers", "Each PC gets its own tab on your phone, and you can check your office computers too."),
                      ("Safe clean-up", "It clears temporary files and empties the bin, and tells you first how much space you will free.")],
        "empezar_h": "Start today.", "empezar_p": "NexoControl. Your computer, in your pocket.",
        "descargar": "Download free for Windows", "ver_pro": "See NexoControl Pro",
        "empezar_req": "Windows 10 and 11. It installs everything it needs by itself.",
        "empezar_aviso": "If Windows shows a warning when you open it, click “More info” and then “Run anyway”. It appears because the installer isn't digitally signed yet.",
        "seg_h": "Your computer. Your rules.",
        "seg_p": "Your phone reaches your PC with its own key over an encrypted connection, so nothing is left open on the internet. Your passwords stay in your browser, and it asks you before paying or sending anything.",
        "seg_priv": "Privacy", "seg_codigo": "Open source (MIT)",
        "seg_alt": "A laptop and a phone running NexoControl on a desk at home",
        "empresa_eti": "Made by Nexo",
        "empresa_h": "Ideas turned into software.",
        "empresa_p": "Nexo is a software development company. We build apps, websites and smart tools that make work simpler for people and businesses.",
        "servicios_h": "What we do.",
        "servicios": [("A3_E02", "Apps", "Mobile and desktop apps, from idea to launch."),
                      ("A3_E01", "Websites", "Fast, good-looking sites that are easy to run."),
                      ("A3_E05", "Artificial intelligence", "Assistants and automations trained for your business."),
                      ("A3_E06", "Custom tools", "If it doesn't exist, we build it.")],
        "trabajo_h": "How we work.",
        "trabajo": [("We listen", "We work out what you need and why."),
                    ("We build", "We design and code with the best tools."),
                    ("We stay with you", "We launch with you and keep improving.")],
        "ahorro_h": "What it saves you.",
        "ahorro_p": "Less time waiting, fewer separate programs and fewer surprises.",
        "ahorro": [("Time", "Give it the task and go. Your PC keeps working and lets you know on your phone when it finishes or needs you."),
                   ("Separate programs", "Remote desktop, alerts, screen on the TV, alarms, lists and an AI assistant, all in one program."),
                   ("Money on AI", "For everyday jobs it uses the free plans of several AIs, and shows you what you spend so the end of the month holds no surprises."),
                   ("Setting up servers", "With Pro you reach your PC from outside without touching the router or configuring anything."),
                   ("Learning to code", "Describe what you want in your own words and Nexo builds it. You don't need to know how to program."),
                   ("Scares", "It asks you before paying, sending anything or spending credits.")],
        "ias_h": "It works with the AIs you already know.",
        "ias_p": "Nexo uses the best AI for each job: Claude to think and code, Gemini to read photos and screens, Groq to understand your voice instantly, and ChatGPT, Grok or DeepSeek when you want a second opinion. Many have a free plan, and the program helps you connect them.",
        "ias_nota": "The brands and logos belong to their owners. NexoControl is not affiliated with any of these companies.",
        "inst_pasos": ["<b>Buy Pro</b> with PayPal or a Visa or Mastercard card: $20 for the program (launch price until March 3) and $5 a month.",
                       "<b>Download the installer</b> right after paying: the button appears on the same page.",
                       "<b>Open it</b> and follow the steps. It installs whatever is missing, and the first time it asks for your language, name and city."],
        "inst_comprar": "Buy Pro", "inst_gratis": "Download the installer",
        "inst_codigo": "Are you a developer? The source code is on GitHub.",
        "sellos": [("Payment protected", "by PayPal"), ("Encrypted website", "HTTPS · Let's Encrypt"),
                   ("Open source", "MIT license on GitHub"), ("Cancel any time", "No lock-in, from PayPal")],
        "contacto_h": "Got a project?", "contacto_p": "Tell us about it. We'll get back to you soon.", "contacto_btn": "Write to us at",
    },
    "es": {
        "remoto_h": "Trabaja desde donde estás.",
        "remoto_p": "Tu ordenador no sabe que te has ido. Sigue con la tarea en casa mientras tú lo miras desde la playa, la calle o el sofá.",
        "ia_escenas": "Escenas hechas con IA para mostrar dónde podrías estar.",
        "crea_h": "Pídelo con tu voz. Lo crea.",
        "crea_p": "Con Nexo en tu PC, le pides lo que quieras y se pone a construirlo. Una web para tu taller, una herramienta para tu trabajo o un juego para tus hijos.",
        "perdido_h": "Pierdes el móvil. No el control.",
        "perdido_p": "Tu ordenador sigue en casa, trabajando. Lo que le pediste se termina igual, aunque el móvil se quede sin batería o se pierda.",
        "avatar_h": "Tu avatar, hablando por ti.",
        "avatar_p": "Sube una foto tuya y graba tu voz desde el móvil, o escribe el texto y lo dice una voz del programa. NexoControl te devuelve un vídeo en el que sales tú hablando.",
        "avatar_list": ["Hasta un minuto de vídeo, en 480p o 720p.",
                        "Antes de hacerlo te dice cuánto cuesta y espera a que digas que sí.",
                        "Se hace con tu propia clave de kie.ai: lo pagas tú, sin intermediarios (desde 0,015 $ por segundo).",
                        "Lo ves en el móvil y en el ordenador, listo para tus redes."],
        "avatar_nota_t": "Tu avatar", "avatar_nota": ["Foto subida", "Voz grabada", "Vídeo listo"], "avatar_eti": "Vídeo",
        "funciones_h": "Todo en uno.",
        "funciones": [("Control de VS Code", "Le das la tarea desde el móvil y ves cómo programa, en directo."),
                      ("Por voz", "Habla, o escribe, y se pone a trabajar."),
                      ("Un agente para lo demás", "Correo, WhatsApp, webs, imágenes y vídeos."),
                      ("Desde fuera de casa", "Llega a tu PC por una conexión cifrada, estés donde estés."),
                      ("Avisos al móvil", "Te avisa cuando termina o cuando te necesita."),
                      ("Tu PC en la tele", "Comparte la pantalla y manéjala desde el móvil."),
                      ("Tu pantalla en el móvil", "Ve y maneja el ordenador desde el móvil, como un escritorio remoto, sin instalar nada más."),
                      ("Las constantes del PC", "Temperaturas, memoria y discos en directo, con un aviso si algo va mal."),
                      ("Alarmas, recordatorios y listas", "Temporizadores, la lista de la compra y tus tareas, con la voz."),
                      ("Lo que gastas en IA", "La pestaña Gastos te dice lo que llevas gastado en cada servicio conectado."),
                      ("Varios ordenadores", "Cada PC tiene su pestaña en el móvil, y también ves los ordenadores de la oficina."),
                      ("Limpieza segura", "Borra los temporales y vacía la papelera. Antes te dice cuánto espacio vas a liberar.")],
        "empezar_h": "Empieza hoy.", "empezar_p": "NexoControl. Tu ordenador, en tu bolsillo.",
        "descargar": "Descargar gratis para Windows", "ver_pro": "Ver NexoControl Pro",
        "empezar_req": "Windows 10 y 11. Instala solo todo lo que necesita.",
        "empezar_aviso": "Si Windows te avisa al abrirlo, pulsa «Más información» y luego «Ejecutar de todas formas». Sale porque el instalador todavía no lleva firma digital.",
        "seg_h": "Tu ordenador. Tus reglas.",
        "seg_p": "El móvil entra a tu PC con su propia llave y por una conexión cifrada: nada queda abierto en internet. Tus contraseñas se quedan en tu navegador, y antes de pagar o enviar algo, te pregunta.",
        "seg_priv": "Privacidad", "seg_codigo": "Código abierto (MIT)",
        "seg_alt": "Un portátil y un móvil con NexoControl en la mesa de casa",
        "empresa_eti": "Hecho por Nexo",
        "empresa_h": "Ideas convertidas en software.",
        "empresa_p": "Nexo es una empresa de desarrollo de software. Creamos aplicaciones, webs y herramientas inteligentes que simplifican el trabajo de personas y empresas.",
        "servicios_h": "Lo que hacemos.",
        "servicios": [("A3_E02", "Aplicaciones", "Apps móviles y de escritorio, de la idea al lanzamiento."),
                      ("A3_E01", "Webs", "Sitios rápidos, bonitos y fáciles de gestionar."),
                      ("A3_E05", "Inteligencia artificial", "Asistentes y automatizaciones entrenados para tu negocio."),
                      ("A3_E06", "Herramientas a medida", "Si no existe, lo construimos.")],
        "trabajo_h": "Así trabajamos.",
        "trabajo": [("Escuchamos", "Entendemos qué necesitas y por qué."),
                    ("Construimos", "Diseñamos y programamos con las mejores herramientas."),
                    ("Acompañamos", "Lanzamos contigo y seguimos mejorando.")],
        "ahorro_h": "Lo que te ahorras.",
        "ahorro_p": "Menos tiempo esperando, menos programas sueltos y menos sustos.",
        "ahorro": [("Tiempo", "Le dejas la tarea y te vas. Tu PC sigue trabajando y te avisa en el móvil cuando termina o cuando te necesita."),
                   ("Programas sueltos", "Escritorio remoto, avisos, la pantalla en la tele, alarmas, listas y un asistente de IA, todo en un mismo programa."),
                   ("Dinero en IA", "Para lo de cada día usa los planes gratis de varias IAs, y te enseña lo que gastas para que a fin de mes no haya sorpresas."),
                   ("Montar servidores", "Con Pro llegas a tu PC desde fuera de casa sin tocar el router ni configurar nada."),
                   ("Aprender a programar", "Le explicas lo que quieres con tus palabras y Nexo lo construye. No hace falta saber programar."),
                   ("Sustos", "Te pregunta antes de pagar, de enviar algo o de gastar créditos.")],
        "ias_h": "Se conecta con las IAs que ya conoces.",
        "ias_p": "Nexo usa para cada trabajo la IA que mejor lo hace: Claude para pensar y programar, Gemini para leer fotos y pantallas, Groq para entender tu voz al momento, y ChatGPT, Grok o DeepSeek cuando quieres otra opinión. Muchas tienen plan gratis, y el programa te ayuda a conectarlas.",
        "ias_nota": "Las marcas y los logos son de sus dueños. NexoControl no está afiliado a ninguna de estas empresas.",
        "inst_pasos": ["<b>Compra Pro</b> con PayPal o con tarjeta Visa o Mastercard: 20 $ por el programa (precio de lanzamiento hasta el 3 de marzo) y 5 $ al mes.",
                       "<b>Descarga el instalador</b> nada más pagar: el botón sale en la misma página.",
                       "<b>Ábrelo</b> y sigue los pasos. Instala lo que falte y, la primera vez, te pide el idioma, tu nombre y tu ciudad."],
        "inst_comprar": "Comprar Pro", "inst_gratis": "Descargar el instalador",
        "inst_codigo": "¿Eres programador? El código está en GitHub.",
        "sellos": [("Pago protegido", "por PayPal"), ("Web cifrada", "HTTPS · Let's Encrypt"),
                   ("Código abierto", "Licencia MIT en GitHub"), ("Cancela cuando quieras", "Sin permanencia, desde PayPal")],
        "contacto_h": "¿Tienes un proyecto?", "contacto_p": "Cuéntanoslo. Te respondemos pronto.", "contacto_btn": "Escríbenos a",
    },
    "pt": {
        "remoto_h": "Trabalhe de onde estiver.",
        "remoto_p": "Seu computador não sabe que você saiu. Ele segue com a tarefa em casa enquanto você acompanha da praia, da rua ou do sofá.",
        "ia_escenas": "Cenas criadas com IA para mostrar onde você pode estar.",
        "crea_h": "Peça com a sua voz. Ele cria.",
        "crea_p": "Com o Nexo no seu PC, você pede o que quiser e ele começa a construir. Um site para o seu ateliê, uma ferramenta para o seu trabalho ou um jogo para os seus filhos.",
        "perdido_h": "Perdeu o celular. Não o controle.",
        "perdido_p": "Seu computador continua em casa, trabalhando. O que você pediu fica pronto mesmo que o celular descarregue ou se perca.",
        "avatar_h": "Seu avatar, falando por você.",
        "avatar_p": "Envie uma foto sua e grave a sua voz pelo celular, ou escreva o texto e uma voz do programa lê. O NexoControl devolve um vídeo com você falando.",
        "avatar_list": ["Até um minuto de vídeo, em 480p ou 720p.",
                        "Antes de fazer, ele diz quanto custa e espera o seu sim.",
                        "Usa a sua própria chave da kie.ai: você paga direto, sem intermediários (a partir de US$ 0,015 por segundo).",
                        "Você assiste no celular e no computador, pronto para as redes."],
        "avatar_nota_t": "Seu avatar", "avatar_nota": ["Foto enviada", "Voz gravada", "Vídeo pronto"], "avatar_eti": "Vídeo",
        "funciones_h": "Tudo em um.",
        "funciones": [("Controle do VS Code", "Mande a tarefa pelo celular e veja programar, ao vivo."),
                      ("Pela voz", "Fale, ou digite, e ele começa a trabalhar."),
                      ("Um agente para o resto", "E-mail, WhatsApp, sites, imagens e vídeos."),
                      ("Fora de casa", "Chega ao seu PC por uma conexão criptografada, de onde você estiver."),
                      ("Avisos no celular", "Avisa quando termina ou quando precisa de você."),
                      ("Seu PC na TV", "Compartilhe a tela e controle pelo celular."),
                      ("Sua tela no celular", "Veja e controle o computador pelo celular, como uma área de trabalho remota, sem instalar mais nada."),
                      ("Os sinais vitais do PC", "Temperaturas, memória e discos ao vivo, com um aviso se algo der errado."),
                      ("Alarmes, lembretes e listas", "Temporizadores, a lista de compras e as suas tarefas, pela voz."),
                      ("Quanto você gasta com IA", "A aba Gastos mostra quanto você já gastou em cada serviço conectado."),
                      ("Vários computadores", "Cada PC tem a sua aba no celular, e você também vê os computadores do escritório."),
                      ("Limpeza segura", "Apaga os temporários e esvazia a lixeira. Antes diz quanto espaço vai liberar.")],
        "empezar_h": "Comece hoje.", "empezar_p": "NexoControl. Seu computador, no seu bolso.",
        "descargar": "Baixar grátis para Windows", "ver_pro": "Ver o NexoControl Pro",
        "empezar_req": "Windows 10 e 11. Instala sozinho tudo o que precisa.",
        "empezar_aviso": "Se o Windows mostrar um aviso ao abrir, clique em “Mais informações” e depois em “Executar assim mesmo”. Ele aparece porque o instalador ainda não tem assinatura digital.",
        "seg_h": "Seu computador. Suas regras.",
        "seg_p": "O celular entra no seu PC com a própria chave e por uma conexão criptografada: nada fica aberto na internet. Suas senhas ficam no seu navegador, e ele pergunta antes de pagar ou enviar algo.",
        "seg_priv": "Privacidade", "seg_codigo": "Código aberto (MIT)",
        "seg_alt": "Um notebook e um celular com o NexoControl na mesa de casa",
        "empresa_eti": "Feito pela Nexo",
        "empresa_h": "Ideias que viram software.",
        "empresa_p": "A Nexo é uma empresa de desenvolvimento de software. Criamos aplicativos, sites e ferramentas inteligentes que simplificam o trabalho de pessoas e empresas.",
        "servicios_h": "O que fazemos.",
        "servicios": [("A3_E02", "Aplicativos", "Apps para celular e computador, da ideia ao lançamento."),
                      ("A3_E01", "Sites", "Sites rápidos, bonitos e fáceis de gerenciar."),
                      ("A3_E05", "Inteligência artificial", "Assistentes e automações treinados para o seu negócio."),
                      ("A3_E06", "Ferramentas sob medida", "Se não existe, nós construímos.")],
        "trabajo_h": "Como trabalhamos.",
        "trabajo": [("Ouvimos", "Entendemos o que você precisa e por quê."),
                    ("Construímos", "Projetamos e programamos com as melhores ferramentas."),
                    ("Acompanhamos", "Lançamos com você e seguimos melhorando.")],
        "ahorro_h": "O que você economiza.",
        "ahorro_p": "Menos tempo esperando, menos programas soltos e menos sustos.",
        "ahorro": [("Tempo", "Você deixa a tarefa e sai. O PC continua trabalhando e avisa no celular quando termina ou quando precisa de você."),
                   ("Programas soltos", "Área de trabalho remota, avisos, a tela na TV, alarmes, listas e um assistente de IA, tudo no mesmo programa."),
                   ("Dinheiro com IA", "No dia a dia ele usa os planos grátis de várias IAs e mostra quanto você gasta, para não ter surpresa no fim do mês."),
                   ("Montar servidores", "Com o Pro você acessa o seu PC de fora de casa sem mexer no roteador nem configurar nada."),
                   ("Aprender a programar", "Você explica o que quer com as suas palavras e o Nexo constrói. Não precisa saber programar."),
                   ("Sustos", "Ele pergunta antes de pagar, de enviar algo ou de gastar créditos.")],
        "ias_h": "Conecta com as IAs que você já conhece.",
        "ias_p": "O Nexo usa para cada trabalho a IA que faz melhor: Claude para pensar e programar, Gemini para ler fotos e telas, Groq para entender a sua voz na hora, e ChatGPT, Grok ou DeepSeek quando você quer outra opinião. Muitas têm plano grátis, e o programa ajuda você a conectar.",
        "ias_nota": "As marcas e os logos pertencem aos seus donos. O NexoControl não é afiliado a nenhuma dessas empresas.",
        "inst_pasos": ["<b>Compre o Pro</b> com PayPal ou cartão Visa ou Mastercard: US$ 20 pelo programa (preço de lançamento até 3 de março) e US$ 5 por mês.",
                       "<b>Baixe o instalador</b> logo depois de pagar: o botão aparece na mesma página.",
                       "<b>Abra</b> e siga os passos. Ele instala o que faltar e, na primeira vez, pede o idioma, seu nome e sua cidade."],
        "inst_comprar": "Comprar o Pro", "inst_gratis": "Baixar o instalador",
        "inst_codigo": "Você é programador? O código está no GitHub.",
        "sellos": [("Pagamento protegido", "pelo PayPal"), ("Site criptografado", "HTTPS · Let's Encrypt"),
                   ("Código aberto", "Licença MIT no GitHub"), ("Cancele quando quiser", "Sem fidelidade, pelo PayPal")],
        "contacto_h": "Tem um projeto?", "contacto_p": "Conte para a gente. Respondemos logo.", "contacto_btn": "Escreva para",
    },
}
for _i in T:
    T[_i].update(NUEVO[_i])

CSS = r"""
:root { --abisal: #06141B; --hondo: #0A1F29; --cristal: #0F2A36; --borde: #1B4252; --hielo: #7FE7F2; --niebla: #D3E6EA;
  --baja: #8FAEB6; --ambar: #F5B44A; --ancho: 1240px; --lado: clamp(20px, 4vw, 48px);
  --sale: cubic-bezier(.16, 1, .3, 1); }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; scrollbar-color: var(--borde) var(--abisal); caret-color: var(--hielo); }
body { margin: 0; background: var(--abisal); color: var(--niebla); font: 18px/1.6 "Geist", "Segoe UI", system-ui, sans-serif;
  -webkit-font-smoothing: antialiased; }
::selection { background: var(--hielo); color: var(--abisal); }
a { color: var(--hielo); text-underline-offset: .2em; }
:focus-visible { outline: 3px solid var(--ambar); outline-offset: 3px; }
h1, h2, h3 { color: #fff; font-weight: 500; letter-spacing: -.03em; line-height: 1.05; text-wrap: balance; margin: 0; }
.wrap { max-width: var(--ancho); margin: 0 auto; padding: 0 var(--lado); }
.salto { position: absolute; left: 12px; top: -60px; background: var(--hielo); color: var(--abisal); padding: 10px 16px; border-radius: 8px; z-index: 50; }
.salto:focus { top: 12px; }

/* barra */
header.barra { position: fixed; inset: 0 0 auto 0; z-index: 30; background: rgba(6, 20, 27, .86); backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(127, 231, 242, .08); }
header.barra .wrap { display: flex; align-items: center; justify-content: space-between; gap: 24px; height: 68px; }
.marca { font: 300 17px "Montserrat", sans-serif; letter-spacing: .32em; color: var(--hielo); text-decoration: none; }
nav.enlaces { display: flex; gap: 26px; }
nav.enlaces a, .idiomas a { color: var(--niebla); text-decoration: none; font-size: 15px; background: linear-gradient(currentColor, currentColor) 0 100% / 0 1px no-repeat;
  transition: background-size .35s var(--sale), color .2s; padding: 4px 0; }
nav.enlaces a:hover, .idiomas a[href]:hover { background-size: 100% 1px; color: #fff; }
.derecha { display: flex; align-items: center; gap: 22px; }
.idiomas { display: flex; gap: 10px; }
.idiomas a { color: var(--baja); font-size: 14px; }
.idiomas a[aria-current] { color: #fff; font-weight: 600; }

/* botones: se levantan un poco al pasar y se hunden al pulsar */
.btn { display: inline-flex; align-items: center; gap: 10px; min-height: 48px; padding: 12px 22px; border-radius: 999px; font-weight: 600;
  font-size: 16px; text-decoration: none; border: 1.5px solid var(--hielo); color: var(--hielo); background: transparent;
  transition: transform .25s var(--sale), background-color .2s, color .2s, box-shadow .25s; cursor: pointer; }
.btn:hover { transform: translateY(-2px); box-shadow: 0 10px 24px -14px rgba(127, 231, 242, .7); }
.btn:active { transform: translateY(0) scale(.98); }
.btn.lleno { background: var(--hielo); color: var(--abisal); }
.btn.chico { min-height: 40px; padding: 8px 16px; font-size: 14px; }

/* portada */
.portada { min-height: 100svh; display: grid; align-items: center; padding: 108px 0 56px; position: relative; overflow: hidden; }
.portada::before { content: ""; position: absolute; inset: -20% -10% auto auto; width: 70vw; height: 90vh; pointer-events: none;
  background: radial-gradient(closest-side, rgba(127, 231, 242, .14), transparent 70%); }
.portada .wrap { display: grid; grid-template-columns: minmax(0, 6fr) minmax(0, 6fr); gap: clamp(32px, 5vw, 72px); align-items: center; width: 100%; }
.portada h1 { font-size: clamp(40px, 4.4vw, 66px); letter-spacing: -.045em; margin-bottom: 26px; }
.portada .lead { font-size: clamp(18px, 1.5vw, 21px); color: var(--niebla); max-width: 34em; margin: 0 0 32px; }
.acciones { display: flex; gap: 12px; flex-wrap: wrap; }
.prueba { margin: 22px 0 0; color: var(--baja); font-size: 15px; }
.arte { position: relative; justify-self: end; width: min(100%, 560px); aspect-ratio: 1 / 1.02; border-radius: 28px;
  background: radial-gradient(70% 60% at 25% 15%, rgba(127, 231, 242, .22), transparent 70%),
              radial-gradient(60% 55% at 90% 100%, rgba(245, 180, 74, .12), transparent 70%), var(--hondo);
  border: 1px solid rgba(127, 231, 242, .12); overflow: hidden; }
.arte::after { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .18; mix-blend-mode: overlay;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E"); }
.movil { --px: 0px; --py: 0px; --z: 1; transform: translate(var(--px), var(--py)) scale(var(--z)); transition: transform .5s var(--sale); position: absolute; left: 12%; top: 7%; width: 47%; aspect-ratio: 390 / 844; border-radius: 34px; padding: 9px; background: #02090D;
  box-shadow: 0 30px 60px -20px rgba(0, 0, 0, .8), 0 0 0 1px rgba(127, 231, 242, .14); }
.movil video { width: 100%; height: 100%; object-fit: cover; object-position: top; border-radius: 26px; display: block; background: var(--abisal); }
.nota { --px: 0px; --py: 0px; transform: translate(var(--px), var(--py)); transition: transform .6s var(--sale); position: absolute; right: 7%; bottom: 9%; width: 58%; z-index: 2; background: #F4FAFB; color: #0D2530; border-radius: 16px;
  padding: 16px 18px; box-shadow: 0 24px 48px -18px rgba(0, 0, 0, .7); font-size: 14px; }
.nota h3 { color: #06141B; font-size: 15px; letter-spacing: -.01em; margin: 0 0 8px; display: flex; justify-content: space-between; gap: 10px; }
.nota h3 span { white-space: nowrap; flex: none; align-self: flex-start; font: 500 12px "Geist Mono", monospace; color: #0E6B76; background: #DDF6F8; border-radius: 99px; padding: 2px 8px; }
.nota p { display: flex; gap: 10px; align-items: center; margin: 0; padding: 7px 0; border-top: 1px solid rgba(6, 20, 27, .08); }
.nota p i { width: 18px; height: 18px; flex: none; border-radius: 50%; background: #DDF6F8; position: relative; }
.nota p i::after { content: ""; position: absolute; left: 6px; top: 3px; width: 4px; height: 8px; border: solid #0E6B76; border-width: 0 2px 2px 0; transform: rotate(45deg); }

/* entrada de la portada: una vez, al cargar */
@media (prefers-reduced-motion: no-preference) {
  [data-entra] > * { animation: entra .9s var(--sale) both; }
  [data-entra] > :nth-child(2) { animation-delay: .08s; } [data-entra] > :nth-child(3) { animation-delay: .16s; }
  [data-entra] > :nth-child(4) { animation-delay: .24s; }
  .arte { animation: arte 1.1s var(--sale) .15s both; }
  .nota p { animation: paso 4s var(--sale) infinite; }
  .nota p:nth-of-type(2) { animation-delay: .7s; } .nota p:nth-of-type(3) { animation-delay: 1.4s; }
}
@keyframes entra { from { opacity: 0; transform: translateY(22px); filter: blur(6px); } }
@keyframes arte { from { opacity: 0; transform: translateY(30px) scale(.97); clip-path: inset(8% 8% 8% 8% round 28px); } to { clip-path: inset(0 round 28px); } }
@keyframes paso { 0%, 8% { opacity: 0; transform: translateY(6px); } 18%, 92% { opacity: 1; transform: none; } 100% { opacity: 0; } }

/* escenas: el fondo cambia al bajar (el momento de la página) */
.escenas { position: relative; height: 600svh; }
.escenas .fijo { position: sticky; top: 0; height: 100svh; overflow: hidden; }
.escenas video, .escenas .poster { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0;
  transform: scale(1.06); transition: opacity 1s var(--sale), transform 2.4s var(--sale); }
.escenas video.activo { opacity: 1; transform: scale(1); }
.escenas video.fondo { inset: -30px; width: calc(100% + 60px); height: calc(100% + 60px); max-width: none; border-radius: 0; box-shadow: none;
  object-fit: cover; filter: brightness(.62) saturate(1.15); transform: scale(1.12); transition: opacity 1.2s var(--sale), transform 9s linear; }
.escenas video.fondo.activo { transform: scale(1.02); }
@media (min-width: 901px) {
  .escenas video:not(.fondo) { inset: auto; right: max(var(--lado), calc((100vw - var(--ancho)) / 2 + var(--lado))); top: 11svh; height: 80svh; width: auto;
    aspect-ratio: 9 / 16; border-radius: 28px; box-shadow: 0 40px 90px -30px rgba(0, 0, 0, .9), 0 0 0 1px rgba(127, 231, 242, .14); }
  .escenas .velo { background: linear-gradient(90deg, rgba(6, 20, 27, .85) 0%, rgba(6, 20, 27, .35) 55%, transparent 80%); }
}
.escenas .velo { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(6, 20, 27, .92) 0%, rgba(6, 20, 27, .55) 46%, rgba(6, 20, 27, .1) 75%),
  linear-gradient(0deg, rgba(6, 20, 27, .8), transparent 40%); }
.escenas .texto { position: absolute; inset: 0; display: flex; align-items: center; }
.escenas .texto .wrap { width: 100%; }
.escenas .eti { font: 500 14px "Geist Mono", monospace; color: var(--hielo); letter-spacing: .02em; margin: 0 0 18px; display: flex; gap: 10px; align-items: center; }
.escenas .eti b { color: #fff; font-weight: 500; }
.escena-txt { max-width: 30rem; display: none; }
.escena-txt.activo { display: block; }
.escena-txt h2 { font-size: clamp(36px, 4.4vw, 64px); margin-bottom: 18px; }
.escena-txt p { font-size: clamp(18px, 1.4vw, 21px); margin: 0; color: var(--niebla); }
@media (prefers-reduced-motion: no-preference) { .escena-txt.activo > * { animation: entra .8s var(--sale) both; } .escena-txt.activo p { animation-delay: .1s; } }
.puntos { display: flex; gap: 8px; margin-top: 34px; }
.puntos i { width: 28px; height: 3px; border-radius: 3px; background: rgba(211, 230, 234, .25); transition: background .4s, width .4s var(--sale); }
.puntos i.activo { background: var(--hielo); width: 48px; }
.marcas-escena > div { height: 100svh; }
.escenas .marcas-escena { position: absolute; inset: 0; pointer-events: none; }

section.bloque { min-height: 100svh; display: grid; align-items: center; padding: 120px 0; }
section.bloque h2 { font-size: clamp(34px, 4vw, 56px); margin-bottom: 18px; }
.intro { font-size: 19px; max-width: 36em; margin: 0 0 40px; color: var(--niebla); }

/* VS Code de verdad, grande */
.ventana { --z: 1; --ty: 0px; transform: translateY(var(--ty)) scale(var(--z)); will-change: transform; border-radius: 16px; overflow: hidden; background: #1F1F1F; border: 1px solid #2B2B2B;
  box-shadow: 0 40px 80px -30px rgba(0, 0, 0, .85), 0 0 0 1px rgba(127, 231, 242, .06); }
.ventana .barra-v { height: 34px; display: flex; align-items: center; gap: 8px; padding: 0 14px; background: #181818; border-bottom: 1px solid #2B2B2B;
  font: 13px "Geist", sans-serif; color: #9D9D9D; }
.ventana .barra-v i { width: 11px; height: 11px; border-radius: 50%; background: #3A3A3A; }
.ventana .barra-v span { margin-left: 10px; }
.ventana video { display: block; width: 100%; height: auto; aspect-ratio: 1120 / 1080; max-height: 62vh; object-fit: cover; object-position: left top; }
.dos { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: clamp(32px, 5vw, 80px); align-items: center; }

/* pestaña Nexo */
.telefono { --z: 1; --ty: 0px; transform: translateY(var(--ty)) scale(var(--z)); will-change: transform; justify-self: center; width: min(100%, 320px); padding: 11px; border-radius: 44px; background: #02090D;
  border: 1px solid var(--borde); box-shadow: 0 30px 60px -22px rgba(0, 0, 0, .8); }
.telefono video { display: block; width: 100%; aspect-ratio: 390 / 844; object-fit: cover; object-position: top; border-radius: 34px; background: var(--hondo); }
ul.lista { list-style: none; margin: 0; padding: 0; display: grid; gap: 18px; max-width: 34em; }
ul.lista li { display: grid; grid-template-columns: 22px 1fr; gap: 14px; }
ul.lista li::before { content: ""; width: 12px; height: 12px; margin-top: 8px; border-radius: 50%; border: 2px solid var(--hielo); }

/* el anuncio */
#video .telefono { width: min(100%, 280px); padding: 9px; border-radius: 36px; }
#video .telefono video { aspect-ratio: 9 / 16; height: auto; object-fit: cover; object-position: center; border-radius: 28px; background: #000; }
#video .nota-ia { color: var(--baja); font-size: 16px; max-width: 34em; }

/* instalar, sobre el fondo de cristal */
#install { background: var(--hondo); }
#install .dos { align-items: start; }
#install ul { padding-left: 20px; margin: 0 0 22px; }
#install li { margin-bottom: 8px; }
pre { margin: 0; background: #031016; border: 1px solid var(--borde); border-radius: 12px; padding: 20px 22px; overflow-x: auto;
  font: 14.5px/1.75 "Geist Mono", Consolas, monospace; color: var(--niebla); }
pre .com { color: var(--baja); }

.tres { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 32px; margin-bottom: 36px; }
.tres h3 { font-size: 21px; letter-spacing: -.01em; margin-bottom: 8px; }
.tres p { margin: 0; }

/* cierre y pie */
.cierre { min-height: 70svh; display: grid; align-items: center; text-align: left; padding: 120px 0 80px;
  background: radial-gradient(60% 70% at 15% 100%, rgba(127, 231, 242, .16), transparent 70%); }
.cierre h2 { font-size: clamp(40px, 6vw, 92px); letter-spacing: -.045em; max-width: 14ch; margin-bottom: 24px; }
.cierre p { font-size: 20px; margin: 0 0 32px; }
footer { border-top: 1px solid var(--borde); padding: 56px 0 44px; color: var(--baja); font-size: 15px; background: #04101599; }
footer .wrap { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 18px 32px; }
.pie-arriba { align-items: flex-end; padding-bottom: 36px; margin-bottom: 28px; border-bottom: 1px solid rgba(127, 231, 242, .1); }
.pie-lema { margin: 14px 0 0; font-size: clamp(20px, 2vw, 26px); color: #fff; letter-spacing: -.02em; max-width: 22ch; }
.contactos { display: flex; gap: 12px; flex-wrap: wrap; }
.contacto { display: inline-flex; align-items: center; gap: 10px; min-height: 48px; padding: 10px 18px; border-radius: 999px;
  border: 1px solid var(--borde); color: var(--niebla); text-decoration: none; font-size: 15px;
  transition: transform .25s var(--sale), border-color .2s, color .2s, background-color .2s; }
.contacto svg { width: 20px; height: 20px; flex: none; }
.contacto:hover { transform: translateY(-2px); border-color: var(--hielo); color: #fff; background: rgba(127, 231, 242, .06); }
.contacto:active { transform: translateY(0) scale(.98); }
footer nav { display: flex; gap: 22px; flex-wrap: wrap; }
footer nav a { color: var(--niebla); }
.pie-abajo { align-items: center; }

.pausa { position: fixed; right: 18px; bottom: 18px; z-index: 25; background: rgba(6, 20, 27, .82); backdrop-filter: blur(8px);
  width: 48px; height: 48px; min-height: 48px; padding: 0; justify-content: center; }
.pausa svg { width: 18px; height: 18px; }
.pausa .sigue { display: none; } .pausa[aria-pressed="true"] .sigue { display: block; } .pausa[aria-pressed="true"] .para { display: none; }
footer nav a { display: inline-block; padding: 10px 0; }

@media (max-width: 900px) {
  .movil { width: 50%; aspect-ratio: 9 / 17.2; }
  .telefono video { aspect-ratio: 9 / 17.2; }
  nav.enlaces { display: none; }
  .portada .wrap, .dos { grid-template-columns: 1fr; }
  .arte { justify-self: center; }
  .tres { grid-template-columns: 1fr; gap: 22px; }
  .escenas .velo { background: linear-gradient(0deg, rgba(6, 20, 27, .95) 0%, rgba(6, 20, 27, .6) 45%, rgba(6, 20, 27, .15) 80%); }
  .escenas .texto { align-items: flex-end; padding-bottom: 12svh; }
  section.bloque { min-height: auto; padding: 96px 0; }
  .ventana video { max-height: none; }
}
@media (max-width: 480px) { .acciones .btn { width: 100%; justify-content: center; } .derecha .btn { display: none; } }
@media (prefers-reduced-motion: reduce) { .escenas video { transition: none; transform: none; } html { scroll-behavior: auto; } }

/* añadido dic-2026: clips, «Todo en uno», avatar, seguridad, empresa y contacto, con el mismo estilo */
.clips { --n: 4; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: clamp(12px, 1.6vw, 20px); max-width: calc(var(--n) * 250px); }
.clip { aspect-ratio: 9 / 16; border-radius: 22px; overflow: hidden; background: var(--hondo); border: 1px solid rgba(127, 231, 242, .12);
  box-shadow: 0 30px 60px -28px rgba(0, 0, 0, .8); }
.clip video { width: 100%; height: 100%; object-fit: cover; display: block; }
#remoto > .wrap, #crea > .wrap, #perdido > .wrap { min-width: 0; width: 100%; }
.nota-ia { color: var(--baja); font-size: 15px; margin: 18px 0 0; }
.nota.suelta { position: relative; right: auto; bottom: auto; width: min(100%, 420px); justify-self: center; }
.cajas { margin-bottom: 0; }
.cajas > div { border-top: 1px solid var(--borde); padding-top: 22px; }
.eti-nexo { font: 500 14px "Geist Mono", monospace; color: var(--hielo); letter-spacing: .02em; margin: 0 0 18px; }
h3.sub { font-size: clamp(26px, 2.6vw, 36px); margin: 0 0 28px; }
.cuatro { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 28px; margin-bottom: 72px; }
.cuatro h3 { font-size: 21px; letter-spacing: -.01em; margin: 18px 0 8px; }
.cuatro p { margin: 0; }
.foto { display: block; }
.foto img { display: block; width: 100%; height: auto; border-radius: 22px; border: 1px solid rgba(127, 231, 242, .12); }
.cuatro .foto img { aspect-ratio: 4 / 5; object-fit: cover; }
#seguridad .foto { justify-self: center; width: min(100%, 380px); }
#seguridad .foto img { box-shadow: 0 40px 80px -30px rgba(0, 0, 0, .85); }
#contacto { min-height: auto; padding-bottom: 40px; }
.oferta { display: inline-flex; align-items: center; gap: 10px; margin: 0 0 16px; padding: 5px 14px 5px 5px; border-radius: 999px;
  background: rgba(245, 180, 74, .1); border: 1px solid rgba(245, 180, 74, .45); color: #fff; font-size: 15px; line-height: 1.3; }
.oferta span { flex: none; background: var(--ambar); color: var(--abisal); font-weight: 700; border-radius: 999px; padding: 3px 11px;
  font-size: 12.5px; letter-spacing: .06em; text-transform: uppercase; }
.btn.destacado { min-height: 54px; padding: 14px 30px; font-size: 17px;
  box-shadow: 0 0 0 4px rgba(127, 231, 242, .14), 0 18px 40px -16px rgba(127, 231, 242, .85); }
.btn.destacado:hover { box-shadow: 0 0 0 5px rgba(127, 231, 242, .2), 0 22px 46px -16px rgba(127, 231, 242, .95); }
ul.logos { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 14px; }
ul.logos li { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; min-height: 128px; padding: 20px 10px;
  border: 1px solid var(--borde); border-radius: 18px; background: rgba(15, 42, 54, .45); color: var(--niebla); font-size: 15px; text-align: center;
  transition: transform .25s var(--sale), border-color .2s, color .2s; }
ul.logos li:hover { transform: translateY(-2px); border-color: var(--hielo); color: #fff; }
ul.logos svg { width: 40px; height: 40px; fill: currentColor; }
ol.pasos { margin: 0 0 26px; padding-left: 22px; display: grid; gap: 12px; }
ol.pasos b { color: #fff; font-weight: 600; }
@media (max-width: 900px) {
  .clips { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; max-width: none; margin: 0 calc(-1 * var(--lado)); padding: 0 var(--lado) 8px; }
  .clip { flex: 0 0 min(62vw, 260px); scroll-snap-align: start; }
  .cuatro { grid-template-columns: 1fr 1fr; gap: 22px; }
  ul.logos { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 480px) { .cuatro { grid-template-columns: 1fr; } }
"""

JS = r"""
// Escenas: el vídeo de fondo cambia según la parte que estás viendo (solo esa sección se mueve con el scroll)
const marcas = document.querySelectorAll(".marcas-escena > div");
const vids = document.querySelectorAll(".escenas video:not(.fondo)");
const textos = document.querySelectorAll(".escena-txt");
const puntos = document.querySelectorAll(".puntos i");
const fondos = document.querySelectorAll(".escenas .fondo");
const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
let pausado = quieto;
function poner(n) {
  vids.forEach((v, i) => { const a = i === n; v.classList.toggle("activo", a); if (a && !pausado) v.play().catch(() => {}); else if (!a) v.pause(); });
  textos.forEach((t, i) => t.classList.toggle("activo", i === n));
  puntos.forEach((p, i) => p.classList.toggle("activo", i === n));
  fondos.forEach((f, i) => { const a = i === n; f.classList.toggle("activo", a); if (a && !pausado) f.play().catch(() => {}); else if (!a) f.pause(); });
}
const obs = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) poner(+e.target.dataset.n); }), { rootMargin: "-45% 0px -45% 0px" });
marcas.forEach((m) => obs.observe(m));
poner(0);
// Los vídeos solo se reproducen cuando se ven (ahorra datos en el móvil)
const vistos = new IntersectionObserver((es) => es.forEach((e) => {
  const v = e.target; if (e.isIntersecting && !pausado) v.play().catch(() => {}); else v.pause();
}), { threshold: .2 });
document.querySelectorAll("video[data-bucle]").forEach((v) => vistos.observe(v));
// Botón para parar todo el movimiento
const b = document.getElementById("pausa");
function pintarPausa() { b.setAttribute("aria-label", pausado ? b.dataset.seguir : b.dataset.pausa); b.setAttribute("aria-pressed", pausado ? "true" : "false"); }
b.onclick = () => {
  pausado = !pausado; pintarPausa();
  document.querySelectorAll("video[data-bucle], .escenas video.activo, .escenas video.fondo.activo").forEach((v) => pausado ? v.pause() : v.play().catch(() => {}));
};
pintarPausa();
// El anuncio empieza solo, sin sonido (los móviles no dejan con sonido), al aparecer en pantalla; tocarlo lo para o da sonido
const anuncio = document.getElementById("anuncio");
let anuncioTocado = false;
anuncio.addEventListener("pointerdown", () => { anuncioTocado = true; });
anuncio.addEventListener("pause", () => { if (anuncioTocado) anuncio.dataset.parado = "1"; });
anuncio.addEventListener("play", () => { delete anuncio.dataset.parado; });
new IntersectionObserver((es) => es.forEach((e) => {
  if (e.isIntersecting && !pausado && !quieto && !anuncio.dataset.parado) anuncio.play().catch(() => {});
  else if (!e.isIntersecting && !anuncio.paused) anuncio.pause();
}), { threshold: .5 }).observe(anuncio);
if (!quieto) {
  // Se acercan al llegar al centro de la pantalla y se alejan al salir, al subir y al bajar
  const zoom = [...document.querySelectorAll(".telefono, .ventana, .movil")];
  let pendiente = false;
  function medir() {
    pendiente = false;
    const vh = innerHeight;
    for (const el of zoom) {
      const r = el.getBoundingClientRect();
      if (r.bottom < -200 || r.top > vh + 200) continue;
      const p = Math.max(-1, Math.min(1, (r.top + r.height / 2 - vh / 2) / vh));
      el.style.setProperty("--z", Math.max(.86, 1.06 - .55 * Math.abs(p)).toFixed(3));
      if (!el.classList.contains("movil")) el.style.setProperty("--ty", (p * 70).toFixed(1) + "px");
    }
  }
  addEventListener("scroll", () => { if (!pendiente) { pendiente = true; requestAnimationFrame(medir); } }, { passive: true });
  addEventListener("resize", medir); medir();
  // En la portada, el móvil y la tarjeta siguen un poco al ratón, cada uno a su ritmo
  const portada = document.querySelector(".portada"), movil = document.querySelector(".movil"), nota = document.querySelector(".nota");
  if (matchMedia("(pointer: fine)").matches) {
    portada.addEventListener("pointermove", (ev) => {
      const x = ev.clientX / innerWidth - .5, y = ev.clientY / innerHeight - .5;
      movil.style.setProperty("--px", (x * 22).toFixed(1) + "px"); movil.style.setProperty("--py", (y * 18).toFixed(1) + "px");
      nota.style.setProperty("--px", (x * -30).toFixed(1) + "px"); nota.style.setProperty("--py", (y * -24).toFixed(1) + "px");
    });
    portada.addEventListener("pointerleave", () => { for (const el of [movil, nota]) { el.style.setProperty("--px", "0px"); el.style.setProperty("--py", "0px"); } });
  }
}
"""


def e(s: str) -> str:
    return html.escape(s, quote=True)


def svg_logo(ruta: Path) -> str:
    """El SVG de un logo, en línea (así toma el color del texto), sin tamaño fijo, título ni estilos."""
    import re
    t = ruta.read_text(encoding="utf-8")
    t = re.sub(r"<title>.*?</title>", "", t, flags=re.S)
    t = re.sub(r'\s(width|height|style|role)="[^"]*"', "", t)
    return t.replace("<svg", '<svg aria-hidden="true" focusable="false"', 1).strip()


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
             f'<img src="{raiz}img/sellos/letsencrypt.svg" alt="Let\'s Encrypt" width="28" height="28">',
             f'<img src="{raiz}img/sellos/github.svg" alt="GitHub" width="28" height="28">', CHECK]
    return '<ul class="sellos">' + "".join(f'<li class="sello">{l}<span><b>{e(a)}</b><small>{e(b)}</small></span></li>'
                                           for l, (a, b) in zip(logos, t["sellos"])) + "</ul>"


def _clips(nombres: list, m: str) -> str:
    return "".join(f'<div class="clip"><video data-bucle muted loop playsinline preload="none" poster="{m}{n}-480.webp" aria-hidden="true">'
                   f'<source src="{m}{n}.webm" type="video/webm"><source src="{m}{n}.mp4" type="video/mp4"></video></div>' for n in nombres)


def _foto(n: str, m: str, alt: str, tam: str) -> str:
    def ss(ext):
        return f"{m}{n}-480.{ext} 480w, {m}{n}-960.{ext} 960w"
    return (f'<picture class="foto"><source type="image/avif" srcset="{ss("avif")}" sizes="{tam}"><source type="image/webp" srcset="{ss("webp")}" sizes="{tam}">'
            f'<img src="{m}{n}-960.jpg" srcset="{ss("jpg")}" sizes="{tam}" width="960" height="1720" alt="{e(alt)}" loading="lazy" decoding="async"></picture>')


def secciones_nuevas(idioma: str, raiz: str) -> dict:
    """Las secciones añadidas en dic-2026, ya en HTML, para intercalarlas entre las de siempre."""
    t, m = T[idioma], f"{raiz}media/"
    oferta = f'<p class="oferta"><span>{e(t["oferta_eti"])}</span>{e(t["oferta_txt"])}</p>'
    x = {}
    for clave, h, clips in (("remoto", "h-re", CLIPS_REMOTO), ("crea", "h-cr", CLIPS_CREA), ("perdido", "h-pe", CLIPS_PERDIDO)):
        x[clave] = f"""  <section class="bloque" id="{clave}" aria-labelledby="{h}">
    <div class="wrap">
      <h2 id="{h}">{e(t[clave + "_h"])}</h2>
      <p class="intro">{e(t[clave + "_p"])}</p>
      <div class="clips" style="--n: {len(clips)}">{_clips(clips, m)}</div>
      <p class="nota-ia">{e(t["ia_escenas"])}</p>
    </div>
  </section>

"""
    aho = "".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in t["ahorro"])
    x["ahorro"] = f"""  <section class="bloque" id="ahorro" aria-labelledby="h-ah">
    <div class="wrap">
      <h2 id="h-ah">{e(t["ahorro_h"])}</h2>
      <p class="intro">{e(t["ahorro_p"])}</p>
      <div class="tres cajas">{aho}</div>
    </div>
  </section>

"""
    carpeta = Path(__file__).resolve().parent.parent / "docs" / "img" / "ias"
    logos = "".join(f'<li>{svg_logo(carpeta / (f + ".svg"))}<span>{e(n)}</span></li>' for f, n in IAS)
    x["ias"] = f"""  <section class="bloque" id="ias" aria-labelledby="h-ia">
    <div class="wrap">
      <h2 id="h-ia">{e(t["ias_h"])}</h2>
      <p class="intro">{e(t["ias_p"])}</p>
      <ul class="logos">{logos}</ul>
      <p class="nota-ia">{e(t["ias_nota"])}</p>
    </div>
  </section>

"""
    av = "".join(f"<li>{e(a)}</li>" for a in t["avatar_list"])
    pasos = "".join(f"<p><i></i>{e(a)}</p>" for a in t["avatar_nota"])
    x["avatar"] = f"""  <section class="bloque" id="avatar" aria-labelledby="h-av">
    <div class="wrap dos">
      <div>
        <h2 id="h-av">{e(t["avatar_h"])}</h2>
        <p class="intro">{e(t["avatar_p"])}</p>
        <ul class="lista">{av}</ul>
      </div>
      <div class="nota suelta" aria-hidden="true"><h3>{e(t["avatar_nota_t"])}<span>{e(t["avatar_eti"])}</span></h3>{pasos}</div>
    </div>
  </section>

"""
    fun = "".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in t["funciones"])
    x["funciones"] = f"""  <section class="bloque" id="funciones" aria-labelledby="h-fu">
    <div class="wrap">
      <h2 id="h-fu">{e(t["funciones_h"])}</h2>
      <div class="tres cajas">{fun}</div>
    </div>
  </section>

"""
    x["empezar"] = f"""  <section class="bloque" id="empezar" aria-labelledby="h-em">
    <div class="wrap dos">
      <div class="telefono"><video data-bucle muted loop playsinline preload="none" poster="{m}A3_E07-480.webp" aria-hidden="true"><source src="{m}A3_E07.webm" type="video/webm"><source src="{m}A3_E07.mp4" type="video/mp4"></video></div>
      <div>
        <h2 id="h-em">{e(t["empezar_h"])}</h2>
        <p class="intro">{e(t["empezar_p"])}</p>
        {oferta}<div class="acciones"><a class="btn lleno destacado" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="pro.html">{e(t["ver_pro"])}</a></div>
        <p class="prueba">{e(t["empezar_req"])}</p>
        <p class="prueba">{e(t["empezar_aviso"])}</p>
      </div>
    </div>
  </section>

"""
    x["seguridad"] = f"""  <section class="bloque" id="seguridad" aria-labelledby="h-se">
    <div class="wrap dos">
      <div>
        <h2 id="h-se">{e(t["seg_h"])}</h2>
        <p class="intro">{e(t["seg_p"])}</p>
        <div class="acciones"><a class="btn" href="privacy.html">{e(t["seg_priv"])}</a><a class="btn" href="{REPO}" rel="noopener">{e(t["seg_codigo"])}</a></div>
      </div>
      {_foto("A2_E06", m, t["seg_alt"], "(max-width: 900px) 80vw, 380px")}
    </div>
  </section>

"""
    serv = "".join(f"<div>{_foto(n, m, '', '(max-width: 480px) 90vw, (max-width: 900px) 45vw, 280px')}<h3>{e(a)}</h3><p>{e(b)}</p></div>"
                   for n, a, b in t["servicios"])
    trab = "".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in t["trabajo"])
    x["empresa"] = f"""  <section class="bloque" id="empresa" aria-labelledby="h-ep">
    <div class="wrap">
      <p class="eti-nexo">{e(t["empresa_eti"])}</p>
      <h2 id="h-ep">{e(t["empresa_h"])}</h2>
      <p class="intro">{e(t["empresa_p"])}</p>
      <h3 class="sub">{e(t["servicios_h"])}</h3>
      <div class="cuatro">{serv}</div>
      <h3 class="sub">{e(t["trabajo_h"])}</h3>
      <div class="tres cajas">{trab}</div>
    </div>
  </section>

"""
    x["contacto"] = f"""  <section class="bloque" id="contacto" aria-labelledby="h-co">
    <div class="wrap">
      <h2 id="h-co">{e(t["contacto_h"])}</h2>
      <p class="intro">{e(t["contacto_p"])}</p>
      <a class="btn lleno" href="mailto:{CORREO}">{e(t["contacto_btn"])} {CORREO}</a>
    </div>
  </section>

"""
    return x


def pagina(idioma: str) -> str:
    t = T[idioma]
    raiz = "" if idioma == "en" else "../"
    v = f"{raiz}video/bucles/"
    selector = " ".join(f'<a aria-current="page" lang="{i}">{i.upper()}</a>' if i == idioma else
                        f'<a href="{raiz}{CARPETA[i]}" lang="{i}" hreflang="{LANG[i]}">{i.upper()}</a>' for i in ("en", "es", "pt"))
    alternos = "\n".join(f'<link rel="alternate" hreflang="{LANG[i]}" href="{DOMINIO}/{CARPETA[i]}">' for i in ("en", "es", "pt"))
    nav = "".join(f'<a href="{h}">{e(n)}</a>' for h, n in t["nav"])
    nota = "".join(f"<p><i></i>{e(x)}</p>" for x in t["nota"])
    esc_f = "\n".join(f'      <video class="fondo" muted loop playsinline preload="metadata" poster="{v}{n}.jpg" src="{v}{n}_fondo.mp4" aria-hidden="true"></video>' for n, _, _ in t["escenas"])
    esc_v = "\n".join(f'      <video muted loop playsinline preload="metadata" poster="{v}{n}.jpg" src="{v}{n}.mp4" aria-hidden="true"></video>'
                      for n, _, _ in t["escenas"])
    esc_t = "\n".join(f'          <div class="escena-txt" data-n="{k}"><h2>{e(h)}</h2><p>{e(p)}</p></div>' for k, (_, h, p) in enumerate(t["escenas"]))
    puntos = "".join("<i></i>" for _ in t["escenas"])
    marcas = "".join(f'<div data-n="{k}"></div>' for k in range(len(t["escenas"])))
    nx = "".join(f"<li>{e(x)}</li>" for x in t["nx_list"])
    inst = "".join(f"<li>{e(x)}</li>" for x in t["inst_list"])
    priv = "".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in t["priv"])
    legal = "".join(f'<a href="{a}">{e(b)}</a>' for a, b in t["legal"])
    anuncio = VIDEO_ANUNCIO[idioma]
    x = secciones_nuevas(idioma, raiz)
    oferta = f'<p class="oferta"><span>{e(t["oferta_eti"])}</span>{e(t["oferta_txt"])}</p>'
    return f"""<!doctype html>
<html lang="{LANG[idioma]}" data-type="software">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="page-type" content="software">
<meta name="site-kind" content="software">
<title>{e(t["title"])}</title>
<meta name="description" content="{e(t["desc"])}">
<meta name="theme-color" content="#06141B">
{seo_comun.compartir(idioma, t["title"], t["desc"], f"{DOMINIO}/{CARPETA[idioma]}")}
{seo_comun.datos(idioma, t["desc"], portada=True)}
<link rel="canonical" href="{DOMINIO}/{CARPETA[idioma]}">
{alternos}
<link rel="alternate" hreflang="x-default" href="{DOMINIO}/">
{seo_comun.ICONOS}
<link rel="preload" href="{raiz}fuentes/Geist-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{raiz}fuentes/geist.css">
<link rel="stylesheet" href="{raiz}fuentes/fuentes.css">
<style>{CSS}{CSS_SELLOS}</style>
</head>
<body>
<a class="salto" href="#contenido">{e(t["skip"])}</a>
<header class="barra">
  <div class="wrap">
    <a class="marca" href="#top">NEXOCONTROL</a>
    <nav class="enlaces" aria-label="{e(t["menu"])}">{nav}</nav>
    <div class="derecha">
      <span class="idiomas">{selector}</span>
      <a class="btn lleno chico" href="pro.html#pago">{e(t["cta"])}</a>
    </div>
  </div>
</header>

<main id="contenido">
  <section class="portada" id="top" aria-labelledby="h1">
    <div class="wrap">
      <div data-entra>
        <h1 id="h1">{e(t["h1"])}</h1>
        <p class="lead">{e(t["lead"])}</p>
        {oferta}<div class="acciones"><a class="btn lleno destacado" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="#video">{e(t["cta2"])}</a></div>
        <p class="prueba">{e(t["proof"])}</p>
      </div>
      <div class="arte" role="img" aria-label="{e(t["vs_alt"])}">
        <div class="movil"><video data-bucle muted loop playsinline autoplay preload="metadata" src="{v}movil_vscode_{'en' if idioma == 'en' else 'es'}.mp4" aria-hidden="true"></video></div>
        <div class="nota" aria-hidden="true"><h3>{e(t["nota_t"])}<span>VS Code</span></h3>{nota}</div>
      </div>
    </div>
  </section>

  <section class="escenas" id="escenas" aria-label="{e(t["escenas_h"])}">
    <div class="fijo">
{esc_f}
{esc_v}
      <div class="velo"></div>
      <div class="texto">
        <div class="wrap">
          <p class="eti"><b>NexoControl</b> · {e(t["escenas_h"])}</p>
{esc_t}
          <div class="puntos" aria-hidden="true">{puntos}</div>
        </div>
      </div>
    </div>
    <div class="marcas-escena" aria-hidden="true">{marcas}</div>
  </section>

  <section class="bloque" id="vscode" aria-labelledby="h-vs">
    <div class="wrap">
      <h2 id="h-vs">{e(t["vs_h"])}</h2>
      <p class="intro">{e(t["vs_p"])}</p>
      <div class="ventana" role="img" aria-label="{e(t["vs_alt"])}">
        <div class="barra-v"><i></i><i></i><i></i><span>estilos.css — Visual Studio Code</span></div>
        <video data-bucle muted loop playsinline preload="metadata" poster="{v}vscode_real.jpg" src="{v}vscode_real.mp4" aria-hidden="true"></video>
      </div>
    </div>
  </section>

  <section class="bloque" id="nexo" aria-labelledby="h-nx">
    <div class="wrap dos">
      <div class="telefono" role="img" aria-label="{e(t["nx_alt"])}"><video data-bucle muted loop playsinline preload="metadata" src="{v}movil_nexo_{'en' if idioma == 'en' else 'es'}.mp4" aria-hidden="true"></video></div>
      <div>
        <h2 id="h-nx">{e(t["nx_h"])}</h2>
        <ul class="lista">{nx}</ul>
      </div>
    </div>
  </section>

{x["remoto"]}{x["crea"]}{x["avatar"]}{x["perdido"]}{x["ias"]}  <section class="bloque" id="video" aria-labelledby="h-vid">
    <div class="wrap dos">
      <div>
        <h2 id="h-vid">{e(t["vid_h"])}</h2>
        <p class="nota-ia">{e(t["vid_p"])}</p>
      </div>
      <div class="telefono">
        <video id="anuncio" controls muted playsinline preload="metadata" width="720" height="1280" poster="{raiz}video/portada-{anuncio}.jpg" aria-label="{e(t["vid_label"])}">
          <source src="{raiz}video/nexocontrol-{anuncio}.mp4" type="video/mp4">
        </video>
      </div>
    </div>
  </section>

{x["empezar"]}  <section class="bloque" id="install" aria-labelledby="h-in">
    <div class="wrap dos">
      <div>
        <h2 id="h-in">{e(t["inst_h"])}</h2>
        <p>{e(t["inst_need"])}:</p>
        <ul>{inst}</ul>
      </div>
      <div>
        <p>{e(t["inst_p"])}</p>
        <ol class="pasos">{"".join(f"<li>{x}</li>" for x in t["inst_pasos"])}</ol>
        {oferta}<div class="acciones"><a class="btn lleno destacado" href="pro.html#pago">{e(t["inst_comprar"])}</a><a class="btn" href="pro.html">{e(t["ver_pro"])}</a></div>
        <p class="prueba">{e(t["empezar_aviso"])}</p>
        <p class="prueba"><a href="{REPO}" rel="noopener">{e(t["inst_codigo"])}</a></p>
    </div>
  </section>

  <section class="bloque" id="privacidad" aria-labelledby="h-pr">
    <div class="wrap">
      <h2 id="h-pr">{e(t["priv_h"])}</h2>
      <div class="tres">{priv}</div>
      <a href="privacy.html">{e(t["priv_mas"])}</a>
    </div>
  </section>

{x["seguridad"]}{x["empresa"]}{x["contacto"]}  <section class="cierre" aria-labelledby="h-ci">
    <div class="wrap">
      <h2 id="h-ci">{e(t["close_h"])}</h2>
      <p>{e(t["close_p"])}</p>
      {oferta}<div class="acciones"><a class="btn lleno destacado" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="#video">{e(t["cta2"])}</a></div>
    </div>
  </section>
{x["funciones"]}{x["ahorro"]}</main>

<footer>
  <div class="wrap pie-arriba">
    <div>
      <a class="marca" href="#top">NEXOCONTROL</a>
      <p class="pie-lema">{e(t["close_h"])}</p>
    </div>
    <div class="contactos">
      <a class="contacto" href="{REPO}"><svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg><span>GitHub</span></a>
      {"".join(f'<a class="contacto" href="{u}" rel="me noopener" target="_blank">{ic}<span>{n}</span></a>' for n, u, ic in seo_comun.redes_enlaces())}
      <a class="contacto" href="mailto:{CORREO}"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m4 7 8 6 8-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span>{CORREO}</span></a>
    </div>
  </div>
  <div class="wrap">{sellos(idioma, raiz)}</div>
  <div class="wrap pie-abajo">
    <span>{e(t["pie"])}</span>
    <nav aria-label="Legal">{legal}</nav>
  </div>
</footer>
<button class="btn chico pausa" id="pausa" type="button" data-pausa="{e(t["pausa"])}" data-seguir="{e(t["seguir"])}" aria-pressed="false" aria-label="{e(t["pausa"])}"><svg class="para" viewBox="0 0 18 18" aria-hidden="true"><rect x="4" y="3" width="3.5" height="12" rx="1" fill="currentColor"/><rect x="10.5" y="3" width="3.5" height="12" rx="1" fill="currentColor"/></svg><svg class="sigue" viewBox="0 0 18 18" aria-hidden="true"><path d="M5 3.5v11l10-5.5z" fill="currentColor"/></svg></button>
<script>{JS}</script>
</body>
</html>
"""


def main(destino: Path) -> None:
    for idioma in ("en", "es", "pt"):
        f = destino / CARPETA[idioma] / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(pagina(idioma), encoding="utf-8")
        print("Hecha", f)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs")
