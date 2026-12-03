"""Asistente automático del «Servicio técnico» (pestaña Servicios): el cliente le escribe y le contesta al momento,
paso a paso, hasta arreglar el fallo.

- La conversación se queda en el PC del cliente (datos/servicio_tecnico.json). Al dueño solo le llega un **reporte**
  por caso: tema, tipo (pregunta, queja, fallo), si se resolvió y una línea de resumen sin datos personales.
- Corre con el propio Claude Code del cliente (como el resto del programa) y **sin herramientas**: solo escribe texto,
  no puede tocar nada del ordenador.
- Sus instrucciones son el manual docs/asistente/guia.md (cómo funciona todo el programa y cómo arreglar cada fallo).
- Con cada mensaje le llega un diagnóstico del programa (versión, licencia, móvil, Claude, micrófono, últimos errores
  del registro), sin rutas ni el nombre del usuario. El cliente no lo ve.
"""
import json
import logging
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import cerebro, config, soporte as soporte_mod
from .version import VERSION

GUIA = config.CARPETA / "docs" / "asistente" / "guia.md"
MAX_DIA = 40           # respuestas al día como mucho (es el uso de Claude del propio cliente)
HISTORIA = 20          # mensajes de la conversación que se le pasan
GUARDAR = 300          # mensajes que se guardan en el PC
MAX_TEXTO = 2000
SEGUNDOS = 120
TEMAS = ("voz", "vscode", "claude", "movil", "pantalla", "tele", "arranque", "instalacion", "servicios",
         "licencia_pago", "whatsapp_gmail", "ia", "otro")
TIPOS = ("pregunta", "queja", "fallo", "otro")
SIN_CLAUDE = {  # si Claude no contesta (sin sesión, sin uso o sin internet), el cliente no se queda sin respuesta
    "es": "Ahora mismo no puedo contestarte porque Claude no responde. Comprueba que Claude Code tiene la sesión iniciada "
          "y que te queda uso, y vuelve a escribirme en un rato.",
    "en": "I can't reply right now because Claude isn't responding. Check that Claude Code is signed in and that you "
          "have usage left, then write to me again in a little while.",
    "pt": "Não consigo responder agora porque o Claude não está respondendo. Verifique se o Claude Code está com a "
          "sessão iniciada e se ainda tem uso disponível, e escreva de novo daqui a pouco.",
}
QUIEN = {"cliente": "Cliente", "bot": "Asistente"}


def _microfono() -> str:
    try:
        import sounddevice as sd
        d = sd.query_devices(kind="input")
        return str(d.get("name") or "sí")[:80]
    except Exception:  # noqa: BLE001 (sin micrófono, PortAudio o la librería: para el diagnóstico es lo mismo)
        return "ninguno"


def _vscode_abierto() -> str:
    try:
        import psutil
        return "sí" if any((p.info.get("name") or "").lower() == "code.exe" for p in psutil.process_iter(["name"])) else "no"
    except Exception:  # noqa: BLE001
        return "no se sabe"


def _claude(cfg: dict) -> str:
    e = cerebro.ejecutable(cfg)[0]
    return "encontrado" if (os.path.isfile(e) or shutil.which(e)) else "no encontrado"


def ultimos_errores(registro: Path, cuantos: int = 40) -> list:
    try:
        with open(registro, encoding="utf-8", errors="replace") as f:
            lineas = f.readlines()[-1500:]
    except OSError:
        return []
    claves = ("ERROR", "WARNING", "Traceback", "Error", "Exception")
    malas = [ln.rstrip()[:300] for ln in lineas if any(c in ln for c in claves)]
    return [soporte_mod.limpiar(ln) for ln in malas[-cuantos:]]


def diagnostico(cfg: dict, el_soporte, registro: Path | None = None) -> str:
    movil = cfg.get("movil") or {}
    errores = ultimos_errores(registro or config.CARPETA / "nexo.log")
    filas = [
        f"Versión: {VERSION}",
        f"Sistema: {soporte_mod.sistema()}",
        f"Idioma del programa: {cfg.get('idioma') or '?'}",
        f"Licencia: {el_soporte.licencia() if el_soporte else 'sin_comprobar'}",
        f"Plan Pro activado en este PC: {'sí' if cfg.get('licencia') else 'no'}",
        f"Móvil: {'configurado' if movil.get('activo') and (movil.get('vps') or movil.get('dominio')) else 'no configurado'}",
        f"Claude Code: {_claude(cfg)}",
        f"VS Code abierto: {_vscode_abierto()}",
        f"Micrófono: {_microfono()}",
        f"Palabra para llamarlo: {cfg.get('palabra') or 'nexo'} · tecla: {cfg.get('tecla_hablar') or 'ctrl+f12'}",
        "Últimos errores del registro:" if errores else "Últimos errores del registro: ninguno",
        *errores,
    ]
    return "\n".join(filas)


def orden(cfg: dict) -> list:
    return cerebro.ejecutable(cfg) + [
        "-p",
        "--model", (cfg.get("claude") or {}).get("modelo") or "sonnet",
        "--output-format", "json",
        "--tools", "",                       # sin herramientas: solo contesta con texto
        "--system-prompt-file", str(GUIA),
        "--no-session-persistence",
        "--disable-slash-commands",
        "--strict-mcp-config",
        "--settings", json.dumps({"disableAllHooks": True}),
    ]


def peticion(mensajes: list, diag: str) -> str:
    conversacion = "\n\n".join(f"{QUIEN.get(m.get('de'), 'Cliente')}: {m.get('texto', '')}" for m in mensajes[-HISTORIA:])
    return (f"Diagnóstico (lo manda el programa; el cliente no lo ve):\n{diag}\n\n"
            f"Conversación del servicio técnico (lo último es lo que acaba de escribir el cliente):\n\n{conversacion}\n\n"
            "Contesta solo con el objeto JSON que pide el manual.")


def _sin_marcas(texto: str) -> str:
    """El chat enseña texto tal cual: fuera las negritas de markdown (**así**) y los títulos (#)."""
    return re.sub(r"^#{1,6}\s+", "", texto.replace("**", "").replace("__", ""), flags=re.M).strip()


def leer_respuesta(texto: str) -> dict | None:
    """El JSON del manual: respuesta para el cliente + clasificación del caso. Si no viene JSON, todo es respuesta."""
    texto = (texto or "").strip()
    if not texto:
        return None
    d = None
    a, b = texto.find("{"), texto.rfind("}")
    if a != -1 and b > a:
        try:
            d = json.loads(texto[a:b + 1])
        except ValueError:
            d = None
    if not isinstance(d, dict) or not str(d.get("respuesta") or "").strip():
        return {"respuesta": _sin_marcas(texto)[:4000], "tema": "otro", "tipo": "otro", "resuelto": False,
                "resumen": "Caso sin clasificar", "nuevo_caso": False}
    return {"respuesta": _sin_marcas(str(d["respuesta"]))[:4000],
            "tema": d.get("tema") if d.get("tema") in TEMAS else "otro",
            "tipo": d.get("tipo") if d.get("tipo") in TIPOS else "otro",
            "resuelto": d.get("resuelto") is True,
            "resumen": " ".join(str(d.get("resumen") or "Caso sin resumen").split())[:300],
            "nuevo_caso": d.get("nuevo_caso") is True}


def preguntar(cfg: dict, texto: str, ejecutar=subprocess.run) -> dict | None:
    try:
        r = ejecutar(orden(cfg), input=texto.encode("utf-8"), capture_output=True, timeout=SEGUNDOS,
                     env=cerebro.entorno(), cwd=str(config.DATOS),
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        logging.warning("Asistente del servicio técnico: Claude no ha contestado (%s)", type(e).__name__)
        return None
    try:
        d = json.loads((r.stdout or b"").decode("utf-8", errors="replace").strip().splitlines()[-1])
    except (ValueError, IndexError):
        logging.warning("Asistente del servicio técnico: respuesta de Claude no válida (código %s)", r.returncode)
        return None
    if d.get("is_error"):
        logging.warning("Asistente del servicio técnico: Claude ha dado error")
        return None
    return leer_respuesta(str(d.get("result") or ""))


class Asistente:
    def __init__(self, cfg: dict, el_soporte, carpeta: Path | None = None, ejecutar=subprocess.run, reloj=time.time,
                 diagnosticar=None):
        self.cfg, self.soporte, self.ejecutar, self.reloj = cfg, el_soporte, ejecutar, reloj
        self.fichero = Path(carpeta or config.DATOS) / "servicio_tecnico.json"
        self.diagnosticar = diagnosticar or (lambda: diagnostico(cfg, el_soporte))
        self.cerrojo, self.escribiendo = threading.Lock(), threading.Lock()
        self.pensando = False
        self.dia, self.hoy = "", 0
        self.estado = self._leer()

    def _leer(self) -> dict:
        try:
            d = json.loads(self.fichero.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("mensajes"), list):
                return {"caso": int(d.get("caso") or 0), "mensajes": d["mensajes"]}
        except (OSError, ValueError, TypeError):
            pass
        return {"caso": 0, "mensajes": []}

    def _guardar(self) -> None:
        self.estado["mensajes"] = self.estado["mensajes"][-GUARDAR:]
        self.fichero.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.fichero.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.estado, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.fichero)

    def _anadir(self, de: str, texto: str) -> None:
        with self.escribiendo:
            self.estado["mensajes"].append({"de": de, "texto": texto, "momento": self.reloj()})
            self._guardar()

    def mensajes(self) -> list:
        return [dict(m) for m in self.estado["mensajes"]]

    def escribir(self, texto: str) -> None:
        texto = str(texto or "").replace("\x00", "").strip()[:MAX_TEXTO]
        if not texto:
            raise ValueError("Mensaje vacío")
        self._anadir("cliente", texto)

    def contestar(self) -> str | None:
        """Contesta al último mensaje del cliente y manda el reporte del caso al dueño. Se llama en otro hilo."""
        with self.cerrojo:  # uno cada vez: si el cliente manda dos seguidos, el segundo ve la respuesta al primero
            self.pensando = True
            try:
                mensajes = self.mensajes()
                ahora = self.reloj()
                dia = time.strftime("%Y-%m-%d", time.localtime(ahora))
                if dia != self.dia:
                    self.dia, self.hoy = dia, 0
                if not mensajes or mensajes[-1].get("de") != "cliente" or self.hoy >= MAX_DIA:
                    return None
                r = preguntar(self.cfg, peticion(mensajes, self.diagnosticar()), self.ejecutar)
                if not r:
                    self._anadir("bot", SIN_CLAUDE.get(self.cfg.get("idioma"), SIN_CLAUDE["en"]))
                    return None
                self.hoy += 1
                if r["nuevo_caso"] or not self.estado["caso"]:
                    self.estado["caso"] += 1
                self._anadir("bot", r["respuesta"])
                if self.soporte:
                    self.soporte.reportar({"caso": self.estado["caso"], "tema": r["tema"], "tipo": r["tipo"],
                                           "resuelto": r["resuelto"], "resumen": r["resumen"]})
                return r["respuesta"]
            finally:
                self.pensando = False
