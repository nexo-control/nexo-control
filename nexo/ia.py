"""El asistente de la pestaña IA del móvil: las IA gratuitas (Groq, Cerebras, Gemini) con memoria y con resultados.

Todo lo que contesta queda escrito en el recuadro de resultados del móvil, con lo que haya creado:
- imágenes con Cloudflare Workers AI (FLUX, gratis hasta 10.000 «neuronas» al día, unas 40 imágenes),
- PDF hechos en el propio ordenador (fpdf2),
- tu avatar: un vídeo tuyo hablando con tu foto y tu voz (InfiniteTalk en kie.ai, con tu cuenta y solo si dices que sí),
- y si se lo pides, te lo manda a tu WhatsApp (las fotos y los PDF como archivo, no como enlace).
También tiene las manos de la pestaña Pantalla (abrir webs y programas, teclas, mirar la pantalla…).
La conversación y lo que lleva gastado cada IA se guardan en datos/ia/ para que no se pierdan al reiniciar.
"""
import base64
import json
import re
import secrets
import threading
import time
from pathlib import Path

import requests

from . import avatar as avatar_mod
from . import manos

MAX_RESULTADOS = 60
CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/run/@cf/black-forest-labs/flux-1-schnell"
LETRAS = (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf"))

HERRAMIENTAS_IA = [
    {"type": "function", "function": {"name": "crear_imagen",
     "description": "Crea una imagen nueva a partir de una descripción. Escribe la descripción EN INGLÉS y con detalle.",
     "parameters": {"type": "object", "properties": {"descripcion_en_ingles": {"type": "string"}},
                    "required": ["descripcion_en_ingles"]}}},
    {"type": "function", "function": {"name": "crear_pdf",
     "description": "Crea un documento PDF. El texto puede llevar títulos en líneas que empiecen por «# » y párrafos separados por líneas en blanco.",
     "parameters": {"type": "object", "properties": {"titulo": {"type": "string"}, "texto": {"type": "string"},
                                                     "incluir_fotos_subidas": {"type": "boolean"}},
                    "required": ["titulo", "texto"]}}},
    {"type": "function", "function": {"name": "mirar_subidas",
     "description": "Mira las fotos o PDF que el usuario ha subido desde el móvil y contesta una pregunta sobre ellos (qué se ve, qué pone, resumir, traducir…).",
     "parameters": {"type": "object", "properties": {"pregunta": {"type": "string"}}, "required": ["pregunta"]}}},
    {"type": "function", "function": {"name": "rehacer_foto",
     "description": "Crea una foto nueva parecida a la que ha subido el usuario, con los cambios que pida (de noche, otro fondo, otro estilo…). Escribe los cambios EN INGLÉS. No retoca la original: hace una versión nueva.",
     "parameters": {"type": "object", "properties": {"cambios_en_ingles": {"type": "string"}}, "required": ["cambios_en_ingles"]}}},
    {"type": "function", "function": {"name": "crear_avatar",
     "description": "Hace un vídeo del usuario hablando (su avatar) con la última foto suya que ha subido y la última "
                    "grabación de su voz. Si no ha grabado su voz, usa texto_a_decir con la voz de Nexo. Cuesta dinero en "
                    "SU cuenta de kie.ai: llama primero SIN confirmado para saber el precio y díselo; solo cuando él "
                    "conteste que sí, vuelve a llamar con confirmado=true.",
     "parameters": {"type": "object", "properties": {"texto_a_decir": {"type": "string"},
                                                     "calidad": {"type": "string", "enum": ["720p", "480p"]},
                                                     "confirmado": {"type": "boolean"}}}}},
    {"type": "function", "function": {"name": "mandar_whatsapp",
     "description": "Manda al WhatsApp del usuario lo último que has creado (imagen o PDF) o, si no hay nada creado, el texto que indiques.",
     "parameters": {"type": "object", "properties": {"texto": {"type": "string"}}}}},
]

SISTEMA_IA = """Eres Nexo, el asistente del usuario. Te habla desde la pestaña IA del móvil. Contesta en {idioma}, claro y breve
(tu respuesta se lee en voz alta y queda escrita en su recuadro de resultados).
- Si pide una foto, imagen o dibujo, usa crear_imagen (descripción en inglés). Si pide un documento o PDF, usa crear_pdf
  con el contenido completo y bien ordenado.
- Si pide que se lo mandes al WhatsApp, usa mandar_whatsapp después de crearlo.
- Si ha subido fotos o PDF, usa mirar_subidas para verlos antes de contestar sobre ellos; para cambiar una foto usa
  rehacer_foto (avisa de que es una versión nueva, no un retoque); para un PDF con sus fotos, crear_pdf con incluir_fotos_subidas.
- Si pide su avatar (un vídeo suyo hablando), usa crear_avatar: necesita una foto suya subida y su voz grabada (botón
  «Grabar voz») o un texto para decir. Dile el precio que te dé y espera su «sí» antes de llamar con confirmado=true.
- También puedes manejar el ordenador (abrir webs y programas, teclas, mirar la pantalla) y buscar información actual.
- NUNCA pagues, compres, borres, publiques ni envíes mensajes a otras personas sin confirmación.
- No inventes datos. Si algo falla, dilo con sinceridad.
- Contesta solo lo necesario: sin saludos ni preguntas de relleno al final."""


MAX_SUBIDA = 15 * 1024 * 1024


def nombre_seguro(n: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{6,60}\.(jpg|pdf|mp3|mp4)", n or ""))


def hacer_pdf(ruta: Path, titulo: str, texto: str, fotos: list | None = None) -> None:
    from fpdf import FPDF
    pdf = FPDF(format="A4")
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(True, 18)
    if LETRAS[0].exists():
        pdf.add_font("letra", "", str(LETRAS[0]))
        pdf.add_font("letra", "B", str(LETRAS[1] if LETRAS[1].exists() else LETRAS[0]))
        letra, limpiar = "letra", (lambda t: t)
    else:  # sin Arial: letra básica (sin algunos signos)
        letra, limpiar = "helvetica", (lambda t: t.encode("latin-1", "replace").decode("latin-1"))
    pdf.add_page()
    pdf.set_font(letra, "B", 18)
    pdf.multi_cell(0, 9, limpiar(titulo.strip()), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    for bloque in re.split(r"\n\s*\n", texto.strip()):
        for linea in bloque.split("\n"):
            linea = linea.rstrip()
            if linea.startswith("#"):
                pdf.ln(2)
                pdf.set_font(letra, "B", 14)
                pdf.multi_cell(0, 7, limpiar(linea.lstrip("#").strip()), new_x="LMARGIN", new_y="NEXT")
            elif linea:
                pdf.set_font(letra, "", 11)
                pdf.multi_cell(0, 6, limpiar(re.sub(r"[*_`]+", "", linea)), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
    for f in fotos or []:  # las fotos subidas, cada una a lo ancho de la página
        try:
            pdf.image(str(f), w=pdf.epw)
            pdf.ln(4)
        except Exception:  # noqa: BLE001 - una foto rara no estropea el PDF
            pass
    pdf.output(str(ruta))


AVISOS = {
    "es": {"grande": "El archivo está vacío o pesa más de 15 MB.", "tipo": "Solo puedo con fotos (JPG, PNG, WEBP), PDF y audio.",
           "sin_whatsapp": "WhatsApp no está disponible en este ordenador", "audio_malo": "No he podido leer ese audio.",
           "avatar_titulo": "Tu avatar", "avatar_listo": "Ya está tu avatar: es el vídeo de abajo.",
           "avatar_fallo": "No se ha podido hacer tu avatar: {e}. No se ha cobrado lo que no se ha hecho."},
    "en": {"grande": "The file is empty or larger than 15 MB.", "tipo": "I can only take photos (JPG, PNG, WEBP), PDFs and audio.",
           "sin_whatsapp": "WhatsApp isn't available on this computer", "audio_malo": "I couldn't read that audio.",
           "avatar_titulo": "Your avatar", "avatar_listo": "Your avatar is ready: it's the video below.",
           "avatar_fallo": "Your avatar couldn't be made: {e}. Nothing that wasn't made is charged."},
    "pt": {"grande": "O arquivo está vazio ou tem mais de 15 MB.", "tipo": "Só aceito fotos (JPG, PNG, WEBP), PDF e áudio.",
           "sin_whatsapp": "O WhatsApp não está disponível neste computador", "audio_malo": "Não consegui ler esse áudio.",
           "avatar_titulo": "Seu avatar", "avatar_listo": "Seu avatar está pronto: é o vídeo abaixo.",
           "avatar_fallo": "Não deu para fazer o seu avatar: {e}. O que não foi feito não é cobrado."},
}


class Asistente(manos.Manos):
    def __init__(self, pantalla, abrir, carpeta: Path, claves: dict | None = None, llamar=None, ojos=None,
                 rapida=None, idioma: str = "es", dibujar=None, whatsapp=None, mirar=None, avatar=None, voz=None,
                 ffmpeg: str = "ffmpeg"):
        super().__init__(pantalla, abrir, claves=claves, llamar=llamar, ojos=ojos, rapida=rapida, idioma=idioma)
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.herramientas = self.herramientas + HERRAMIENTAS_IA
        self.uso = manos.Uso(self.carpeta / "uso.json")
        self.dibujar = dibujar or self._dibujar        # (descripción) -> bytes JPEG
        self.mirar = mirar or self._mirar              # (archivos subidos, pregunta) -> texto (los ojos de Gemini)
        self.whatsapp = whatsapp                       # módulo con enviar(texto) y enviar_archivo(ruta, pie)
        self.avatar = avatar or avatar_mod.Generador(self.claves, ffmpeg)  # el vídeo del usuario hablando (kie)
        self.voz = voz or self._voz                    # (texto) -> audio, la voz de Nexo para el avatar sin grabación
        self.turno = 0                                 # cada petición; el «sí» del avatar tiene que llegar en otra
        self.avatar_pendiente: dict | None = None
        self.cerrojo = threading.Lock()
        self.adjuntos: list = []
        self.subidas: list = []        # subidas esperando a la próxima petición
        self.ultimas_subidas: list = []  # las de la última petición (para «ahora hazla de noche»)
        self.fichero = self.carpeta / "resultados.json"
        try:
            self.resultados = json.loads(self.fichero.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.resultados = []
        for r in self.resultados[-manos.MEMORIA // 2:]:  # memoria de lo último hablado, también tras reiniciar
            self.historia += [{"role": "user", "content": r["pregunta"]}, {"role": "assistant", "content": r["texto"]}]

    def sistema(self) -> str:
        return SISTEMA_IA.format(idioma=manos.IDIOMAS[self.idioma])

    # ----- herramientas nuevas -----
    def _dibujar(self, descripcion: str) -> bytes:
        cuenta, clave = self.claves.get("CLOUDFLARE_ACCOUNT_ID"), self.claves.get("CLOUDFLARE_AI_TOKEN")
        if not (cuenta and clave):
            raise RuntimeError("sin clave de Cloudflare")
        r = requests.post(CLOUDFLARE.format(cuenta=cuenta), headers={"Authorization": f"Bearer {clave}"},
                          json={"prompt": descripcion[:2000], "steps": 6}, timeout=90)
        if r.status_code >= 400:
            raise RuntimeError(f"HTTP {r.status_code}")
        self.uso.apuntar("Cloudflare", {}, neuronas=float(r.headers.get("cf-ai-neurons") or 0))
        return base64.b64decode(r.json()["result"]["image"])

    def _guardar(self, contenido: bytes | None, extension: str, tipo: str, titulo: str) -> dict:
        nombre = f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}.{extension}"
        if contenido is not None:
            (self.carpeta / nombre).write_bytes(contenido)
        a = {"tipo": tipo, "nombre": nombre, "titulo": titulo[:80]}
        self.adjuntos.append(a)
        return a

    def _herramienta(self, nombre: str, a: dict) -> str:
        if nombre == "crear_imagen":
            desc = str(a.get("descripcion_en_ingles") or a.get("descripcion") or "")
            self._guardar(self.dibujar(desc), "jpg", "imagen", desc)
            return "imagen creada y puesta en el recuadro de resultados"
        if nombre == "crear_pdf":
            titulo = str(a.get("titulo") or "Documento")
            adj = self._guardar(None, "pdf", "pdf", titulo)
            fotos = [self.carpeta / x["nombre"] for x in self.ultimas_subidas if x["tipo"] == "imagen"] \
                if a.get("incluir_fotos_subidas") else []
            hacer_pdf(self.carpeta / adj["nombre"], titulo, str(a.get("texto") or ""), fotos)
            return "PDF creado y puesto en el recuadro de resultados"
        if nombre == "mirar_subidas":
            if not self.ultimas_subidas:
                return "no ha subido nada"
            return self.mirar(self.ultimas_subidas, str(a.get("pregunta") or "Describe lo que hay."))
        if nombre == "rehacer_foto":
            fotos = [x for x in self.ultimas_subidas if x["tipo"] == "imagen"]
            if not fotos:
                return "no ha subido ninguna foto"
            base = self.mirar(fotos[-1:], "Describe this photo in English in great detail (subject, composition, colours, "
                                          "light, style) as a prompt for an image generator. Only the description.")
            cambios = str(a.get("cambios_en_ingles") or "")
            self._guardar(self.dibujar(f"{base}\nChanges: {cambios}"), "jpg", "imagen", cambios or "versión nueva")
            return "foto nueva creada y puesta en el recuadro de resultados (es una versión nueva, no un retoque)"
        if nombre == "crear_avatar":
            return self._crear_avatar(a)
        if nombre == "mandar_whatsapp":
            if not self.whatsapp:
                return "WhatsApp no está disponible en este ordenador"
            ultimo = self.adjuntos[-1] if self.adjuntos else (self._ultimo_adjunto() or
                                                              (self.ultimas_subidas[-1] if self.ultimas_subidas else None))
            if ultimo:
                r = self.whatsapp.enviar_archivo(str(self.carpeta / ultimo["nombre"]), pie=ultimo["titulo"] if ultimo["tipo"] == "pdf" else "")
            else:
                r = self.whatsapp.enviar(str(a.get("texto") or "")[:3000])
            return "enviado a su WhatsApp" if not r.get("error") else f"no se pudo: {r['error']}"
        return super()._herramienta(nombre, a)

    # ----- tu avatar -----
    def _voz(self, texto: str) -> bytes:
        from . import voz_kokoro
        wav = voz_kokoro.sintetizar(texto, self.idioma)
        if not wav:
            raise RuntimeError("la voz de Nexo no está instalada")
        return wav

    def _crear_avatar(self, a: dict) -> str:
        fotos = [x for x in self.ultimas_subidas if x["tipo"] == "imagen"]
        voces = [x for x in self.ultimas_subidas if x["tipo"] == "audio"]
        if not fotos:
            return "NO hecho: falta una foto suya. Que suba con el «+» una foto de frente, con buena luz."
        if not self.avatar.configurado():
            return ("NO hecho: hace falta su cuenta de kie.ai (de pago, unos 0,06 $ por segundo de vídeo). Que se dé de "
                    "alta en https://kie.ai, recargue saldo y pegue su clave (KIE_API_KEY) en la pestaña Servicios.")
        texto = str(a.get("texto_a_decir") or "").strip()
        if voces:
            audio, origen = self.carpeta / voces[-1]["nombre"], voces[-1]["nombre"]
        elif texto:
            origen = "texto:" + texto
            audio = None
        else:
            return "NO hecho: falta su voz. Que la grabe con el botón «Grabar voz» o que te diga qué quiere que diga."
        resolucion = a.get("calidad") if a.get("calidad") in avatar_mod.PRECIO_S else "720p"
        if audio is None:  # se hace la voz ya, para saber cuánto dura y cuánto cuesta
            pendiente = self.avatar_pendiente or {}
            audio = pendiente.get("audio") if pendiente.get("origen") == origen else None
            if audio is None or not Path(audio).exists():
                audio = self.carpeta / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}.mp3"
                try:
                    self.avatar.a_mp3(self.voz(texto[:1500]), audio)
                except Exception as e:  # noqa: BLE001
                    return f"NO hecho: no se ha podido hacer la voz ({e})."
        try:
            segundos = self.avatar.duracion(audio)
        except Exception:  # noqa: BLE001
            return "NO hecho: no se ha podido leer su grabación. Que la grabe otra vez."
        if segundos > self.avatar.MAX + 0.5:
            return f"NO hecho: la voz dura {segundos:.0f} s y el máximo son {self.avatar.MAX} s. Que grabe algo más corto."
        precio = avatar_mod.coste(segundos, resolucion)
        clave = (fotos[-1]["nombre"], origen, resolucion)
        p = self.avatar_pendiente
        if not (a.get("confirmado") and p and p["clave"] == clave and p["turno"] < self.turno):
            self.avatar_pendiente = {"clave": clave, "turno": self.turno, "origen": origen, "audio": audio}
            return (f"NO hecho todavía. Cuesta unos {precio:.2f} $ ({int(-(-segundos // 1))} s de vídeo en {resolucion}) y lo "
                    "cobra kie.ai en su cuenta. Díselo y pregúntale si lo quiere; solo si dice que sí, vuelve a llamar "
                    "con confirmado=true. Tardará unos minutos.")
        self.avatar_pendiente = None
        threading.Thread(target=self._hacer_avatar, args=(self.carpeta / fotos[-1]["nombre"], Path(audio), resolucion),
                         daemon=True, name="avatar").start()
        return ("Haciendo su avatar por detrás: tardará unos minutos y saldrá en el recuadro de resultados y en el "
                "Visualizador. Mientras, puede seguir usando Nexo.")

    def _hacer_avatar(self, foto: Path, audio: Path, resolucion: str) -> None:
        nombre = f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}.mp4"
        titulo = self._aviso("avatar_titulo")
        try:
            self.avatar.crear(foto, audio, self.carpeta / nombre, resolucion)
            r = {"momento": time.time(), "pregunta": titulo, "texto": self._aviso("avatar_listo"), "subidas": [],
                 "adjuntos": [{"tipo": "video", "nombre": nombre, "titulo": titulo}], "ia": "kie.ai · InfiniteTalk"}
        except Exception as e:  # noqa: BLE001
            (self.carpeta / nombre).unlink(missing_ok=True)
            r = {"momento": time.time(), "pregunta": titulo, "texto": self._aviso("avatar_fallo").format(e=str(e)[:160]),
                 "subidas": [], "adjuntos": [], "ia": "kie.ai"}
        with self.cerrojo:
            self.resultados = (self.resultados + [r])[-MAX_RESULTADOS:]
            self._escribir()
        if r["adjuntos"]:
            from . import visor
            visor.enviar(self.carpeta / nombre, titulo)

    def _escribir(self) -> None:
        try:
            self.fichero.write_text(json.dumps(self.resultados, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def _mirar(self, archivos: list, pregunta: str) -> str:
        partes = []
        archivos = [x for x in archivos if x["tipo"] in ("imagen", "pdf")]
        for x in archivos[-6:]:
            datos = (self.carpeta / x["nombre"]).read_bytes()
            tipo = "application/pdf" if x["tipo"] == "pdf" else "image/jpeg"
            partes.append({"inline_data": {"mime_type": tipo, "data": base64.b64encode(datos).decode()}})
        partes.append({"text": f"Contesta en {manos.IDIOMAS[self.idioma]}: {pregunta}"})
        return self._gemini(partes)

    def _aviso(self, clave: str) -> str:
        return AVISOS.get(self.idioma, AVISOS["en"])[clave]

    def subir(self, datos: bytes, nombre_original: str = "") -> dict:
        """Guarda una foto (pasada a JPEG), un PDF o un audio (pasado a mp3) subido desde el móvil; queda para la
        próxima petición."""
        if not datos or len(datos) > MAX_SUBIDA:
            return {"error": self._aviso("grande")}
        titulo = Path(nombre_original or "archivo").name[:80]
        if datos[:4] == b"%PDF":
            a = self._guardar(datos, "pdf", "pdf", titulo)
        elif avatar_mod.es_audio(datos):
            a = self._guardar(None, "mp3", "audio", titulo)
            try:
                self.avatar.a_mp3(datos, self.carpeta / a["nombre"])
            except Exception:  # noqa: BLE001
                self.adjuntos.remove(a)
                return {"error": self._aviso("audio_malo")}
        else:
            import io
            from PIL import Image, ImageOps
            try:
                img = ImageOps.exif_transpose(Image.open(io.BytesIO(datos))).convert("RGB")
            except Exception:  # noqa: BLE001
                return {"error": self._aviso("tipo")}
            img.thumbnail((2048, 2048))
            b = io.BytesIO()
            img.save(b, "JPEG", quality=88)
            a = self._guardar(b.getvalue(), "jpg", "imagen", titulo)
        self.adjuntos.remove(a)  # no es un resultado: es algo subido
        if a["tipo"] != "audio":
            from . import visor
            visor.enviar(self.carpeta / a["nombre"], visor.titulo("subida", a.get("titulo", "")))
        a["subida"] = True
        self.subidas.append(a)
        return a

    def quitar(self, nombre: str) -> bool:
        antes = len(self.subidas)
        self.subidas = [x for x in self.subidas if x["nombre"] != nombre]
        if len(self.subidas) < antes and nombre_seguro(nombre):
            (self.carpeta / nombre).unlink(missing_ok=True)
            return True
        return False

    def _ultimo_adjunto(self) -> dict | None:
        for r in reversed(self.resultados):
            if r.get("adjuntos"):
                return r["adjuntos"][-1]
        return None

    def mandar_whatsapp(self, nombre: str) -> dict:
        """El botón «Mandar al WhatsApp» de cada resultado."""
        if not self.whatsapp:
            return {"error": self._aviso("sin_whatsapp")}
        if not nombre_seguro(nombre) or not (self.carpeta / nombre).exists():
            return {"error": "no existe"}
        titulo = next((x["titulo"] for r in self.resultados for x in r.get("adjuntos", []) if x["nombre"] == nombre), "")
        return self.whatsapp.enviar_archivo(str(self.carpeta / nombre), pie=titulo if nombre.endswith(".pdf") else "")

    # ----- lo que llama el móvil -----
    def atender_sincrono(self, texto: str) -> dict:
        self.adjuntos, self.ultimo_proveedor = [], ""
        self.turno += 1
        subidas, self.subidas = self.subidas, []
        if subidas:
            self.ultimas_subidas = subidas
            nombres = {"imagen": "foto", "pdf": "PDF", "audio": "grabación de su voz"}
            lista = ", ".join(f"{nombres.get(x['tipo'], 'archivo')} «{x['titulo']}»" for x in subidas)
            respuesta = super().atender_sincrono(f"[He subido: {lista}] {texto}")
        else:
            respuesta = super().atender_sincrono(texto)
        r = {"momento": time.time(), "pregunta": texto, "texto": respuesta, "adjuntos": list(self.adjuntos),
             "subidas": subidas, "ia": self.ultimo_proveedor}
        with self.cerrojo:
            self.resultados = (self.resultados + [r])[-MAX_RESULTADOS:]
            self._escribir()
        from . import visor
        for x in r["adjuntos"]:  # lo que crea la IA (imágenes, PDF) sale también en el Visualizador
            visor.enviar(self.carpeta / x["nombre"], x.get("titulo") or "")
        return r

    def historial(self) -> dict:
        return {"resultados": self.resultados[-30:][::-1], "uso": self.uso.resumen(), "subidas": list(self.subidas)}
