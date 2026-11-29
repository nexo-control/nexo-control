"""Respuestas al momento, sin Claude, para las preguntas más habituales: estado del ordenador, hora, fecha,
el tiempo y la rutina «buenos días». En el idioma del cliente (es, en, pt); otro idioma → todo va a Claude.

Solo contesta preguntas (nunca órdenes): si la frase lleva un verbo de acción, un sujeto concreto
(«¿qué programa usa más memoria?») o algo que no reconoce, devuelve None y la pregunta va a Claude.
"""
import re
import unicodedata

_R = re.compile

# Cada idioma: cómo se reconocen las preguntas (sin tildes y en minúsculas) y cómo se contesta
L = {
    "es": {
        "accion": _R(r"\b(abre|abrir|cierra|cerrar|limpia|limpiar|borra|borrar|pon|poner|busca|buscar|instala|"
                     r"desinstala|apaga|reinicia|mueve|haz|hazme|cambia|ajusta|sube|baja|ejecuta|descarga|"
                     r"manda|envia|escribe|crea|toma|captura|libera|quita|vacia|mata|dime|optimiza|mejora|"
                     r"arregla|recuerdame|avisame|apunta)\b"),
        "concreta": _R(r"\b(programa|programas|proceso|procesos|aplicacion|aplicaciones|carpeta|carpetas|archivo|"
                       r"archivos|juego|juegos|usa|ocupa|ocupan|consume|consumen|gasta|gastan|calienta|calientan)\b"),
        "buenos_dias": _R(r"^\W*buen(os)? dias\b"),
        "hora": _R(r"que hora es|\bla hora\b"),
        "fecha": _R(r"que dia es|a que estamos|fecha de hoy|que fecha"),
        "tiempo": _R(r"tiempo hace|que tiempo|va a llover|llovera|hace calor|hace frio|\bel tiempo\b"),
        "otra_ciudad": _R(r"\ben [a-z]{3,}"),
        "temp": _R(r"temperatura|grados|calient|a cuanto esta"),
        "cpu": _R(r"procesador|\bcpu\b"),
        "gpu": _R(r"grafica|tarjeta|\bgpu\b"),
        "gpu_extra": "esta",
        "disco": _R(r"disco"),
        "ram": _R(r"\bram\b|memoria"),
        "espacio": _R(r"espacio|libre"),
        "estado": _R(r"como (esta|va) (el )?(ordenador|pc|equipo|sistema)|estado del (ordenador|pc|equipo|sistema)|"
                     r"^\W*temperaturas?\W*$"),
        "correo": _R(r"\b(correos?|e-?mails?|mails?|emilios?)\b"),
        "correo_nuevos": _R(r"\b(tengo|hay|ha llegado|han llegado|llegado|cuantos|algun|nuevos?|sin leer)\b"),
        "correo_concreto": _R(r"\b(correos?|e-?mails?|mails?) de \w|\b(lee|leeme|busca|buscar|responde|"
                              r"contesta|escribe|manda|envia|mandame|borra|abre|ultimo|reenvia)\b"),
        "dias": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
        "meses": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                  "noviembre", "diciembre"],
        "f_hora": "Son las {h}:{m:02d}", "f_fecha": "{dia}, {d} de {mes}", "f_hoy": "Hoy es {fecha}.",
        "f_buenos": "¡Buenos días! {hora} del {fecha}.", "f_agenda": " Hoy tienes: {cosas}.", "f_cosa": "a las {h}, {texto}",
        "f_pc": " Ordenador: ", "f_cpu_corto": "Procesador a {v} grados", "f_gpu_corto": "gráfica a {v}",
        "f_ram_corto": "memoria al {v} %", "f_avisos": "Avisos: {lista}.", "f_ok": "Todo en orden.",
        "f_sin_temp": "Ahora no tengo datos recientes de temperatura: el vigilante no responde.",
        "f_cpu": "El procesador está a {v} grados.", "f_gpu": "La gráfica está a {v} grados.",
        "f_discos": "Discos: {lista} grados.", "f_disco": "{n} a {v}",
        "f_ram": "La memoria está al {v} %, de {total} GB.", "f_espacio": "Espacio libre: {lista}.",
    },
    "en": {
        "accion": _R(r"\b(open|close|clean|delete|remove|put|search|find|install|uninstall|shut|turn|restart|move|make|"
                     r"do|change|set|raise|lower|run|download|send|write|create|take|capture|free up|empty|kill|tell|"
                     r"optimi[sz]e|improve|fix|remind|note|play|stop)\b"),
        "concreta": _R(r"\b(program|programs|process|processes|app|apps|application|applications|folder|folders|file|"
                       r"files|game|games|uses|using the most|takes|consumes|eats)\b"),
        "buenos_dias": _R(r"^\W*good morning\b"),
        "hora": _R(r"what time|\bthe time\b"),
        "fecha": _R(r"what day|what'?s the date|today'?s date|what date"),
        "tiempo": _R(r"weather|going to rain|will it rain|is it (hot|cold)|temperature outside"),
        "otra_ciudad": _R(r"\bin [a-z]{3,}"),
        "temp": _R(r"temperature|temp\b|degrees|hot|how warm"),
        "cpu": _R(r"processor|\bcpu\b"),
        "gpu": _R(r"graphics|video card|\bgpu\b"),
        "gpu_extra": None,
        "disco": _R(r"\bdisks?\b|\bdrives?\b"),
        "ram": _R(r"\bram\b|memory"),
        "espacio": _R(r"space|free (space|storage)|storage left"),
        "estado": _R(r"how(?:'s| is) (the )?(computer|pc|system)|(computer|pc|system) status|"
                     r"^\W*temperatures?\W*$"),
        "correo": _R(r"\b(e-?mails?|mails?|messages? in (my )?inbox)\b"),
        "correo_nuevos": _R(r"\b(do i have|have i got|any|new|unread|how many|arrived|got)\b"),
        "correo_concreto": _R(r"\b(e-?mails?|mails?) from \w|\b(read|search|find|reply|answer|write|send|delete|open|"
                              r"last|latest|forward)\b"),
        "dias": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "meses": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                  "November", "December"],
        "f_hora": "It's {h}:{m:02d}", "f_fecha": "{dia}, {mes} {d}", "f_hoy": "Today is {fecha}.",
        "f_buenos": "Good morning! {hora}, {fecha}.", "f_agenda": " Today you have: {cosas}.", "f_cosa": "at {h}, {texto}",
        "f_pc": " Computer: ", "f_cpu_corto": "processor at {v} degrees", "f_gpu_corto": "graphics card at {v}",
        "f_ram_corto": "memory at {v} %", "f_avisos": "Warnings: {lista}.", "f_ok": "All good.",
        "f_sin_temp": "I don't have recent temperature data right now: the temperature monitor isn't answering.",
        "f_cpu": "The processor is at {v} degrees.", "f_gpu": "The graphics card is at {v} degrees.",
        "f_discos": "Disks: {lista} degrees.", "f_disco": "{n} at {v}",
        "f_ram": "Memory is at {v} %, of {total} GB.", "f_espacio": "Free space: {lista}.",
    },
    "pt": {
        "accion": _R(r"\b(abra|abre|abrir|feche|fecha|fechar|limpe|limpa|limpar|apague|apaga|apagar|coloque|ponha|"
                     r"busque|procure|procurar|instale|desinstale|reinicie|mova|faca|faz|mude|ajuste|aumente|abaixe|"
                     r"execute|baixe|mande|envie|escreva|crie|tire|capture|libere|tire|esvazie|mate|diga|me diga|"
                     r"otimize|melhore|conserte|lembre|anote|toque|pare)\b"),
        "concreta": _R(r"\b(programa|programas|processo|processos|aplicativo|aplicativos|app|apps|pasta|pastas|arquivo|"
                       r"arquivos|jogo|jogos|usa|ocupa|ocupam|consome|consomem|gasta|gastam|esquenta|esquentam)\b"),
        "buenos_dias": _R(r"^\W*bom dia\b"),
        "hora": _R(r"que horas|\ba hora\b"),
        "fecha": _R(r"que dia e|que data|data de hoje|dia de hoje"),
        "tiempo": _R(r"\bo tempo\b|que tempo|vai chover|esta (calor|frio)|previsao"),
        "otra_ciudad": _R(r"\b(em|no|na) [a-z]{3,}"),
        "temp": _R(r"temperatura|graus|quente|esquent"),
        "cpu": _R(r"processador|\bcpu\b"),
        "gpu": _R(r"placa de video|placa grafica|\bgpu\b"),
        "gpu_extra": None,
        "disco": _R(r"\bdiscos?\b|\bhds?\b|\bssds?\b"),
        "ram": _R(r"\bram\b|memoria"),
        "espacio": _R(r"espaco|livre"),
        "estado": _R(r"como (esta|vai) o (computador|pc|sistema)|estado do (computador|pc|sistema)|"
                     r"^\W*temperaturas?\W*$"),
        "correo": _R(r"\b(e-?mails?|emails?|mensagens? na caixa)\b"),
        "correo_nuevos": _R(r"\b(tenho|tem|chegou|chegaram|quantos|algum|novos?|nao lidos?)\b"),
        "correo_concreto": _R(r"\b(e-?mails?) (do|da|de) \w|\b(leia|le|ler|busque|procure|responda|escreva|mande|envie|"
                              r"apague|abra|ultimo|encaminhe)\b"),
        "dias": ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"],
        "meses": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
                  "novembro", "dezembro"],
        "f_hora": "São {h}:{m:02d}", "f_fecha": "{dia}, {d} de {mes}", "f_hoy": "Hoje é {fecha}.",
        "f_buenos": "Bom dia! {hora} de {fecha}.", "f_agenda": " Hoje você tem: {cosas}.", "f_cosa": "às {h}, {texto}",
        "f_pc": " Computador: ", "f_cpu_corto": "processador a {v} graus", "f_gpu_corto": "placa de vídeo a {v}",
        "f_ram_corto": "memória em {v} %", "f_avisos": "Avisos: {lista}.", "f_ok": "Tudo certo.",
        "f_sin_temp": "Agora não tenho dados recentes de temperatura: o monitor não está respondendo.",
        "f_cpu": "O processador está a {v} graus.", "f_gpu": "A placa de vídeo está a {v} graus.",
        "f_discos": "Discos: {lista} graus.", "f_disco": "{n} a {v}",
        "f_ram": "A memória está em {v} %, de {total} GB.", "f_espacio": "Espaço livre: {lista}.",
    },
}
# Compatibilidad: listas en español que otros módulos puedan usar
DIAS, MESES = L["es"]["dias"], L["es"]["meses"]


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _num(x: float) -> str:
    return f"{x:.0f}"


def _hora(ahora, x: dict) -> str:
    return x["f_hora"].format(h=ahora.hour, m=ahora.minute)


def _fecha(ahora, x: dict) -> str:
    return x["f_fecha"].format(dia=x["dias"][ahora.weekday()], d=ahora.day, mes=x["meses"][ahora.month - 1])


def _estado(datos: dict, avisos: list | None, x: dict) -> str:
    t = datos.get("temperaturas") or {}
    partes = []
    if t.get("reciente") and t.get("cpu") is not None:
        partes.append(x["f_cpu_corto"].format(v=t["cpu"]))
    if t.get("reciente") and t.get("gpu") is not None:
        partes.append(x["f_gpu_corto"].format(v=t["gpu"]))
    partes.append(x["f_ram_corto"].format(v=_num(datos["ram_uso"])))
    malos = [a["texto"] for a in (avisos or []) if a["nivel"] != "ok"]
    cierre = x["f_avisos"].format(lista="; ".join(malos)) if malos else x["f_ok"]
    texto = ", ".join(partes) + ". " + cierre
    return texto[0].upper() + texto[1:]


def _rutina_manana(datos: dict, avisos: list | None, extra: dict, x: dict) -> str:
    ahora = extra["ahora"]
    texto = x["f_buenos"].format(hora=_hora(ahora, x), fecha=_fecha(ahora, x))
    if extra.get("tiempo"):
        texto += " " + extra["tiempo"]
    hoy = extra.get("hoy") or []
    if hoy:
        texto += x["f_agenda"].format(cosas="; ".join(x["f_cosa"].format(h=c["cuando"][11:16], texto=c["texto"]) for c in hoy))
    return texto + x["f_pc"] + _estado(datos, avisos, x)


def responder(pregunta: str, datos: dict | None, avisos: list | None, extra: dict | None = None,
              idioma: str = "es") -> str | None:
    if not datos or idioma not in L:
        return None
    x = L[idioma]
    p = _norm(pregunta)
    extra = extra or {}
    if extra.get("ahora") and x["buenos_dias"].search(p):
        return _rutina_manana(datos, avisos, extra, x)
    if x["accion"].search(p) or x["concreta"].search(p):
        return None
    if extra.get("ahora") and x["hora"].search(p):
        return _hora(extra["ahora"], x) + "."
    if extra.get("ahora") and x["fecha"].search(p):
        return x["f_hoy"].format(fecha=_fecha(extra["ahora"], x))
    if x["tiempo"].search(p):
        if x["otra_ciudad"].search(p):
            return None  # el tiempo de otra ciudad lo busca Claude
        return extra.get("tiempo") or None

    t = datos.get("temperaturas") or {}
    habla_temp = x["temp"].search(p)
    if x["cpu"].search(p) and habla_temp:
        return x["f_cpu"].format(v=t["cpu"]) if t.get("reciente") and t.get("cpu") is not None else x["f_sin_temp"]
    if x["gpu"].search(p) and (habla_temp or (x["gpu_extra"] and x["gpu_extra"] in p)):
        return x["f_gpu"].format(v=t["gpu"]) if t.get("reciente") and t.get("gpu") is not None else x["f_sin_temp"]
    if x["disco"].search(p) and habla_temp:
        if not t.get("reciente") or not t.get("discos"):
            return x["f_sin_temp"]
        return x["f_discos"].format(lista=", ".join(x["f_disco"].format(n=n, v=v) for n, v in t["discos"].items()))
    if x["ram"].search(p):
        return x["f_ram"].format(v=_num(datos["ram_uso"]), total=datos["ram_total_gb"])
    if x["espacio"].search(p):
        return x["f_espacio"].format(lista=", ".join(f"{d['letra']} {_num(d['libre_gb'])} GB" for d in datos["discos"]))
    if x["estado"].search(p):
        return _estado(datos, avisos, x)
    return None


def es_correos_nuevos(pregunta: str, idioma: str = "es") -> bool:
    """«¿Tengo correos nuevos?» y parecidas (sin remitente ni acción concreta): se contesta sin el cerebro."""
    if idioma not in L:
        return False
    x, p = L[idioma], _norm(pregunta)
    return bool(x["correo"].search(p) and x["correo_nuevos"].search(p) and not x["correo_concreto"].search(p))
