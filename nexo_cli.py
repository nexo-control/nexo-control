"""Órdenes de Nexo para Claude: estado | analizar | simular <tipo> | limpiar <tipo> | ventanas | delante <qué>. Imprime JSON."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from datetime import datetime, timedelta  # noqa: E402

from nexo import agenda, analisis, config, correo, limpieza, listas, sistema, tiempo, ventanas  # noqa: E402


def _agenda() -> agenda.Agenda:
    config.DATOS.mkdir(parents=True, exist_ok=True)
    return agenda.Agenda(config.DATOS / "agenda.json")


def _listas() -> listas.Listas:
    config.DATOS.mkdir(parents=True, exist_ok=True)
    return listas.Listas(config.DATOS / "listas.json")


def _cuando(texto: str) -> datetime:
    """«+300» = dentro de 300 s; si no, fecha y hora ISO local («2030-01-02T07:30»)."""
    if texto.startswith("+"):
        return datetime.now().replace(microsecond=0) + timedelta(seconds=int(texto[1:]))
    return datetime.fromisoformat(texto)


def extra(cfg: dict) -> dict:
    return {
        "temporales_gb": limpieza.simular("temporales", cfg)["bytes"] / 1e9,
        "papelera_gb": limpieza.simular("papelera", cfg)["bytes"] / 1e9,
    }


def _opcion(args: list, nombre: str, defecto=None):
    if nombre in args and args.index(nombre) + 1 < len(args):
        return args[args.index(nombre) + 1]
    return defecto


def _correo(args: list) -> dict:
    """correo cuentas | recientes [--no-leidos] [--n N] | buscar <consulta> | leer <id> |
    enviar --para X --asunto Y --texto Z [--confirmado]   (todas admiten --cuenta <dirección>)"""
    cuentas = correo.cargar_cuentas()
    if not cuentas:
        return {"error": "No hay ninguna cuenta de correo configurada (~/.jarvis/correo.env)."}
    orden = args[0] if args else ""
    if orden == "cuentas":
        return {"cuentas": list(cuentas)}
    direccion = (_opcion(args, "--cuenta") or next(iter(cuentas))).lower()
    if direccion not in cuentas:
        return {"error": f"No conozco la cuenta {direccion}. Tengo: {', '.join(cuentas)}"}
    if orden == "enviar":
        para, asunto, texto = _opcion(args, "--para"), _opcion(args, "--asunto", ""), _opcion(args, "--texto", "")
        if not para or "@" not in para or not texto:
            return {"error": "Falta --para (con @) o --texto."}
        borrador = {"de": direccion, "para": para, "asunto": asunto, "texto": texto}
        if "--confirmado" not in args:  # nunca se envía sin que la persona lo haya aprobado
            return {"borrador": borrador, "aviso": "No enviado. Léeselo y, si dice que sí, repite con --confirmado."}
    try:
        with correo.Cuenta(direccion, cuentas[direccion]) as c:
            if orden == "recientes":
                return {"cuenta": direccion, "correos": c.recientes(int(_opcion(args, "--n", 10)), "--no-leidos" in args)}
            if orden == "buscar" and len(args) >= 2:
                valores = {i + 1 for i, a in enumerate(args) if a in ("--cuenta", "--n")}  # lo que va tras una opción
                consulta = " ".join(a for i, a in enumerate(args) if i >= 1 and not a.startswith("--") and i not in valores)
                return {"cuenta": direccion, "correos": c.buscar(consulta, int(_opcion(args, "--n", 10)))}
            if orden == "leer" and len(args) >= 2:
                return {"cuenta": direccion, "correo": c.leer(args[1]) or "No encuentro ese correo."}
            if orden == "enviar":
                c.enviar(borrador["para"], borrador["asunto"], borrador["texto"])
                return {"enviado": borrador}
    except correo.imaplib.IMAP4.error:
        return {"error": f"Gmail no acepta la contraseña de aplicación de {direccion}. Hay que crear otra."}
    except (OSError, correo.smtplib.SMTPException) as e:
        return {"error": f"No se pudo conectar con el correo ({type(e).__name__})."}
    return {"error": _correo.__doc__}


def _video(args: list) -> dict:
    """video servicios | video generar --prompt "…" [--imagen URL] [--duracion 5] [--formato 16:9|9:16|1:1]
    [--calidad-min 80] [--confirmado]"""
    from nexo import generadores as g
    lista = g.proveedores()
    if args[:1] == ["servicios"]:
        return {"servicios": g.servicios_estado(lista)}
    if args[:1] == ["generar"] and _opcion(args, "--prompt"):
        pet = g.Peticion(_opcion(args, "--prompt"), _opcion(args, "--imagen"), int(_opcion(args, "--duracion", 5)),
                         _opcion(args, "--formato", "16:9"), int(_opcion(args, "--calidad-min", 0)))
        r = g.generar(pet, lista, confirmado="--confirmado" in args)
        if r.get("url"):  # guardar en la carpeta de vídeos de la persona (los enlaces de los servicios caducan)
            import urllib.request
            from datetime import datetime
            carpeta = Path(config.cargar().get("carpetas", {}).get("videos") or Path.home() / "Videos") / "Nexo"
            carpeta.mkdir(parents=True, exist_ok=True)
            destino = carpeta / g.nombre_fichero(r["servicio"], r["modelo"], datetime.now())
            urllib.request.urlretrieve(r["url"], destino)
            r["fichero"] = str(destino)
            g.apuntar(carpeta / "registro-videos.csv", r, pet.prompt)
        return r
    return {"error": _video.__doc__}


def _imagen(args: list) -> dict:
    """imagen generar --prompt "…" [--formato 1:1|16:9|9:16|4:5…] [--resolucion 1K|2K|4K] [--referencia URL]… [--confirmado]"""
    from nexo import generadores as g
    if args[:1] != ["generar"] or not _opcion(args, "--prompt"):
        return {"error": _imagen.__doc__}
    refs = [args[i + 1] for i, a in enumerate(args[:-1]) if a == "--referencia"]
    r = g.generar_imagen(_opcion(args, "--prompt"), _opcion(args, "--formato", "1:1"), _opcion(args, "--resolucion", "2K"),
                         refs, confirmado="--confirmado" in args)
    if r.get("url"):  # guardar en la carpeta de imágenes de la persona (los enlaces caducan)
        import urllib.request
        from datetime import datetime
        carpeta = Path(config.cargar().get("carpetas", {}).get("imagenes") or Path.home() / "Pictures") / "Nexo"
        carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / g.nombre_fichero(r["servicio"], r["modelo"], datetime.now()).replace(".mp4", ".png")
        urllib.request.urlretrieve(r["url"], destino)
        r["fichero"] = str(destino)
        g.apuntar(carpeta / "registro-imagenes.csv", r, _opcion(args, "--prompt"))
    return r


def main(args: list) -> dict:
    cfg = config.cargar()
    if args[:1] == ["estado"]:
        return sistema.tomar_datos(cfg)
    if args[:1] == ["analizar"]:
        return {"avisos": analisis.analizar(sistema.tomar_datos(cfg), extra(cfg), cfg["umbrales"], cfg.get("idioma", "en"))}
    if len(args) == 2 and args[0] == "simular":
        return limpieza.simular(args[1], cfg)
    if len(args) == 2 and args[0] == "limpiar":
        return limpieza.ejecutar(args[1], cfg)
    if len(args) >= 3 and args[0] == "aviso":
        try:
            cuando = _cuando(args[2])
        except ValueError:
            return {"error": "Hora no válida: usa +segundos o AAAA-MM-DDTHH:MM"}
        resto = [a for a in args[3:] if a != "--diario"]
        a = _agenda()
        i = a.anadir(args[1], cuando, " ".join(resto), "diario" if "--diario" in args else None)
        return {"apuntado": next(x for x in a.listar() if x["id"] == i)}
    if args[:1] == ["avisos"]:
        return {"avisos": _agenda().listar()}
    if len(args) == 2 and args[0] == "quitar-aviso":
        return {"quitado": _agenda().quitar(args[1])}
    if len(args) >= 2 and args[0] == "lista":
        l, nombre = _listas(), args[1]
        if len(args) >= 4 and args[2] in ("añadir", "anadir"):
            l.anadir(nombre, " ".join(args[3:]))
        elif len(args) >= 4 and args[2] == "quitar":
            l.quitar(nombre, " ".join(args[3:]))
        elif len(args) == 3 and args[2] == "vaciar":
            l.vaciar(nombre)
        return {"lista": nombre, "cosas": l.ver(nombre)}
    if args[:1] == ["listas"]:
        return {"listas": {n: _listas().ver(n) for n in _listas().nombres()}}
    if args[:1] == ["tiempo"]:
        c = cfg["ciudad"]
        d = tiempo.consultar(c["lat"], c["lon"]) if c.get("lat") is not None else None
        return {"tiempo": tiempo.frase(d, c["nombre"], cfg.get("idioma", "en")) if d else "No weather data right now."}
    if args[:1] == ["perfil"]:  # datos de la persona para las altas en webs (~/.jarvis/perfil.json)
        try:
            return json.loads((Path.home() / ".jarvis" / "perfil.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"error": "No hay datos guardados de la persona (~/.jarvis/perfil.json)."}
    if args[:1] == ["imagen"]:
        return _imagen(args[1:])
    if args[:1] == ["video"]:
        return _video(args[1:])
    if args[:1] == ["equipo"]:  # otros ordenadores con Nexo en el móvil: equipo lista | añadir "Nombre" <enlace> | quitar <id>
        from nexo import equipos
        if len(args) >= 4 and args[1] in ("añadir", "anadir"):
            try:
                e = equipos.anadir(args[2], args[3])
            except ValueError as err:
                return {"error": str(err)}
            return {"añadido": e["nombre"], "id": e["id"], "nota": "Reinicia la página del móvil para ver la pestaña."}
        if len(args) == 3 and args[1] == "quitar":
            return {"quitado": equipos.quitar(args[2])}
        return {"equipos": equipos.publico(equipos.cargar())}
    if args[:2] == ["pro", "activar"] and len(args) >= 3:  # plan Pro: pro activar <CLAVE> ["Nombre del PC"]
        from nexo import pro
        try:
            return pro.activar(args[2], cfg["pro_servidor"], config.CARPETA / "config.json",
                               nombre=args[3] if len(args) > 3 else None)
        except pro.ErrorPro as err:
            return {"error": str(err)}
    if args[:1] == ["correo"]:
        return _correo(args[1:])
    if args[:1] == ["abrir"] and len(args) >= 2:  # abrir o traer delante cualquier programa, en un paso
        from nexo import abrir
        return abrir.abrir(" ".join(args[1:]))
    if args[:1] == ["whatsapp"] and len(args) >= 2:  # whatsapp "texto" [--a yo|+número]: enviado en un paso
        from nexo import whatsapp
        resto = list(args[1:])
        destino = "yo"
        if "--a" in resto:
            i = resto.index("--a")
            destino = resto[i + 1] if i + 1 < len(resto) else "yo"
            del resto[i:i + 2]
        return whatsapp.enviar(" ".join(resto), destino)
    if args[:1] == ["pantalla"]:  # vista rápida para manejar el ratón (ver instrucciones)
        from nexo import vista
        resto = [a for a in args[1:] if a != "--mirar"]
        if resto[:1] == ["mirar"]:
            zona = tuple(resto[1:5]) if len(resto) >= 5 else None
            return vista.mirar(zona)
        if resto[:1] == ["texto"]:
            return vista.texto()
        if resto[:1] == ["limpiar"]:
            return {"borradas": vista.limpiar()}
        return vista.accion(resto, mirar="--mirar" in args)
    if args[:1] == ["mostrar"] and len(args) >= 2:  # mostrar <archivo|carpeta|web> [título]: al Visualizador del móvil
        from nexo import visor
        x = visor.Visor(config.DATOS / "visor", idioma=config.cargar().get("idioma", "en")).mostrar(args[1], " ".join(args[2:]))
        return x if x.get("error") else {"mostrado": x["titulo"], "tipo": x["tipo"],
                                         "nota": "Ya sale en el Visualizador de la pestaña Nexo, con «Mandar al WhatsApp». / Now in the Viewer (Nexo tab), with Send to WhatsApp."}
    if args[:1] == ["ventanas"]:
        return {"ventanas": [{k: v[k] for k in ("titulo", "proceso", "pid", "minimizada")} for v in ventanas.listar()]}
    if len(args) >= 2 and args[0] == "delante":
        v = ventanas.traer_delante(" ".join(args[1:]))
        return {"delante": v["titulo"]} if v else {"error": "No encuentro esa ventana"}
    return {"error": "Uso: estado | analizar | simular <temporales|papelera> | limpiar <temporales|papelera> | ventanas | delante <qué> | aviso <temporizador|alarma|recordatorio> <+seg|ISO> <texto> [--diario] | avisos | quitar-aviso <id> | lista <nombre> [añadir|quitar <cosa>|vaciar] | listas | tiempo | correo …"}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, indent=1))
