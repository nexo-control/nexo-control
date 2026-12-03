"""Paso 4 del instalador: Claude, el cerebro de Nexo.

1. Pone la extensión de Claude en VS Code si no está (code --install-extension). Si no se puede, abre su página.
2. Mira la cuenta con `claude auth status` (solo si hay sesión y el plan: el correo y la organización no salen de aquí).
3. Sin sesión, lanza `claude auth login --claudeai`, que abre sola la página de Claude para entrar o crear la cuenta
   (punto 13 del pedido), y la página del instalador va preguntando hasta que el cliente ha entrado.
Nexo funciona con la suscripción de Claude (Pro o superior), no con la API de pago.
"""
import glob
import json
import shutil
import subprocess
import threading
import webbrowser
from pathlib import Path

import copia

EXTENSION = "anthropic.claude-code"
PAGINA_EXTENSION = "https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code"
PAGINA_PLANES = "https://claude.ai/upgrade"
PLANES_DE_PAGO = {"pro", "max", "team", "enterprise"}
SIN_VENTANA = 0x08000000


def claude_exe() -> str | None:
    """El claude.exe que trae la extensión de VS Code (la más nueva) o el que haya instalado aparte."""
    patron = str(Path.home() / ".vscode" / "extensions" / "anthropic.claude-code-*" / "resources" / "native-binary" / "claude.exe")
    hallados = sorted(glob.glob(patron))
    if hallados:
        return hallados[-1]
    local = Path.home() / ".local" / "bin" / "claude.exe"
    return str(local) if local.is_file() else shutil.which("claude")


def _ejecutar(orden, **kw):
    return subprocess.run(orden, capture_output=True, text=True, timeout=300, creationflags=SIN_VENTANA, **kw)


def _lanzar(orden):
    # Sin ventana negra: el propio claude abre el navegador con la página de Claude
    subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=SIN_VENTANA, close_fds=True)


class PasoClaude:
    def __init__(self, ejecutar=_ejecutar, lanzar=_lanzar, abrir=webbrowser.open, claude_exe=claude_exe,
                 code_cli=copia._code_cli):
        self._ejecutar, self._lanzar, self._abrir = ejecutar, lanzar, abrir
        self._claude_exe, self._code_cli = claude_exe, code_cli
        self._extension, self._sesion, self._plan, self._entrando = "pendiente", False, None, False
        self._empezado = False
        self._candado = threading.Lock()

    def estado(self) -> dict:
        with self._candado:
            de_pago = (self._plan or "").lower() in PLANES_DE_PAGO
            return {"extension": self._extension, "sesion": self._sesion, "plan": self._plan, "de_pago": de_pago,
                    "entrando": self._entrando, "listo": self._extension == "hecho" and self._sesion and de_pago}

    def _poner(self, **cambios):
        with self._candado:
            for k, v in cambios.items():
                setattr(self, f"_{k}", v)

    def instalar_extension(self) -> None:
        if self._claude_exe():
            self._poner(extension="hecho")
            return
        self._poner(extension="instalando")
        cli, bien = self._code_cli(), False
        if cli:
            try:
                bien = self._ejecutar([cli, "--install-extension", EXTENSION]).returncode == 0 and bool(self._claude_exe())
            except (OSError, subprocess.SubprocessError):
                bien = False
        if bien:
            self._poner(extension="hecho")
        else:
            self._abrir(PAGINA_EXTENSION)
            self._poner(extension="pagina")

    def comprobar(self) -> dict:
        exe = self._claude_exe()
        if exe:
            try:
                r = self._ejecutar([exe, "auth", "status", "--json"])
                d = json.loads(r.stdout or "{}")
                sesion = bool(d.get("loggedIn"))
                self._poner(sesion=sesion, plan=d.get("subscriptionType") if sesion else None,
                            entrando=self._entrando and not sesion)
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
            if self._extension != "hecho":
                self._poner(extension="hecho")  # la ha puesto el cliente desde la página
        return self.estado()

    def entrar(self, otra_vez: bool = False) -> None:
        """Abre la página de Claude para entrar o crear la cuenta (una vez; otra vez solo si el cliente lo pide)."""
        exe = self._claude_exe()
        if not exe or (self._entrando and not otra_vez):
            return
        self._lanzar([exe, "auth", "login", "--claudeai"])
        self._poner(entrando=True)

    def mejorar_plan(self) -> None:
        self._abrir(PAGINA_PLANES)

    def hacer(self) -> None:
        self.instalar_extension()
        self.comprobar()
        if not self._sesion:
            self.entrar()

    def empezar(self) -> None:
        with self._candado:
            if self._empezado:
                return
            self._empezado = True
        threading.Thread(target=self.hacer, daemon=True).start()
