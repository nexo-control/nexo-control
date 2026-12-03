"""El cerebro de Nexo: Claude Code con la suscripción del usuario, en un proceso que se queda abierto.

Un solo `claude -p --input-format stream-json` vive mientras Nexo esté encendido: cada pregunta es una línea por la
entrada y la respuesta es la línea `result`. Así no se paga el arranque (unos 6 s) en cada pregunta.
Carga todo lo instalado en Claude Code (habilidades, complementos y conectores), con permisos completos salvo lo
irreparable. Los ganchos (hooks) se desactivan para que el Lector no lea también esta conversación.
Si el proceso muere o tarda demasiado, se cierra y la siguiente pregunta lo vuelve a abrir con --resume.
"""
import asyncio
import glob
import json
import logging
import os
import shutil
import subprocess
import uuid
from pathlib import Path

from . import config

# Lo delicado (borrar, desinstalar, apagar) se confirma de palabra: está en instrucciones.md.
PROHIBIDAS = [
    "Bash(diskpart*)", "Bash(format *)", "Bash(rm -rf /*)", "Bash(rm -rf ~*)", "Bash(rm -rf C:*)",
    "Bash(bcdedit*)", "Bash(cipher /w*)", "Bash(vssadmin delete*)", "Bash(reg delete HKLM*)",
]
FRASES = {
    "cupo": "He llegado al límite de uso de Claude. Inténtalo más tarde.",
    "tiempo": "Estoy tardando demasiado. Inténtalo otra vez.",
    "otro": "Ahora mismo no puedo pensar. Inténtalo en un momento.",
}
_CUPO = ("usage limit", "hit your limit", "weekly limit", "rate limit")
LIMITE_LINEA = 64 * 1024 * 1024  # las capturas de pantalla viajan en una sola línea


def ejecutable(cfg: dict) -> list:
    e = cfg["claude"]["ejecutable"]
    if isinstance(e, list):
        return list(e)
    if os.path.isabs(e) or shutil.which(e):
        return [e]
    # El claude.exe que trae la extensión de VS Code (cambia de carpeta al actualizarse)
    patron = str(config.INICIO / ".vscode" / "extensions" / "anthropic.claude-code-*"
                 / "resources" / "native-binary" / "claude.exe")
    encontrados = sorted(glob.glob(patron))
    return [encontrados[-1]] if encontrados else [e]


def instrucciones(cfg: dict) -> Path:
    """Las instrucciones con los datos de esta instalación (plantilla instrucciones.md rellenada en datos/)."""
    from . import plantilla
    return plantilla.generar(cfg, config.CARPETA / "instrucciones.md", config.DATOS / "instrucciones.md")


def orden(cfg: dict, sesion: str | None) -> list:
    c = cfg["claude"]
    o = ejecutable(cfg) + [
        "-p",
        "--model", c["modelo"],
        "--effort", c["esfuerzo"],
        "--input-format", "stream-json",
        "--output-format", "stream-json", "--verbose",
        "--replay-user-messages",  # Claude repite cada pregunta con su id: así se sabe qué respuesta es de cuál
        "--append-system-prompt-file", str(instrucciones(cfg)),
        "--settings", json.dumps({"disableAllHooks": True}),
        "--permission-mode", "bypassPermissions",
        "--disallowedTools", ",".join(PROHIBIDAS),
    ]
    if sesion:
        o += ["--resume", sesion]
    return o


def entorno() -> dict:
    # Sin lo heredado de otra sesión de Claude Code (si Nexo se arrancó desde VS Code): si no, el cerebro se
    # marcaría como «claude-vscode» y se tomaría por otra conversación.
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    env.pop("ANTHROPIC_API_KEY", None)
    env["DISABLE_AUTOUPDATER"] = "1"
    return env


def leer_resultado(lineas: list) -> dict:
    for linea in reversed(lineas):
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if d.get("type") != "result":
            continue
        texto = (d.get("result") or "").strip()
        if d.get("is_error"):
            tipo = "cupo" if any(x in texto.lower() for x in _CUPO) else "otro"
            return {"texto": FRASES[tipo], "sesion": d.get("session_id"), "error": tipo}
        return {"texto": texto, "sesion": d.get("session_id"), "error": None}
    return {"texto": FRASES["otro"], "sesion": None, "error": "otro"}


def _mensaje(texto: str, ident: str) -> bytes:
    m = {"type": "user", "uuid": ident, "message": {"role": "user", "content": [{"type": "text", "text": texto}]}}
    return (json.dumps(m, ensure_ascii=False) + "\n").encode("utf-8")


class Cerebro:
    def __init__(self, cfg: dict, ruta_sesion: Path):
        self.cfg = cfg
        self.ruta_sesion = Path(ruta_sesion)
        self._candado = asyncio.Lock()
        self._proc = None
        try:
            self.sesion = json.loads(self.ruta_sesion.read_text(encoding="utf-8")).get("sesion")
        except (OSError, ValueError):
            self.sesion = None

    async def _abrir(self) -> None:
        if self._proc and self._proc.returncode is None:
            return
        self._proc = await asyncio.create_subprocess_exec(
            *orden(self.cfg, self.sesion), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, cwd=str(config.CARPETA), env=entorno(), limit=LIMITE_LINEA,
            creationflags=subprocess.CREATE_NO_WINDOW)

    async def calentar(self) -> None:
        """Abre el proceso antes de la primera pregunta (si Claude aún no está instalado, solo lo avisa)."""
        async with self._candado:
            try:
                await self._abrir()
            except OSError as e:
                logging.warning("Claude no arranca todavía (%s): se probará en la primera pregunta", type(e).__name__)

    def _matar(self) -> None:
        if self._proc and self._proc.returncode is None:
            try:  # sin tubos (si los hereda otro programa, se espera para siempre) y con tiempo máximo
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self._proc.pid)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            except (subprocess.TimeoutExpired, OSError):
                logging.warning("taskkill no ha contestado: se sigue igual")
        self._proc = None

    async def _matar_y_esperar(self) -> None:
        proc = self._proc
        await asyncio.get_running_loop().run_in_executor(None, self._matar)  # taskkill tarda: sin parar a Nexo
        if proc:
            try:
                await asyncio.wait_for(proc.wait(), 5)
            except asyncio.TimeoutError:
                pass

    async def cerrar(self) -> None:
        async with self._candado:
            await self._matar_y_esperar()

    def _borrar_sesion(self) -> None:
        self.sesion = None
        self.ruta_sesion.unlink(missing_ok=True)

    async def olvidar(self) -> None:
        """Conversación nueva. Espera a que acabe la pregunta en marcha (si la hay) para no dejarla a medias."""
        async with self._candado:
            self._borrar_sesion()
            await self._matar_y_esperar()

    async def _leer_hasta_resultado(self, proc, ident: str) -> dict | None:
        """La respuesta es el primer «result» después del eco de nuestra pregunta. Los «result» anteriores son
        de turnos que Claude abre solo (p. ej. al acabar una tarea en segundo plano) y se descartan: si no, cada
        respuesta llegaría a la pregunta siguiente."""
        visto = False
        while True:
            linea = await proc.stdout.readline()
            if not linea:
                return None  # el proceso se ha cerrado
            texto = linea.decode("utf-8", "replace")
            compacto = texto.replace(" ", "")
            if not visto:
                if f'"uuid":"{ident}"' in compacto and '"type":"user"' in compacto:
                    visto = True
                elif '"type":"result"' in compacto:
                    logging.info("Cerebro: respuesta suelta descartada: %s", leer_resultado([texto])["texto"][:120])
                continue
            if '"type":"result"' in compacto:
                return leer_resultado([texto])

    async def _una_vez(self, texto: str) -> dict | str:
        """Devuelve el resultado, o una frase de error ya lista para decir."""
        try:
            await self._abrir()
            proc = self._proc
            ident = str(uuid.uuid4())
            proc.stdin.write(_mensaje(texto, ident))
            await proc.stdin.drain()
            r = await asyncio.wait_for(self._leer_hasta_resultado(proc, ident), self.cfg["claude"]["segundos_max"])
        except asyncio.TimeoutError:
            await self._matar_y_esperar()
            return FRASES["tiempo"]
        except (OSError, ConnectionError, ValueError):  # ValueError: línea de más de LIMITE_LINEA
            await self._matar_y_esperar()
            return FRASES["otro"]
        if r is None:
            await self._matar_y_esperar()
            return FRASES["otro"]
        return r

    async def preguntar(self, texto: str) -> str:
        async with self._candado:  # una pregunta cada vez: es una sola conversación
            con_sesion = self.sesion is not None and self._proc is None
            r = await self._una_vez(texto)
            if r == FRASES["otro"] and con_sesion:
                # La conversación guardada ya no existe (Claude Code borra las viejas): empezar una nueva
                self._borrar_sesion()
                r = await self._una_vez(texto)
            if isinstance(r, str):
                return self._en_su_idioma(r)
            if r["sesion"] and not r["error"]:
                self.sesion = r["sesion"]
                self.ruta_sesion.write_text(json.dumps({"sesion": self.sesion}), encoding="utf-8")
            return self._en_su_idioma(r["texto"])

    def _en_su_idioma(self, texto: str) -> str:
        """Los avisos de error propios (FRASES, en español por dentro) salen en el idioma del cliente."""
        from . import frases
        for clave, frase in FRASES.items():
            if texto == frase:
                return frases.f(self.cfg, f"cerebro_{clave}")
        return texto
