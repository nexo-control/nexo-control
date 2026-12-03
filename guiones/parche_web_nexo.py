"""Pedido del dueño (03-dic-2026, noche): en la portada «Comprar» en vez de «Instalarlo» (lleva al pago y después se baja el
.exe, nada de GitHub), «Claude» cambiado por Nexo (salvo el requisito de instalar y los logos), textos con más explicación
(más funciones y «Lo que te ahorras») y los logos de las IAs a las que se conecta. En la página Pro: logos de pago y la
descarga del instalador nada más pagar."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def abrir(f: Path):
    crudo = f.read_bytes().decode("utf-8")
    return crudo.replace("\r\n", "\n"), "\r\n" in crudo


def guardar(f: Path, s: str, crlf: bool):
    f.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


def cambiar(s: str, viejo: str, nuevo: str) -> str:
    assert s.count(viejo) == 1, (s.count(viejo), viejo[:90])
    return s.replace(viejo, nuevo)


# ---------------------------------------------------------------- portada
F = RAIZ / "herramientas" / "web_portada.py"
s, crlf = abrir(F)

# Botón principal: Comprar
s = cambiar(s, '"cta": "Install it", "cta2": "Watch the video"', '"cta": "Buy now", "cta2": "Watch the video"')
s = cambiar(s, '"cta": "Instalarlo", "cta2": "Ver el vídeo"', '"cta": "Comprar", "cta2": "Ver el vídeo"')
s = cambiar(s, '"cta": "Instalar", "cta2": "Ver o vídeo"', '"cta": "Comprar", "cta2": "Ver o vídeo"')
s = cambiar(s, '"proof": "Free and open source. Windows 10 and 11."',
            '"proof": "Free to use at home. Pro, to reach it from anywhere: $20 to start, then $5 a month. Windows 10 and 11."')
s = cambiar(s, '"proof": "Gratis y de código abierto. Windows 10 y 11."',
            '"proof": "Gratis para usarlo en casa. Pro, para llegar desde cualquier sitio: 20 $ al empezar y 5 $ al mes. Windows 10 y 11."')
s = cambiar(s, '"proof": "Grátis e de código aberto. Windows 10 e 11."',
            '"proof": "Grátis para usar em casa. Pro, para acessar de qualquer lugar: US$ 20 para começar e US$ 5 por mês. Windows 10 e 11."')

# Requisito de instalar: la única frase con Claude (el programa lo necesita de verdad)
s = cambiar(s, '"Claude Code signed in with your Claude plan. Today NexoControl works with Claude."',
            '"A Claude account with Claude Code, the engine that Nexo runs on"')
s = cambiar(s, '"Claude Code con tu plan de Claude. Hoy NexoControl funciona con Claude."',
            '"Una cuenta de Claude con Claude Code, el motor con el que funciona Nexo"')
s = cambiar(s, '"Claude Code com o seu plano do Claude. Hoje o NexoControl funciona com o Claude."',
            '"Uma conta do Claude com o Claude Code, o motor com que o Nexo funciona"')

# Instalar: pasos sencillos (comprar, bajar, abrir) en vez de PowerShell
s = cambiar(s, '"inst_p": "Download the ZIP and right-click <b>instalar.ps1</b> &gt; Run with PowerShell. It installs whatever is missing, and the first time a page asks for your language, name and city."',
            '"inst_p": "Three steps, no technical knowledge needed:"')
s = cambiar(s, '"inst_p": "Descarga el ZIP y pulsa con el botón derecho en <b>instalar.ps1</b> &gt; Ejecutar con PowerShell. Instala lo que falte y, la primera vez, una página te pide el idioma, tu nombre y tu ciudad."',
            '"inst_p": "Tres pasos, sin saber nada de informática:"')
s = cambiar(s, '"inst_p": "Baixe o ZIP e clique com o botão direito em <b>instalar.ps1</b> &gt; Executar com o PowerShell. Ele instala o que faltar e, na primeira vez, uma página pede o idioma, seu nome e sua cidade."',
            '"inst_p": "Três passos, sem saber nada de informática:"')

# Pie: sin nombrar a Claude
s = cambiar(s, '"pie": "NexoControl · MIT license · An independent project, not affiliated with Anthropic or Microsoft. Claude is a trademark of Anthropic; VS Code is a trademark of Microsoft."',
            '"pie": "NexoControl · MIT license · An independent project. The brands and logos shown belong to their owners; VS Code is a trademark of Microsoft."')
s = cambiar(s, '"pie": "NexoControl · Licencia MIT · Proyecto independiente, sin relación con Anthropic ni Microsoft. Claude es una marca de Anthropic; VS Code es una marca de Microsoft."',
            '"pie": "NexoControl · Licencia MIT · Proyecto independiente. Las marcas y logos que aparecen son de sus dueños; VS Code es una marca de Microsoft."')
s = cambiar(s, '"pie": "NexoControl · Licença MIT · Projeto independente, sem ligação com a Anthropic nem a Microsoft. Claude é uma marca da Anthropic; VS Code é uma marca da Microsoft."',
            '"pie": "NexoControl · Licença MIT · Projeto independente. As marcas e logos que aparecem pertencem aos seus donos; VS Code é uma marca da Microsoft."')

# Textos añadidos en dic-2026 que nombraban a Claude
s = cambiar(s, '"crea_p": "With Claude Code on your PC, ask for whatever you want',
            '"crea_p": "With Nexo on your PC, ask for whatever you want')
s = cambiar(s, '"crea_p": "Con Claude Code en tu PC, le pides', '"crea_p": "Con Nexo en tu PC, le pides')
s = cambiar(s, '"crea_p": "Com o Claude Code no seu PC, você pede', '"crea_p": "Com o Nexo no seu PC, você pede')
s = cambiar(s, '"empezar_req": "Windows 10 and 11. Works with Claude Code and your Claude plan."',
            '"empezar_req": "Windows 10 and 11. It installs everything it needs by itself."')
s = cambiar(s, '"empezar_req": "Windows 10 y 11. Funciona con Claude Code y tu plan de Claude."',
            '"empezar_req": "Windows 10 y 11. Instala solo todo lo que necesita."')
s = cambiar(s, '"empezar_req": "Windows 10 e 11. Funciona com o Claude Code e o seu plano do Claude."',
            '"empezar_req": "Windows 10 e 11. Instala sozinho tudo o que precisa."')

# Todo en uno: seis funciones más (todas existen en el programa)
s = cambiar(s, '''                      ("Your PC on the TV", "Share the screen and drive it from your phone.")],''',
            '''                      ("Your PC on the TV", "Share the screen and drive it from your phone."),
                      ("Your screen on your phone", "See and drive your computer from your phone, like remote desktop, with nothing else to install."),
                      ("Your PC's vital signs", "Temperatures, memory and disks live, with an alert if something goes wrong."),
                      ("Alarms, reminders and lists", "Timers, your shopping list and your to-dos, by voice."),
                      ("What you spend on AI", "The Spending tab shows what each connected service has cost you."),
                      ("Several computers", "Each PC gets its own tab on your phone, and you can check your office computers too."),
                      ("Safe clean-up", "It clears temporary files and empties the bin, and tells you first how much space you will free.")],''')
s = cambiar(s, '''                      ("Tu PC en la tele", "Comparte la pantalla y manéjala desde el móvil.")],''',
            '''                      ("Tu PC en la tele", "Comparte la pantalla y manéjala desde el móvil."),
                      ("Tu pantalla en el móvil", "Ve y maneja el ordenador desde el móvil, como un escritorio remoto, sin instalar nada más."),
                      ("Las constantes del PC", "Temperaturas, memoria y discos en directo, con un aviso si algo va mal."),
                      ("Alarmas, recordatorios y listas", "Temporizadores, la lista de la compra y tus tareas, con la voz."),
                      ("Lo que gastas en IA", "La pestaña Gastos te dice lo que llevas gastado en cada servicio conectado."),
                      ("Varios ordenadores", "Cada PC tiene su pestaña en el móvil, y también ves los ordenadores de la oficina."),
                      ("Limpieza segura", "Borra los temporales y vacía la papelera. Antes te dice cuánto espacio vas a liberar.")],''')
s = cambiar(s, '''                      ("Seu PC na TV", "Compartilhe a tela e controle pelo celular.")],''',
            '''                      ("Seu PC na TV", "Compartilhe a tela e controle pelo celular."),
                      ("Sua tela no celular", "Veja e controle o computador pelo celular, como uma área de trabalho remota, sem instalar mais nada."),
                      ("Os sinais vitais do PC", "Temperaturas, memória e discos ao vivo, com um aviso se algo der errado."),
                      ("Alarmes, lembretes e listas", "Temporizadores, a lista de compras e as suas tarefas, pela voz."),
                      ("Quanto você gasta com IA", "A aba Gastos mostra quanto você já gastou em cada serviço conectado."),
                      ("Vários computadores", "Cada PC tem a sua aba no celular, e você também vê os computadores do escritório."),
                      ("Limpeza segura", "Apaga os temporários e esvazia a lixeira. Antes diz quanto espaço vai liberar.")],''')

# Textos nuevos: Lo que te ahorras, las IAs y los pasos de instalar
NUEVOS = {
    "en": '''        "ahorro_h": "What it saves you.",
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
        "inst_pasos": ["<b>Buy Pro</b> with PayPal or a card, or start with the free version.",
                       "<b>Download the installer</b>, a single file for Windows.",
                       "<b>Open it</b> and follow the steps. It installs whatever is missing, and the first time it asks for your language, name and city."],
        "inst_comprar": "Buy Pro", "inst_gratis": "Download the installer",
        "inst_codigo": "Are you a developer? The source code is on GitHub.",
''',
    "es": '''        "ahorro_h": "Lo que te ahorras.",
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
        "inst_pasos": ["<b>Compra Pro</b> con PayPal o con tarjeta, o empieza con la versión gratis.",
                       "<b>Descarga el instalador</b>, un único archivo para Windows.",
                       "<b>Ábrelo</b> y sigue los pasos. Instala lo que falte y, la primera vez, te pide el idioma, tu nombre y tu ciudad."],
        "inst_comprar": "Comprar Pro", "inst_gratis": "Descargar el instalador",
        "inst_codigo": "¿Eres programador? El código está en GitHub.",
''',
    "pt": '''        "ahorro_h": "O que você economiza.",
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
        "inst_pasos": ["<b>Compre o Pro</b> com PayPal ou cartão, ou comece com a versão grátis.",
                       "<b>Baixe o instalador</b>, um único arquivo para Windows.",
                       "<b>Abra</b> e siga os passos. Ele instala o que faltar e, na primeira vez, pede o idioma, seu nome e sua cidade."],
        "inst_comprar": "Comprar o Pro", "inst_gratis": "Baixar o instalador",
        "inst_codigo": "Você é programador? O código está no GitHub.",
''',
}
for idioma, bloque in NUEVOS.items():
    clave = {"en": '        "contacto_h": "Got a project?"', "es": '        "contacto_h": "¿Tienes un proyecto?"',
             "pt": '        "contacto_h": "Tem um projeto?"'}[idioma]
    s = cambiar(s, clave, bloque + clave)

# Lista de logos y cómo se pintan (los SVG están en docs/img/ias, revisados: solo dibujo, sin código ni enlaces)
s = cambiar(s, 'CLIPS_PERDIDO = ["A2_E03", "A2_E04", "A2_E05"]\n',
            '''CLIPS_PERDIDO = ["A2_E03", "A2_E04", "A2_E05"]
IAS = [("claude", "Claude"), ("openai", "ChatGPT"), ("gemini", "Gemini"), ("grok", "Grok"), ("deepseek", "DeepSeek"),
       ("mistral", "Mistral"), ("groq", "Groq"), ("cerebras", "Cerebras"), ("openrouter", "OpenRouter"), ("nvidia", "NVIDIA"),
       ("huggingface", "Hugging Face"), ("cloudflare", "Cloudflare")]
''')
s = cambiar(s, '\n\ndef _clips(nombres: list, m: str) -> str:', '''

def svg_logo(ruta: Path) -> str:
    """El SVG de un logo, en línea (así toma el color del texto), sin tamaño fijo, título ni estilos."""
    import re
    t = ruta.read_text(encoding="utf-8")
    t = re.sub(r"<title>.*?</title>", "", t, flags=re.S)
    t = re.sub(r'\\s(width|height|style|role)="[^"]*"', "", t)
    return t.replace("<svg", '<svg aria-hidden="true" focusable="false"', 1).strip()


def _clips(nombres: list, m: str) -> str:''')

s = cambiar(s, '''    av = "".join(f"<li>{e(a)}</li>" for a in t["avatar_list"])''', '''    aho = "".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in t["ahorro"])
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
    av = "".join(f"<li>{e(a)}</li>" for a in t["avatar_list"])''')

# Plantilla: Comprar lleva al pago; Todo en uno + Lo que te ahorras + IAs; Instalar sin GitHub
s = cambiar(s, '<a class="btn lleno chico" href="#install">{e(t["cta"])}</a>', '<a class="btn lleno chico" href="pro.html#pago">{e(t["cta"])}</a>')
s = cambiar(s, '<div class="acciones"><a class="btn lleno" href="#install">{e(t["cta"])}</a><a class="btn" href="#video">',
            '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="#video">')
s = cambiar(s, '<div class="acciones"><a class="btn lleno" href="#install">{e(t["cta"])}</a><a class="btn" href="{REPO}" rel="noopener">★ {e(t["star"])}</a></div>',
            '<div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["cta"])}</a><a class="btn" href="{EXE}">{e(t["inst_gratis"])}</a></div>')
s = cambiar(s, '{x["funciones"]}  <section class="bloque" id="video"', '{x["funciones"]}{x["ahorro"]}{x["ias"]}  <section class="bloque" id="video"')
s = cambiar(s, '''        <p>{t["inst_p"]} <a href="{REPO}/blob/main/docs/INSTALL.md">{e(t["inst_guia"])}</a>.</p>
      </div>
<pre><code>git clone {REPO}.git
cd nexo-control
py -3.12 -m venv .venv
.venv{BS}Scripts{BS}python -m pip install -r requirements.txt
<span class="com"># {"speech model" if idioma == "en" else "modelo de voz"}: en, es, pt</span>
.venv{BS}Scripts{BS}python herramientas{BS}descargar_modelos.py {idioma}
.venv{BS}Scripts{BS}pythonw iniciar.pyw</code></pre>''', '''      </div>
      <div>
        <p>{e(t["inst_p"])}</p>
        <ol class="pasos">{"".join(f"<li>{x}</li>" for x in t["inst_pasos"])}</ol>
        <div class="acciones"><a class="btn lleno" href="pro.html#pago">{e(t["inst_comprar"])}</a><a class="btn" href="{EXE}">{e(t["inst_gratis"])}</a></div>
        <p class="prueba">{e(t["empezar_aviso"])}</p>
        <p class="prueba"><a href="{REPO}" rel="noopener">{e(t["inst_codigo"])}</a></p>''')

s = cambiar(s, '#contacto { min-height: auto; padding-bottom: 40px; }\n', '''#contacto { min-height: auto; padding-bottom: 40px; }
ul.logos { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 14px; }
ul.logos li { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; min-height: 128px; padding: 20px 10px;
  border: 1px solid var(--borde); border-radius: 18px; background: rgba(15, 42, 54, .45); color: var(--niebla); font-size: 15px; text-align: center;
  transition: transform .25s var(--sale), border-color .2s, color .2s; }
ul.logos li:hover { transform: translateY(-2px); border-color: var(--hielo); color: #fff; }
ul.logos svg { width: 40px; height: 40px; fill: currentColor; }
ol.pasos { margin: 0 0 26px; padding-left: 22px; display: grid; gap: 12px; }
ol.pasos b { color: #fff; font-weight: 600; }
''')
s = cambiar(s, '  .cuatro { grid-template-columns: 1fr 1fr; gap: 22px; }\n}', '  .cuatro { grid-template-columns: 1fr 1fr; gap: 22px; }\n  ul.logos { grid-template-columns: repeat(3, minmax(0, 1fr)); }\n}')
guardar(F, s, crlf)

# ---------------------------------------------------------------- página Pro
F = RAIZ / "herramientas" / "pagina_pro.py"
s, crlf = abrir(F)
EXE = "https://getnexocontrol.com/descargar/InstalarNexoControl.exe"
s = cambiar(s, '''                  "On your PC, open NexoControl, go to the Services tab and paste the key in the License box. "
                  "Press Activate, then close NexoControl and open it again."],''',
            f'''                  "<a href=\\"{EXE}\\">Download the installer</a>, open it and follow the steps.",
                  "On your PC, open NexoControl, go to the Services tab and paste the key in the License box. "
                  "Press Activate, then close NexoControl and open it again."],''')
s = cambiar(s, '''                  "En tu PC, abre NexoControl, ve a la pestaña Servicios y pega la clave en el recuadro Licencia. "
                  "Pulsa Activar y después cierra NexoControl y vuelve a abrirlo."],''',
            f'''                  "<a href=\\"{EXE}\\">Descarga el instalador</a>, ábrelo y sigue los pasos.",
                  "En tu PC, abre NexoControl, ve a la pestaña Servicios y pega la clave en el recuadro Licencia. "
                  "Pulsa Activar y después cierra NexoControl y vuelve a abrirlo."],''')
s = cambiar(s, '''                  "No seu PC, abra o NexoControl, vá até a aba Serviços e cole a chave no quadro Licença. "
                  "Toque em Ativar e depois feche o NexoControl e abra de novo."],''',
            f'''                  "<a href=\\"{EXE}\\">Baixe o instalador</a>, abra e siga os passos.",
                  "No seu PC, abra o NexoControl, vá até a aba Serviços e cole a chave no quadro Licença. "
                  "Toque em Ativar e depois feche o NexoControl e abra de novo."],''')
s = cambiar(s, '"tras": "Keep it safe. Now run the command from step 3 with this key.",',
            '"tras": "Keep it safe. Now download the installer and, once NexoControl is open, paste the key in the Services tab.",\n'
            '        "bajar": "Download the installer", "paga_con": "Pay with a Visa or Mastercard card, or with your PayPal account.",')
s = cambiar(s, '"tras": "Guárdala. Ahora ejecuta la orden del paso 3 con esta clave.",',
            '"tras": "Guárdala. Ahora descarga el instalador y, cuando NexoControl esté abierto, pega la clave en la pestaña Servicios.",\n'
            '        "bajar": "Descargar el instalador", "paga_con": "Paga con tarjeta Visa o Mastercard, o con tu cuenta de PayPal.",')
s = cambiar(s, '"tras": "Guarde-a. Agora execute o comando do passo 3 com esta chave.",',
            '"tras": "Guarde-a. Agora baixe o instalador e, quando o NexoControl estiver aberto, cole a chave na aba Serviços.",\n'
            '        "bajar": "Baixar o instalador", "paga_con": "Pague com cartão Visa ou Mastercard, ou com a sua conta PayPal.",')
s = cambiar(s, '''<button type="button" id="copiar">{t["copiar"]}</button></div><p>{t["tras"]}</p></div></div>''',
            '''<button type="button" id="copiar">{t["copiar"]}</button></div><p>{t["tras"]}</p>
<p><a class="bajar" href="''' + EXE + '''">{t["bajar"]}</a></p></div></div>''')
s = cambiar(s, '''        pago = f"""<div class="pago" id="pago"><div id="boton-paypal"></div>''',
            '''        pago = f"""<div class="pago" id="pago">{tarjetas(t)}<div id="boton-paypal"></div>''')
s = cambiar(s, '''        pago = f'<div class="pago"><p class="aviso">{t["pronto"]}</p></div>\'''',
            '''        pago = f'<div class="pago" id="pago"><p class="aviso">{t["pronto"]}</p></div>\'''')
s = cambiar(s, '\n\ndef cuerpo(idioma: str, cliente: str, plan: str) -> str:', '''

def tarjetas(t: dict) -> str:
    """Logos de cómo se puede pagar (lo que acepta el botón de PayPal), en línea para que tomen el color del texto."""
    import web_portada
    carpeta = pl.DOCS / "img" / "pago"
    logos = "".join(f'<span title="{n}">{web_portada.svg_logo(carpeta / (f + ".svg"))}</span>'
                    for f, n in (("visa", "Visa"), ("mastercard", "Mastercard"), ("paypal", "PayPal")))
    return f'<p class="tarjetas" aria-label="{escape(t["paga_con"])}">{logos}</p><p class="paga-con">{t["paga_con"]}</p>'


def cuerpo(idioma: str, cliente: str, plan: str) -> str:''')
s = cambiar(s, '  .clave button:active { transform: scale(.97); }\n', '''  .clave button:active { transform: scale(.97); }
  .tarjetas { display: flex; gap: 18px; align-items: center; margin: 0 0 8px; color: #fff; }
  .tarjetas svg { width: 42px; height: 42px; fill: currentColor; display: block; }
  .paga-con { margin: 0 0 18px; color: var(--niebla); font-size: 15px; }
  a.bajar { display: inline-block; margin-top: 6px; padding: 10px 20px; border-radius: 999px; background: var(--hielo); color: var(--abisal); font-weight: 600; text-decoration: none; }
''')
guardar(F, s, crlf)
print("hecho")
