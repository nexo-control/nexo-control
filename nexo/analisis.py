"""Reglas del análisis: con los datos del sistema devuelve avisos en el idioma del cliente, de más grave a menos."""

ORDEN = ["grave", "aviso", "ok"]
T = {
    "es": {"vigilante": "El vigilante de temperatura no da datos recientes", "cpu": "Procesador a {v} °C",
           "gpu": "Gráfica a {v} °C", "disco_temp": "Disco {n} a {v} °C",
           "espacio": "Disco {l}: solo quedan {gb} GB libres ({pct:.0f} %)",
           "salud": "El disco {n} da problemas de salud ({s}): haz copia de seguridad", "ram": "Memoria al {v:.0f} %",
           "temporales": "Archivos temporales: {gb:.1f} GB", "papelera": "La papelera ocupa {gb:.1f} GB",
           "reiniciar": "Llevas {d:.0f} días sin reiniciar", "ok": "Todo en orden"},
    "en": {"vigilante": "The temperature monitor has no recent data", "cpu": "Processor at {v} °C",
           "gpu": "Graphics card at {v} °C", "disco_temp": "Disk {n} at {v} °C",
           "espacio": "Disk {l}: only {gb} GB free ({pct:.0f} %)",
           "salud": "Disk {n} reports health problems ({s}): back it up", "ram": "Memory at {v:.0f} %",
           "temporales": "Temporary files: {gb:.1f} GB", "papelera": "Recycle Bin takes up {gb:.1f} GB",
           "reiniciar": "{d:.0f} days without restarting", "ok": "All good"},
    "pt": {"vigilante": "O monitor de temperatura não tem dados recentes", "cpu": "Processador a {v} °C",
           "gpu": "Placa de vídeo a {v} °C", "disco_temp": "Disco {n} a {v} °C",
           "espacio": "Disco {l}: só restam {gb} GB livres ({pct:.0f} %)",
           "salud": "O disco {n} tem problemas de saúde ({s}): faça backup", "ram": "Memória em {v:.0f} %",
           "temporales": "Arquivos temporários: {gb:.1f} GB", "papelera": "A lixeira ocupa {gb:.1f} GB",
           "reiniciar": "{d:.0f} dias sem reiniciar", "ok": "Tudo certo"},
}


def _aviso(id_, nivel, texto, arreglo=None):
    return {"id": id_, "nivel": nivel, "texto": texto, "arreglo": arreglo}


def _nivel(valor, grave, aviso):
    if valor is None:
        return None
    if valor >= grave:
        return "grave"
    if valor >= aviso:
        return "aviso"
    return None


def analizar(datos: dict, extra: dict, umbrales: dict, idioma: str = "es") -> list:
    x = T.get(idioma, T["en"])
    u = umbrales
    avisos = []
    t = datos.get("temperaturas") or {}

    if not t.get("reciente"):
        avisos.append(_aviso("vigilante", "aviso", x["vigilante"]))
    else:
        n = _nivel(t.get("cpu"), u["cpu_grave"], u["cpu_aviso"])
        if n:
            avisos.append(_aviso("cpu_temp", n, x["cpu"].format(v=t["cpu"])))
        n = _nivel(t.get("gpu"), u["gpu_grave"], u["gpu_aviso"])
        if n:
            avisos.append(_aviso("gpu_temp", n, x["gpu"].format(v=t["gpu"])))
        for nombre, temp in (t.get("discos") or {}).items():
            n = _nivel(temp, u["disco_grave"], u["disco_aviso"])
            if n:
                avisos.append(_aviso(f"disco_temp_{nombre}", n, x["disco_temp"].format(n=nombre, v=temp)))

    for d in datos.get("discos") or []:
        pct = d["pct_libre"]
        if pct < u["libre_grave_pct"]:
            nivel = "grave"
        elif pct < u["libre_aviso_pct"]:
            nivel = "aviso"
        else:
            continue
        avisos.append(_aviso(f"espacio_{d['letra']}", nivel,
                             x["espacio"].format(l=d["letra"], gb=d["libre_gb"], pct=pct)))

    for s in datos.get("salud_discos") or []:
        if s.get("salud") not in ("Healthy", "?"):
            avisos.append(_aviso(f"salud_{s['nombre']}", "grave",
                                 x["salud"].format(n=s["nombre"], s=s["salud"])))

    if datos.get("ram_uso", 0) >= u["ram_aviso_pct"]:
        avisos.append(_aviso("ram", "aviso", x["ram"].format(v=datos["ram_uso"])))

    if extra.get("temporales_gb", 0) >= u["basura_aviso_gb"]:
        avisos.append(_aviso("temporales", "aviso",
                             x["temporales"].format(gb=extra["temporales_gb"]), "temporales"))
    if extra.get("papelera_gb", 0) >= u["basura_aviso_gb"]:
        avisos.append(_aviso("papelera", "aviso", x["papelera"].format(gb=extra["papelera_gb"]), "papelera"))

    if datos.get("dias_encendido", 0) >= u["dias_encendido_aviso"]:
        avisos.append(_aviso("reiniciar", "aviso",
                             x["reiniciar"].format(d=datos["dias_encendido"])))

    if not avisos:
        return [_aviso("ok", "ok", x["ok"])]
    return sorted(avisos, key=lambda a: ORDEN.index(a["nivel"]))
