"""Lo que Nexo dice o enseña por su cuenta (sin pasar por Claude), en el idioma del cliente: es, en o pt.

    frases.f(cfg, "sin_micro")            cfg puede ser la configuración o directamente el idioma
"""

T = {
    "es": {
        "vscode_no": "VS Code no está conectado con Nexo.",
        "vscode_hecho": "Hecho, me pongo a ello.",
        "vscode_cerrado": "VS Code no está abierto.",
        "vscode_termino": "VS Code ha terminado",
        "arreglo_no": "No sé hacer ese arreglo.",
        "que_temporales": "archivos temporales", "que_papelera": "la papelera",
        "limpiar_nada": "No hay nada que limpiar en {que}.",
        "limpiar_ofrecer": "Puedo liberar {tam} de {que} ({n} archivos). ¿Lo hago?",
        "limpiar_en_uso": " {n} archivos estaban en uso y se quedan.",
        "limpiar_hecho": "Listo: he liberado {tam} de {que}.{extra}",
        "sin_micro": "No hay ningún micrófono conectado. Puedes escribirme abajo.",
        "movil_sin_config": "El móvil no está configurado todavía.",
        "no_entendido": "No te he entendido. Repítelo, por favor.",
        "muy_corto": "Solo me ha llegado medio segundo de audio: el micrófono del móvil se ha cortado. "
                     "Toca el núcleo, espera a que ponga «Te escucho» y habla.",
        "sin_permiso": "Sin permiso. Vincula el móvil con el código de la pantalla de Nexo.",
        "solo_nexo": "Solo desde la página de Nexo.",
        "codigo_mal": "Código equivocado o caducado.",
        "tele_no_esta": "No encuentro la tele en la red. Activa en la tele la depuración por red (ADB) y que esté encendida.",
        "tele_no_deja": "La tele no deja conectarse. Mira si en la tele salió un aviso para permitir la depuración y "
                        "acéptalo, y vuelve a probar.",
        "tele_sin_navegador": "La tele no ha podido abrir la página. ¿Tiene un navegador instalado?",
        "tele_pagina": "Pantalla de Nexo: compártela desde el móvil.",
        "hoy": "hoy a las {hora}", "manana": "mañana a las {hora}", "otro_dia": "el {dia} {d} de {mes} a las {hora}",
        "uso_sesion": "Llevas un {pct} % de la sesión de 5 horas, que se renueva {cuando}",
        "uso_semana": "del límite semanal llevas un {pct} %, se renueva {cuando}",
        "uso_nada": "No sé cuánto uso de Claude llevas ahora mismo.",
        "uso_sesion_renovada": "La sesión de 5 horas ya se ha renovado", "uso_semana_renovada": "el límite semanal ya se ha renovado",
        "cerebro_cupo": "He llegado al límite de uso de Claude. Inténtalo más tarde.",
        "cerebro_tiempo": "Estoy tardando demasiado. Inténtalo otra vez.",
        "cerebro_otro": "Ahora mismo no puedo pensar. Inténtalo en un momento.",
    },
    "en": {
        "vscode_no": "VS Code isn't connected to Nexo.",
        "vscode_hecho": "Done, I'm on it.",
        "vscode_cerrado": "VS Code isn't open.",
        "vscode_termino": "VS Code has finished",
        "arreglo_no": "I don't know how to do that fix.",
        "que_temporales": "temporary files", "que_papelera": "the Recycle Bin",
        "limpiar_nada": "There's nothing to clean in {que}.",
        "limpiar_ofrecer": "I can free {tam} from {que} ({n} files). Shall I?",
        "limpiar_en_uso": " {n} files were in use and stay.",
        "limpiar_hecho": "Done: I freed {tam} from {que}.{extra}",
        "sin_micro": "There's no microphone connected. You can type to me below.",
        "movil_sin_config": "The phone isn't set up yet.",
        "no_entendido": "I didn't understand you. Please say it again.",
        "muy_corto": "Only half a second of audio reached me: the phone microphone cut out. "
                     "Tap the core, wait until it says “Listening” and speak.",
        "sin_permiso": "No permission. Link the phone with the code on the Nexo screen.",
        "solo_nexo": "Only from the Nexo page.",
        "codigo_mal": "Wrong or expired code.",
        "tele_no_esta": "I can't find the TV on the network. On the TV, turn on network debugging (ADB) and keep it on.",
        "tele_no_deja": "The TV won't let me connect. Check whether the TV showed a prompt to allow debugging, accept it, "
                        "and try again.",
        "tele_sin_navegador": "The TV couldn't open the page. Does it have a browser installed?",
        "tele_pagina": "Nexo screen: share it from your phone.",
        "hoy": "today at {hora}", "manana": "tomorrow at {hora}", "otro_dia": "on {dia}, {mes} {d} at {hora}",
        "uso_sesion": "You've used {pct} % of the 5-hour session, which resets {cuando}",
        "uso_semana": "you've used {pct} % of the weekly limit, which resets {cuando}",
        "uso_nada": "I don't know how much Claude usage you have right now.",
        "uso_sesion_renovada": "The 5-hour session has already reset", "uso_semana_renovada": "the weekly limit has already reset",
        "cerebro_cupo": "I've hit the Claude usage limit. Try again later.",
        "cerebro_tiempo": "I'm taking too long. Please try again.",
        "cerebro_otro": "I can't think right now. Try again in a moment.",
    },
    "pt": {
        "vscode_no": "O VS Code não está conectado ao Nexo.",
        "vscode_hecho": "Feito, já estou nisso.",
        "vscode_cerrado": "O VS Code não está aberto.",
        "vscode_termino": "O VS Code terminou",
        "arreglo_no": "Não sei fazer esse ajuste.",
        "que_temporales": "arquivos temporários", "que_papelera": "a lixeira",
        "limpiar_nada": "Não há nada para limpar em {que}.",
        "limpiar_ofrecer": "Posso liberar {tam} de {que} ({n} arquivos). Faço?",
        "limpiar_en_uso": " {n} arquivos estavam em uso e ficam.",
        "limpiar_hecho": "Pronto: liberei {tam} de {que}.{extra}",
        "sin_micro": "Não há microfone conectado. Você pode escrever para mim abaixo.",
        "movil_sin_config": "O celular ainda não está configurado.",
        "no_entendido": "Não entendi. Repita, por favor.",
        "muy_corto": "Só chegou meio segundo de áudio: o microfone do celular cortou. "
                     "Toque no núcleo, espere aparecer «Escutando» e fale.",
        "sin_permiso": "Sem permissão. Conecte o celular com o código da tela do Nexo.",
        "solo_nexo": "Só pela página do Nexo.",
        "codigo_mal": "Código errado ou expirado.",
        "tele_no_esta": "Não encontro a TV na rede. Ative na TV a depuração pela rede (ADB) e deixe-a ligada.",
        "tele_no_deja": "A TV não deixa conectar. Veja se apareceu na TV um aviso para permitir a depuração, aceite e "
                        "tente de novo.",
        "tele_sin_navegador": "A TV não conseguiu abrir a página. Ela tem um navegador instalado?",
        "tele_pagina": "Tela do Nexo: compartilhe pelo celular.",
        "hoy": "hoje às {hora}", "manana": "amanhã às {hora}", "otro_dia": "{dia}, {d} de {mes} às {hora}",
        "uso_sesion": "Você usou {pct} % da sessão de 5 horas, que renova {cuando}",
        "uso_semana": "do limite semanal você usou {pct} %, que renova {cuando}",
        "uso_nada": "Não sei quanto uso do Claude você tem agora.",
        "uso_sesion_renovada": "A sessão de 5 horas já renovou", "uso_semana_renovada": "o limite semanal já renovou",
        "cerebro_cupo": "Cheguei ao limite de uso do Claude. Tente mais tarde.",
        "cerebro_tiempo": "Estou demorando demais. Tente de novo.",
        "cerebro_otro": "Agora não consigo pensar. Tente daqui a pouco.",
    },
}
DIAS = {"es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
        "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "pt": ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]}
MESES = {"es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                "noviembre", "diciembre"],
         "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December"],
         "pt": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
                "novembro", "dezembro"]}


def idioma_de(cfg) -> str:
    i = cfg.get("idioma") if isinstance(cfg, dict) else cfg
    return i if i in T else "en"


def f(cfg, clave: str, **v) -> str:
    return T[idioma_de(cfg)][clave].format(**v)


def mb(n: int, cfg="es") -> str:
    t = f"{n / 1e6:.1f}"
    return (t if idioma_de(cfg) == "en" else t.replace(".", ",")) + " MB"
