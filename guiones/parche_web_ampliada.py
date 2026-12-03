"""Añade a la portada antigua (herramientas/web_portada.py) lo nuevo de la web estilo Apple, sin tocar lo que ya había:
clips nuevos, «Todo en uno», el avatar, seguridad, descarga del instalador, la empresa Nexo y el contacto (dic-2026)."""
from pathlib import Path

F = Path(__file__).resolve().parent.parent / "herramientas" / "web_portada.py"
crudo = F.read_bytes().decode("utf-8")
crlf = "\r\n" in crudo
s = crudo.replace("\r\n", "\n")

NUEVO = r'''
# Lo añadido en dic-2026 (lo que traía la web estilo Apple y la antigua no tenía, y el avatar). Va aparte para no tocar T.
EXE = f"{DOMINIO}/descargar/InstalarNexoControl.exe"
CLIPS_REMOTO = ["A1_E01", "A1_E02", "A1_E03", "A1_E04", "A1_E05"]
CLIPS_CREA = ["A3_E01", "A3_E02", "A3_E03", "A3_E04", "A3_E05", "A3_E06"]
CLIPS_PERDIDO = ["A2_E03", "A2_E04", "A2_E05"]
NUEVO = {
    "en": {
        "remoto_h": "Work from wherever you are.",
        "remoto_p": "Your computer doesn't know you've left. It carries on with the task at home while you check in from the beach, the street or the sofa.",
        "ia_escenas": "Scenes made with AI to show where you might be.",
        "crea_h": "Ask for it out loud. It builds it.",
        "crea_p": "With Claude Code on your PC, ask for whatever you want and it starts building it. A website for your workshop, a tool for your job or a game for your kids.",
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
                      ("Your PC on the TV", "Share the screen and drive it from your phone.")],
        "empezar_h": "Start today.", "empezar_p": "NexoControl. Your computer, in your pocket.",
        "descargar": "Download free for Windows", "ver_pro": "See NexoControl Pro",
        "empezar_req": "Windows 10 and 11. Works with Claude Code and your Claude plan.",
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
        "contacto_h": "Got a project?", "contacto_p": "Tell us about it. We'll get back to you soon.", "contacto_btn": "Write to us at",
    },
    "es": {
        "remoto_h": "Trabaja desde donde estás.",
        "remoto_p": "Tu ordenador no sabe que te has ido. Sigue con la tarea en casa mientras tú lo miras desde la playa, la calle o el sofá.",
        "ia_escenas": "Escenas hechas con IA para mostrar dónde podrías estar.",
        "crea_h": "Pídelo con tu voz. Lo crea.",
        "crea_p": "Con Claude Code en tu PC, le pides lo que quieras y se pone a construirlo. Una web para tu taller, una herramienta para tu trabajo o un juego para tus hijos.",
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
                      ("Tu PC en la tele", "Comparte la pantalla y manéjala desde el móvil.")],
        "empezar_h": "Empieza hoy.", "empezar_p": "NexoControl. Tu ordenador, en tu bolsillo.",
        "descargar": "Descargar gratis para Windows", "ver_pro": "Ver NexoControl Pro",
        "empezar_req": "Windows 10 y 11. Funciona con Claude Code y tu plan de Claude.",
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
        "contacto_h": "¿Tienes un proyecto?", "contacto_p": "Cuéntanoslo. Te respondemos pronto.", "contacto_btn": "Escríbenos a",
    },
    "pt": {
        "remoto_h": "Trabalhe de onde estiver.",
        "remoto_p": "Seu computador não sabe que você saiu. Ele segue com a tarefa em casa enquanto você acompanha da praia, da rua ou do sofá.",
        "ia_escenas": "Cenas criadas com IA para mostrar onde você pode estar.",
        "crea_h": "Peça com a sua voz. Ele cria.",
        "crea_p": "Com o Claude Code no seu PC, você pede o que quiser e ele começa a construir. Um site para o seu ateliê, uma ferramenta para o seu trabalho ou um jogo para os seus filhos.",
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
                      ("Seu PC na TV", "Compartilhe a tela e controle pelo celular.")],
        "empezar_h": "Comece hoje.", "empezar_p": "NexoControl. Seu computador, no seu bolso.",
        "descargar": "Baixar grátis para Windows", "ver_pro": "Ver o NexoControl Pro",
        "empezar_req": "Windows 10 e 11. Funciona com o Claude Code e o seu plano do Claude.",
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
        "contacto_h": "Tem um projeto?", "contacto_p": "Conte para a gente. Respondemos logo.", "contacto_btn": "Escreva para",
    },
}
for _i in T:
    T[_i].update(NUEVO[_i])
'''

FUNC = r'''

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
        <div class="acciones"><a class="btn lleno" href="{EXE}">{e(t["descargar"])}</a><a class="btn" href="pro.html">{e(t["ver_pro"])}</a></div>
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
'''

CSS_NUEVO = r"""
/* añadido dic-2026: clips, «Todo en uno», avatar, seguridad, empresa y contacto, con el mismo estilo */
.clips { --n: 4; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: clamp(12px, 1.6vw, 20px); max-width: calc(var(--n) * 250px); }
.clip { aspect-ratio: 9 / 16; border-radius: 22px; overflow: hidden; background: var(--hondo); border: 1px solid rgba(127, 231, 242, .12);
  box-shadow: 0 30px 60px -28px rgba(0, 0, 0, .8); }
.clip video { width: 100%; height: 100%; object-fit: cover; display: block; }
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
@media (max-width: 900px) {
  .clips { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; max-width: none; margin: 0 calc(-1 * var(--lado)); padding: 0 var(--lado) 8px; }
  .clip { flex: 0 0 min(62vw, 260px); scroll-snap-align: start; }
  .cuatro { grid-template-columns: 1fr 1fr; gap: 22px; }
}
@media (max-width: 480px) { .cuatro { grid-template-columns: 1fr; } }
"""


def cambiar(viejo: str, nuevo: str) -> None:
    global s
    assert s.count(viejo) == 1, viejo[:80]
    s = s.replace(viejo, nuevo)


cambiar('\n}\n\nCSS = r"""', "\n}\n" + NUEVO + '\nCSS = r"""')
cambiar('html { scroll-behavior: auto; } }\n"""', 'html { scroll-behavior: auto; } }\n' + CSS_NUEVO + '"""')
cambiar('\n\ndef pagina(idioma: str) -> str:', FUNC + '\n\ndef pagina(idioma: str) -> str:')
cambiar('    anuncio = VIDEO_ANUNCIO[idioma]\n', '    anuncio = VIDEO_ANUNCIO[idioma]\n    x = secciones_nuevas(idioma, raiz)\n')
cambiar('  <section class="bloque" id="video"',
        '{x["remoto"]}{x["crea"]}{x["avatar"]}{x["perdido"]}{x["funciones"]}  <section class="bloque" id="video"')
cambiar('  <section class="bloque" id="install"', '{x["empezar"]}  <section class="bloque" id="install"')
cambiar('  <section class="cierre"', '{x["seguridad"]}{x["empresa"]}{x["contacto"]}  <section class="cierre"')

F.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("hecho")
