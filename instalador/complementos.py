"""Paso 9 del instalador: las herramientas de Claude del dueño (complementos y servidores MCP), puestas al cliente con su
propio Claude Code (`claude plugin install`, `claude mcp add`). Todo, menos lo de inversores y lo que va con cuentas del
dueño (por ejemplo su Postiz). Lo que el cliente ya tenga se queda como está.
"""
import subprocess
import threading
import time

import cuenta

SIN_VENTANA = 0x08000000
TIEMPO = 300

# id, tipo, órdenes de `claude` (en orden), para qué sirve (es, en, pt)
CATALOGO = (
    ("superpowers", "plugin", [["plugin", "install", "superpowers@anthropic-plugin-directory", "--scope", "user"]],
     ("Método de trabajo: planea, prueba y revisa antes de dar algo por hecho",
      "Working method: plans, tests and reviews before calling anything done",
      "Método de trabalho: planeja, testa e revisa antes de dar algo por pronto")),
    ("claude-seo", "plugin", [["plugin", "marketplace", "add", "AgriciDaniel/claude-seo"],
                              ["plugin", "install", "claude-seo@agricidaniel-claude-seo", "--scope", "user"]],
     ("Experto en SEO: auditorías, Google, mapas y búsquedas con IA", "SEO expert: audits, Google, maps and AI search",
      "Especialista em SEO: auditorias, Google, mapas e buscas com IA")),
    ("egm", "plugin", [["plugin", "marketplace", "add", "google/elephant-goldfish-model"],
                       ["plugin", "install", "egm@egm", "--scope", "user"]],
     ("Revisores que leen tus documentos y te dicen qué mejorar", "Reviewers that read your documents and tell you what to improve",
      "Revisores que leem seus documentos e dizem o que melhorar")),
    ("legal", "plugin", [["plugin", "install", "legal@anthropic-plugin-directory", "--scope", "user"]],
     ("Revisa contratos, acuerdos de confidencialidad y riesgos legales", "Reviews contracts, NDAs and legal risks",
      "Revisa contratos, acordos de confidencialidade e riscos legais")),
    ("litigation-legal", "plugin", [["plugin", "install", "litigation-legal@anthropic-plugin-directory", "--scope", "user"]],
     ("Ayuda con pleitos: plazos, cronologías y escritos", "Helps with lawsuits: deadlines, timelines and filings",
      "Ajuda com processos: prazos, cronologias e petições")),
    ("search-console", "mcp", [["mcp", "add", "--scope", "user", "search-console", "--", "cmd", "/c", "npx", "-y",
                                "search-console-mcp@2.1.4"]],
     ("Mira cómo sale tu web en Google y Bing", "Checks how your website shows up on Google and Bing",
      "Vê como seu site aparece no Google e no Bing")),
    ("playwright", "mcp", [["mcp", "add", "--scope", "user", "playwright", "--", "cmd", "/c", "npx", "-y",
                            "@playwright/mcp@0.0.86"]],
     ("Maneja el navegador por ti: entra en webs, rellena formularios y publica en tus redes",
      "Drives the browser for you: opens websites, fills in forms and posts on your social networks",
      "Usa o navegador por você: entra em sites, preenche formulários e publica nas suas redes")),
)
YA = ("already", "ya está", "exists")


def catalogo(idioma: str) -> list:
    n = {"es": 0, "en": 1, "pt": 2}.get(idioma, 1)
    return [{"id": i, "tipo": tipo, "para": para[n]} for i, tipo, _, para in CATALOGO]


def _ejecutar(orden: list) -> tuple:
    r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIEMPO, stdin=subprocess.DEVNULL,
                       creationflags=SIN_VENTANA)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


class PasoHerramientas:
    def __init__(self, ejecutar=_ejecutar, claude_exe=cuenta.claude_exe, pausa=0.3):
        self._ejecutar, self._claude_exe, self._pausa = ejecutar, claude_exe, pausa
        self._estados, self._terminado, self._corriendo = {}, False, False
        self._candado = threading.Lock()

    def estado(self) -> dict:
        with self._candado:
            return {"estados": dict(self._estados), "terminado": self._terminado}

    def _poner(self, i, e):
        with self._candado:
            self._estados[i] = e

    def instalar(self, elegidas) -> None:
        lista = [c for c in CATALOGO if c[0] in set(elegidas)]
        with self._candado:
            self._estados = {c[0]: "pendiente" for c in lista}
            self._terminado = False
        try:
            exe = self._claude_exe()
            for i, _, ordenes, _ in lista:
                self._poner(i, "instalando")
                bien = bool(exe)
                for o in ordenes if exe else []:
                    try:
                        codigo, salida = self._ejecutar([exe] + o)
                    except (OSError, subprocess.SubprocessError):
                        bien = False
                        break
                    if codigo and not any(y in salida.lower() for y in YA):
                        bien = False
                        break
                self._poner(i, "hecho" if bien else "fallo")
                time.sleep(self._pausa)
        finally:
            with self._candado:
                for k, v in self._estados.items():
                    if v in ("pendiente", "instalando"):
                        self._estados[k] = "fallo"
                self._terminado = True

    def empezar(self, elegidas) -> None:
        with self._candado:
            if self._corriendo:
                return
            self._corriendo = True

        def correr():
            try:
                self.instalar(elegidas)
            finally:
                with self._candado:
                    self._corriendo = False
        threading.Thread(target=correr, daemon=True).start()
