"""Configuración de Nexo: valores por defecto mezclados con config.json."""
import copy
import json
import logging
import os
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent
DATOS = CARPETA / "datos"  # agenda.json y listas.json (del usuario: no van a git)
INICIO = Path(os.environ.get("USERPROFILE", str(Path.home())))
APPDATA = Path(os.environ.get("APPDATA", str(INICIO / "AppData" / "Roaming")))
LOCAL = Path(os.environ.get("LOCALAPPDATA", str(INICIO / "AppData" / "Local")))

VOCES = {  # voz de Nexo (edge-tts) según el idioma
    "es": "es-ES-ElviraNeural", "en": "en-US-AvaNeural", "pt": "pt-BR-FranciscaNeural",
    "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural", "it": "it-IT-ElsaNeural",
}

POR_DEFECTO = {
    "idioma": "en",            # lo elige el asistente de primera configuración
    "nombre": "",              # cómo llamar a la persona (opcional)
    "navegador": None,         # se detecta solo
    "carpetas": {},            # Escritorio, Documentos… se detectan solas (carpetas de Windows)
    "puerto": 47400,
    "bandeja": True,  # icono en los iconos ocultos; la pantalla del PC solo se abre al pulsar «Abrir Nexo»
    "vscode_escondido": True,  # al arrancar, abrir VS Code y dejarlo escondido (Nexo le escribe igual)
    "palabra": "nexo",
    "tecla_hablar": "ctrl+f12",
    "modelo_whisper": "base",
    "beam_whisper": 1,  # 5 acierta más con voz del móvil y tarda ~3 veces más
    "transcripcion": "local",   # «groq»: Whisper grande en la nube de Groq (gratis, más preciso; el audio sale del PC)
    "claude": {
        "ejecutable": "claude",
        "modelo": "sonnet",
        "esfuerzo": "low",
        "segundos_max": 120,
    },
    "vigilante_estado": "",    # fichero de temperaturas de un vigilante externo (opcional)
    "lector_url": "",          # vacío: Nexo habla con su propia voz por los altavoces
    "tele": {  # compartir la pantalla en la Android TV (depuración por red, ADB)
        "ip": None, "puerto_adb": 5555, "navegador": None, "puerto_pagina": 47402, "ip_pc": None,
        "adb": str(CARPETA / "herramientas" / "platform-tools" / "adb.exe"),
    },
    "push_llave": "~/.jarvis/push.pem",  # clave propia para firmar los avisos al móvil (se crea sola)
    "lector_silencio_movil": "",  # solo si hay un lector de pantalla externo que lea las respuestas de VS Code
    "lector_silencio": "",
    "ffmpeg": "ffmpeg",
    "voz_movil": None,          # None: la del idioma (VOCES)
    # Ciudad para el tiempo (Open-Meteo). Va en config.json.
    "ciudad": {"nombre": "", "lat": None, "lon": None},
    # Plan Pro: servidor de NexoControl donde se activa la clave de licencia (se puede cambiar en config.json)
    "pro_servidor": "https://pro.getnexocontrol.com",
    # Lo que cuesta Pro (se enseña en la pantalla de licencia; lo que se cobra lo decide el plan de PayPal)
    "pro_precio": {"alta": 20, "mes": 5, "moneda": "USD"},
    "pro_web": "https://getnexocontrol.com",
    # Estadísticas de uso anónimas, errores y reportes del asistente al servidor de NexoControl (se pueden apagar)
    "datos_anonimos": True,
    # Actualizaciones firmadas: dónde mira y la llave pública que tiene que firmarlas (herramientas/publicar_version.py)
    "actualizaciones_url": "https://getnexocontrol.com/actualizaciones/ultima.json",
    "actualizaciones_clave": "5+PtIq5Z2NoVGz/Eji9pJa7dcF2V5/XZ4Xdjhbytt9I=",
    # Móvil como micrófono a distancia. Los datos del VPS van en config.json (dependen de cada instalación).
    "movil": {
        "activo": False,
        "puerto": 47401,
        "llave_fichero": str(INICIO / ".jarvis" / "movil.env"),
        "vps": "",
        "usuario_vps": "root",
        "llave_ssh": str(INICIO / ".ssh" / "id_ed25519"),
        "dominio": "",
    },
    "umbrales": {
        "cpu_grave": 80, "cpu_aviso": 70,
        "gpu_grave": 85, "gpu_aviso": 75,
        "disco_grave": 50, "disco_aviso": 45,
        "libre_grave_pct": 10, "libre_aviso_pct": 15,
        "ram_aviso_pct": 90,
        "basura_aviso_gb": 1.0,
        "dias_encendido_aviso": 7,
        "minutos_vigilante": 3,
    },
    "intocables": [
        str(LOCAL / "BraveSoftware"),
        str(LOCAL / "Google" / "Chrome"),
        str(APPDATA / "Opera Software"),
        str(LOCAL / "Opera Software"),
        str(LOCAL / "Microsoft" / "Edge"),
        str(APPDATA / "Mozilla"),
        str(CARPETA),
        str(INICIO / ".claude"),
        str(LOCAL / "Temp" / "claude"),
    ],
}


def _mezclar(base: dict, extra: dict) -> dict:
    for clave, valor in extra.items():
        if isinstance(valor, dict) and isinstance(base.get(clave), dict):
            _mezclar(base[clave], valor)
        else:
            base[clave] = valor
    return base


IDIOMAS = ("en", "es", "pt")


def idioma_instalacion(carpeta: Path) -> str | None:
    """El idioma que eligió el cliente en el instalador (instalacion.json). Es el de partida hasta que configure Nexo."""
    try:
        i = json.loads((Path(carpeta) / "instalacion.json").read_text(encoding="utf-8")).get("idioma")
    except (OSError, ValueError, AttributeError):
        return None
    return i if i in IDIOMAS else None


def cargar(ruta: Path | None = None) -> dict:
    ruta = Path(ruta) if ruta else CARPETA / "config.json"
    cfg = copy.deepcopy(POR_DEFECTO)
    cfg["idioma"] = idioma_instalacion(ruta.parent) or cfg["idioma"]
    try:  # lo que eligió en el instalador sobre los datos anónimos (config.json manda si lo cambia después)
        cfg["datos_anonimos"] = json.loads((ruta.parent / "privacidad.json").read_text(encoding="utf-8"))["datos_anonimos"] is not False
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        return completar(cfg)  # sin config.json: valores por defecto
    try:
        datos = json.loads(texto)
        _mezclar(cfg, datos)
    except ValueError as e:
        logging.error("config.json no se puede leer (%s): se usan los valores por defecto", e)
        datos = {}
    _licencia(cfg, datos, ruta)
    return completar(cfg)


def _licencia(cfg: dict, datos: dict, ruta: Path) -> None:
    """La clave de licencia va en la caja cifrada, no en config.json (las versiones viejas la tenían ahí: se mueve)."""
    from . import secreto
    try:
        vieja = str(datos.get("licencia") or "") if isinstance(datos, dict) else ""
        if vieja:
            secreto.guardar("licencia", vieja)
            datos.pop("licencia")
            ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        cfg["licencia"] = secreto.leer("licencia") or vieja
    except (OSError, ValueError):
        logging.warning("La licencia no se ha podido leer de la caja cifrada")


def completar(cfg: dict) -> dict:
    """Lo que no esté en config.json se saca del propio ordenador: voz del idioma, carpetas y navegador."""
    cfg["voz_movil"] = cfg.get("voz_movil") or VOCES.get(cfg.get("idioma", "en"), VOCES["en"])
    try:
        from . import equipo
        if not cfg.get("carpetas"):
            cfg["carpetas"] = equipo.carpetas()
        if not cfg.get("navegador"):
            cfg["navegador"] = equipo.navegador()
    except (OSError, AttributeError, ImportError):
        pass
    return cfg
