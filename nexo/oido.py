"""Oídos de Nexo.

- El micrófono se trocea en frases por volumen (con 0,3 s de margen antes y fin tras 0,8 s de silencio).
- Todo en el idioma elegido al instalar (cfg["idioma"]: es, en o pt): Whisper, el modelo de Vosk y la pista.
- Modo escucha: Vosk (modelo pequeño del idioma, gramática cerrada) mira si la frase lleva «Nexo»; solo entonces
  Whisper la transcribe entera y se comprueba otra vez que empieza por «Nexo» (el modelo pequeño de Vosk se
  confunde con palabras parecidas: Whisper confirma).
- Tecla o botón: la siguiente frase se transcribe sin exigir la palabra.
"""
import json
import queue
import re
import threading
import time
from pathlib import Path
from typing import Callable

import numpy as np
import sounddevice as sd

from . import config

MUESTRAS = 16000
BLOQUE = 1600                # 0,1 s
MARGEN_ANTES = 3             # bloques (0,3 s)
SILENCIO_FIN = 6             # bloques (0,6 s)
MAX_FRASE = 150              # bloques (15 s)
SEGUNDOS_ESPERA_ORDEN = 6    # tras «Nexo» a secas, la siguiente frase vale sin repetir la palabra
CONFIANZA_VOSK = 0.8
INICIO_MAX = 1.2             # segundos: «Nexo» tiene que estar al principio de la frase

_VARIANTES = r"(?:nexo|nexus|nekso|nexso|nexos)"
_PALABRA = re.compile(r"^[\s¡¿\"'«,.]*" + _VARIANTES + r"\b[\s,.!;:]*(.*)$", re.I | re.S)
# Nombres que se suelen decir: ayudan a Whisper a escribirlos bien
PISTAS = {"es": "Nexo, abre VS Code, WhatsApp.", "en": "Nexo, open VS Code, WhatsApp.", "pt": "Nexo, abra o VS Code, WhatsApp."}
# Lo que Whisper «oye» en silencio o ruido
_ALUCINACIONES = ("gracias", "gracias por ver", "gracias por ver el video", "suscríbete", "amara.org", "subtítulos",
                  "thank you", "thanks for watching", "thank you for watching", "subscribe",
                  "obrigado", "obrigada", "obrigado por assistir", "inscreva-se", "legendas")
# Vosk solo conoce palabras de su diccionario: en inglés «Nexo» se oye como «nexus»; en español y portugués existe tal cual
_VOSK = {"es": ("vosk-model-small-es-0.42", "nexo", ["anexo", "texto", "sexo", "eso", "nexos"]),
         "en": ("vosk-model-small-en-us-0.15", "nexus", ["next", "text", "sex", "necks"]),
         "pt": ("vosk-model-small-pt-0.3", "nexo", ["anexo", "texto", "sexo", "isso"])}


def _idioma(cfg: dict) -> str:
    return cfg.get("idioma") if cfg.get("idioma") in _VOSK else "en"


def modelo_vosk(cfg: dict) -> Path:
    if cfg.get("modelo_vosk"):
        return Path(cfg["modelo_vosk"])
    return config.CARPETA / "modelos" / _VOSK[_idioma(cfg)][0]


def palabra_vosk(idioma: str) -> str:
    return _VOSK.get(idioma, _VOSK["en"])[1]


def competidoras(idioma: str) -> list:
    _, palabra, otras = _VOSK.get(idioma, _VOSK["en"])
    return [palabra, *[o for o in otras if o != palabra], "[unk]"]
_NO_MICROS = ("steam", "mapper", "mapeador", "assignador", "primary sound capture", "captura de som primário",
              "controlador primario de captura", "stereo mix", "mixagem estéreo", "mezcla estéreo")


def _clave_groq() -> str | None:
    try:
        from . import secreto
        for linea in secreto.leer_texto(Path.home() / ".jarvis" / "apis.env").splitlines():
            if linea.startswith("GROQ_API_KEY"):
                return linea.split("=", 1)[1].strip() or None
    except OSError:
        return None
    return None


def _groq(audio: np.ndarray, idioma: str, clave: str) -> str:
    """Whisper large-v3-turbo de Groq (gratis: 20 peticiones/min, 8 h de audio al día)."""
    import io
    import urllib.request
    import uuid
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(MUESTRAS)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    limite = uuid.uuid4().hex
    campos = {"model": "whisper-large-v3-turbo", "language": idioma, "response_format": "json", "temperature": "0"}
    fin = chr(13) + chr(10)  # salto de línea del formulario (CRLF)
    cuerpo = b"".join(f"--{limite}{fin}Content-Disposition: form-data; name=\"{k}\"{fin}{fin}{v}{fin}".encode()
                      for k, v in campos.items())
    cuerpo += (f"--{limite}{fin}Content-Disposition: form-data; name=\"file\"; filename=\"voz.wav\"{fin}"
               f"Content-Type: audio/wav{fin}{fin}").encode() + b.getvalue() + f"{fin}--{limite}--{fin}".encode()
    pet = urllib.request.Request("https://api.groq.com/openai/v1/audio/transcriptions", data=cuerpo, method="POST",
                                 headers={"Authorization": f"Bearer {clave}", "User-Agent": "Mozilla/5.0 nexo-control",
                                          "Content-Type": f"multipart/form-data; boundary={limite}"})
    with urllib.request.urlopen(pet, timeout=20) as r:
        return json.loads(r.read().decode("utf-8")).get("text", "").strip()


def quitar_palabra(texto: str, palabra: str = "nexo") -> str | None:
    m = _PALABRA.match(texto or "")
    return m.group(1).strip() if m else None


def es_orden(texto: str) -> bool:
    limpio = re.sub(r"[^\wáéíóúüñ. ]+", " ", (texto or "").lower()).strip(" .")
    if len(re.sub(r"\W+", "", limpio)) < 2:
        return False
    return not any(limpio == a or a in limpio and "." in a for a in _ALUCINACIONES) and \
        not limpio.startswith("subtítulos")


def elegir_microfono() -> int | None:
    """Primer micrófono activo según WASAPI (las otras APIs listan también conectores vacíos y Bluetooth viejos)."""
    try:
        apis = sd.query_hostapis()
        dispositivos = sd.query_devices()
    except Exception:  # noqa: BLE001 - sin PortAudio o sin dispositivos
        return None
    wasapi = next((i for i, a in enumerate(apis) if "WASAPI" in a["name"]), None)
    for i, d in enumerate(dispositivos):
        if d.get("hostapi") == wasapi and d.get("max_input_channels", 0) > 0                 and not any(x in d["name"].lower() for x in _NO_MICROS):
            return i
    return None


def hay_microfono() -> bool:
    return elegir_microfono() is not None


class Oido:
    def __init__(self, cfg: dict, al_oir: Callable[[str], None], al_estado: Callable[[str], None] | None = None):
        self.cfg = cfg
        self.al_oir = al_oir
        self.al_estado = al_estado or (lambda e: None)
        self.whisper = None
        self.vosk = None
        self.escucha = False          # modo escucha con la palabra
        self._espera_hasta = 0.0      # hasta cuándo la próxima frase vale sin decir «Nexo» (tecla, botón o «Nexo» a secas)
        self._cola: queue.Queue = queue.Queue()
        self._flujo = None
        self._hilo = None

    # --- modelos -------------------------------------------------------------------------------------
    def cargar_modelos(self) -> None:
        from faster_whisper import WhisperModel
        from vosk import Model, SetLogLevel
        SetLogLevel(-1)
        if self.whisper is None:
            self.whisper = WhisperModel(self.cfg["modelo_whisper"], device="cpu", compute_type="int8")
        if self.vosk is None:
            self.vosk = Model(str(modelo_vosk(self.cfg)))

    def transcribir(self, audio: np.ndarray) -> str:
        # Opcional (cfg «transcripcion»: «groq»): Whisper grande en la nube de Groq, gratis y más preciso. El audio sale
        # del PC; si falla o no hay clave, se usa el Whisper local de siempre.
        if self.cfg.get("transcripcion") == "groq":
            clave = _clave_groq()
            if clave:
                try:
                    return _groq(audio, _idioma(self.cfg), clave)
                except Exception:  # noqa: BLE001 - sin internet o sin cupo: en local
                    pass
        segmentos, _ = self.whisper.transcribe(
            audio.astype(np.float32), language=_idioma(self.cfg), beam_size=int(self.cfg.get("beam_whisper", 1)), initial_prompt=PISTAS[_idioma(self.cfg)],
            condition_on_previous_text=False, vad_filter=True)  # sin voz no se inventa frases
        return " ".join(s.text.strip() for s in segmentos).strip()

    def oye_palabra(self, audio: np.ndarray) -> bool:
        from vosk import KaldiRecognizer
        idioma = _idioma(self.cfg)
        rec = KaldiRecognizer(self.vosk, MUESTRAS, json.dumps(competidoras(idioma), ensure_ascii=False))
        rec.SetWords(True)
        pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes()
        resultados = []
        for i in range(0, len(pcm), 8000):
            if rec.AcceptWaveform(pcm[i:i + 8000]):
                resultados.append(json.loads(rec.Result()))
        resultados.append(json.loads(rec.FinalResult()))
        # La palabra tiene que sonar al principio de la frase (con el margen de antes incluido)
        return any(w.get("word") == palabra_vosk(idioma) and w.get("conf", 0) >= CONFIANZA_VOSK and w.get("start", 99) <= INICIO_MAX
                   for r in resultados for w in r.get("result", []))

    # --- una frase -----------------------------------------------------------------------------------
    def procesar_frase(self, audio: np.ndarray, exigir_palabra: bool) -> None:
        texto = self.transcribir(audio)
        if exigir_palabra:
            resto = quitar_palabra(texto, self.cfg["palabra"])
            if resto is None:
                # Whisper «base» a veces no escribe «Nexo»: vale si Vosk lo oyó al principio
                if not self.oye_palabra(audio):
                    return
                resto = texto.strip()
                if not es_orden(resto):
                    resto = ""
            if resto == "":
                self._espera_hasta = time.monotonic() + SEGUNDOS_ESPERA_ORDEN
                self.al_estado("escuchando")
                return
            texto = resto
        if es_orden(texto):
            self.al_oir(texto)
        else:
            self.al_estado("reposo")

    def esperando(self) -> bool:
        return time.monotonic() < self._espera_hasta

    def callar(self, activo: bool) -> None:
        """Mientras Nexo habla (y un momento después) lo que entra por el micrófono es su propia voz: se ignora."""
        self._callado = activo
        if not activo:
            self._callado_hasta = time.monotonic() + 0.8

    def _frase_lista(self, audio: np.ndarray) -> None:
        if getattr(self, "_callado", False) or time.monotonic() < getattr(self, "_callado_hasta", 0.0):
            return
        if self.esperando():
            self._espera_hasta = 0.0
            self.procesar_frase(audio, exigir_palabra=False)
        elif self.escucha and self.oye_palabra(audio):
            self.procesar_frase(audio, exigir_palabra=True)

    # --- micrófono en directo ------------------------------------------------------------------------
    def pulsar(self) -> None:
        """Tecla o botón: lo que se diga en los próximos 6 s es una orden."""
        self._espera_hasta = time.monotonic() + SEGUNDOS_ESPERA_ORDEN
        self.al_estado("escuchando")

    def modo_escucha(self, activo: bool) -> None:
        self.escucha = activo

    def arrancar(self) -> bool:
        dispositivo = elegir_microfono()
        if dispositivo is None:
            return False
        self.cargar_modelos()
        self._flujo = sd.InputStream(samplerate=MUESTRAS, channels=1, blocksize=BLOQUE, dtype="float32",
                                     device=dispositivo, extra_settings=sd.WasapiSettings(auto_convert=True),
                                     callback=lambda d, *_: self._cola.put(d[:, 0].copy()))
        self._flujo.start()
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()
        return True

    def _bucle(self) -> None:
        ruido = 0.005
        previos: list = []
        frase: list = []
        silencio = 0
        while True:
            bloque = self._cola.get()
            nivel = float(np.sqrt(np.mean(bloque ** 2)))
            umbral = max(0.01, ruido * 3)
            if not frase:
                ruido = 0.95 * ruido + 0.05 * min(nivel, 0.05)
                previos = (previos + [bloque])[-MARGEN_ANTES:]
                if self._espera_hasta and not self.esperando():
                    self._espera_hasta = 0.0
                    self.al_estado("reposo")  # pulsó y no dijo nada
                if nivel > umbral and (self.escucha or self.esperando()):
                    frase = previos + [bloque]
                    silencio = 0
                continue
            frase.append(bloque)
            silencio = silencio + 1 if nivel <= umbral else 0
            if silencio >= SILENCIO_FIN or len(frase) >= MAX_FRASE:
                audio = np.concatenate(frase)
                frase, previos = [], []
                try:
                    self._frase_lista(audio)
                except Exception:  # noqa: BLE001 - un fallo en una frase no debe dejar a Nexo sordo
                    self.al_estado("reposo")
