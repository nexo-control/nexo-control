"""Compartir la pantalla del ordenador en la Android TV, desde el móvil.

- La tele abre una página de Nexo (servida en la red de casa, puerto `puerto_pagina`) que muestra la pantalla del
  ordenador en directo con el puntero dibujado. Como la imagen va del ordenador a la tele, sigue viéndose aunque el
  móvil salga de la aplicación.
- La orden de abrirla la da el ordenador por ADB (depuración por red de la tele, puerto 5555).
- Cada vez que se comparte se crea una clave nueva; al dejar de compartir se anula y la página deja de verse.
"""
import asyncio
import json
import logging
import secrets
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aiohttp import WSMsgType, web

from . import frases

SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def orden_abrir(adb: str, destino: str, url: str, navegador: str | None = None) -> list:
    o = [adb, "-s", destino, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url]
    if navegador:
        o += ["-p", navegador]
    return o


def ip_del_pc() -> str:
    """La dirección del ordenador en la red de casa."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # no envía nada: solo elige la tarjeta de red de salida
        return s.getsockname()[0]


def buscar_teles(ip_pc: str | None = None, puerto: int = 5555) -> list:
    """Aparatos de la red de casa con la depuración por red (ADB) abierta."""
    base = (ip_pc or ip_del_pc()).rsplit(".", 1)[0]

    def prueba(i):
        ip = f"{base}.{i}"
        try:
            with socket.create_connection((ip, puerto), timeout=0.4):
                return ip
        except OSError:
            return None

    with ThreadPoolExecutor(64) as ex:
        return [ip for ip in ex.map(prueba, range(1, 255)) if ip]


def _ejecutar(orden: list) -> tuple[int, str]:
    try:
        r = subprocess.run(orden, capture_output=True, text=True, timeout=20, creationflags=SIN_VENTANA)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, type(e).__name__


class Tele:
    def __init__(self, cfg: dict, ejecutar=_ejecutar, buscar=None, recuerdo: Path | None = None):
        self.cfg = dict(cfg)
        self.ejecutar = ejecutar
        self.buscar = buscar or (lambda: buscar_teles(self.cfg.get("ip_pc")))
        self.clave: str | None = None
        self.recuerdo = Path(recuerdo) if recuerdo else None
        if not self.cfg.get("ip") and self.recuerdo:
            try:
                self.cfg["ip"] = json.loads(self.recuerdo.read_text(encoding="utf-8")).get("ip")
            except (OSError, ValueError):
                pass

    def _recordar(self, ip: str) -> None:
        self.cfg["ip"] = ip
        if self.recuerdo:
            try:
                self.recuerdo.parent.mkdir(parents=True, exist_ok=True)
                self.recuerdo.write_text(json.dumps({"ip": ip}), encoding="utf-8")
            except OSError:
                pass

    def aparatos(self) -> list:
        """Lo que hay en la red de casa con la depuración por red abierta, con su nombre si la tele ya da permiso."""
        lista = []
        for ip in self.buscar():
            destino = f"{ip}:{self.cfg.get('puerto_adb', 5555)}"
            _, salida = self.ejecutar([self.cfg["adb"], "connect", destino])
            listo = "connected" in salida and "fail" not in salida.lower()
            nombre = None
            if listo:
                _, nombre = self.ejecutar([self.cfg["adb"], "-s", destino, "shell", "settings", "get", "global",
                                           "device_name"])
                if not nombre or nombre.strip() in ("null", ""):
                    _, nombre = self.ejecutar([self.cfg["adb"], "-s", destino, "shell", "getprop", "ro.product.model"])
            lista.append({"ip": ip, "nombre": (nombre or "").strip() or "Aparato Android", "listo": listo})
        return lista

    def _destino(self) -> str | None:
        ip = self.cfg.get("ip")
        if not ip:
            encontradas = self.buscar()
            if len(encontradas) == 1:
                ip = self.cfg["ip"] = encontradas[0]
                logging.info("Tele encontrada en %s", ip)
        return f"{ip}:{self.cfg.get('puerto_adb', 5555)}" if ip else None

    def url(self) -> str:
        ip_pc = self.cfg.get("ip_pc") or ip_del_pc()
        return f"http://{ip_pc}:{self.cfg['puerto_pagina']}/tv?t={self.clave}"

    def compartir(self, ip: str | None = None) -> dict:
        if ip:
            self._recordar(ip)
        destino = self._destino()
        if not destino:
            return {"ok": False, "error": frases.f(self.cfg, "tele_no_esta")}
        adb = self.cfg["adb"]
        codigo, salida = self.ejecutar([adb, "connect", destino])
        if codigo != 0 or not any(x in salida for x in ("connected", "already")):
            return {"ok": False, "error": frases.f(self.cfg, "tele_no_deja")}
        self.clave = secrets.token_urlsafe(24)
        codigo, salida = self.ejecutar(orden_abrir(adb, destino, self.url(), self.cfg.get("navegador")))
        if codigo != 0 or "Error" in salida:
            self.clave = None
            return {"ok": False, "error": frases.f(self.cfg, "tele_sin_navegador")}
        self._recordar(destino.rsplit(":", 1)[0])
        return {"ok": True}

    def parar(self) -> dict:
        destino = self._destino() if self.cfg.get("ip") else None
        self.clave = None
        if destino:
            self.ejecutar([self.cfg["adb"], "-s", destino, "shell", "input", "keyevent", "KEYCODE_HOME"])
        return {"ok": True}

    def clave_valida(self, clave: str | None) -> bool:
        return bool(self.clave and clave and secrets.compare_digest(self.clave, clave))


class CodigosTele:
    """Tele por internet: la página /tv (abierta en el navegador de la tele, en casa o fuera) muestra un código de
    6 cifras; el móvil lo escribe y la tele recibe la clave para ver la pantalla. Sirve aunque el PC no vea la tele en
    la red (Wi-Fi aislado del cable, otra subred, sin depuración). Cada código vale una vez y caduca a los 10 minutos;
    tras 20 fallos seguidos se anulan todos los pendientes."""
    CADUCA = 600
    MAX_FALLOS = 20

    def __init__(self, tele: "Tele", reloj=time.monotonic):
        self.tele, self.reloj = tele, reloj
        self.pendientes: dict = {}  # id de espera -> {"codigo", "creado", "clave"}
        self.fallos = 0

    def _limpiar(self) -> None:
        ahora = self.reloj()
        for k in [k for k, v in self.pendientes.items() if ahora - v["creado"] > self.CADUCA]:
            del self.pendientes[k]
        if len(self.pendientes) > 50:  # no más de 50 pantallas esperando a la vez
            for k in sorted(self.pendientes, key=lambda k: self.pendientes[k]["creado"])[:-50]:
                del self.pendientes[k]

    def nuevo(self) -> tuple[str, str]:
        self._limpiar()
        espera = secrets.token_urlsafe(16)
        codigo = f"{secrets.randbelow(1_000_000):06d}"
        self.pendientes[espera] = {"codigo": codigo, "creado": self.reloj(), "clave": None}
        return espera, codigo

    def vincular(self, codigo: str) -> bool:
        self._limpiar()
        codigo = "".join(ch for ch in str(codigo) if ch.isdigit())
        for v in self.pendientes.values():
            if v["clave"] is None and len(codigo) == 6 and secrets.compare_digest(v["codigo"], codigo):
                v["clave"] = secrets.token_urlsafe(24)
                self.tele.clave = v["clave"]  # la misma clave que usa la página de la tele en casa
                self.fallos = 0
                return True
        self.fallos += 1
        if self.fallos >= self.MAX_FALLOS:
            self.pendientes.clear()
            self.fallos = 0
        return False

    def estado(self, espera: str) -> str | None:
        self._limpiar()
        v = self.pendientes.get(espera or "")
        return v["clave"] if v else None


async def emitir(ws, tele: "Tele", clave: str, pantalla, calidad: int = 62, pausa: float = 0.12,
                 en_vuelo: int = 1, ancho: int = 1280) -> None:
    """Manda la pantalla a la tele. Como mucho «en_vuelo» imágenes sin que la tele diga «listo» (nunca se acumulan):
    1 en casa; por internet, varias, para que el viaje de ida y vuelta al servidor no frene la imagen."""
    bucle = asyncio.get_running_loop()
    huecos = asyncio.Semaphore(en_vuelo)

    async def mandar():
        while not ws.closed and tele.clave_valida(clave):
            await huecos.acquire()
            inicio = time.monotonic()
            jpeg, _, _ = await bucle.run_in_executor(None, lambda: pantalla.capturar(ancho, calidad, cursor=True))
            if ws.closed:
                break
            await ws.send_bytes(jpeg)
            await asyncio.sleep(max(0.0, pausa - (time.monotonic() - inicio)))
        if not ws.closed:
            await ws.close()  # dejaron de compartir: la tele se queda sin imagen

    envio = asyncio.ensure_future(mandar())
    try:
        async for msg in ws:
            if getattr(msg, "type", None) == WSMsgType.TEXT and msg.data == "listo":
                if huecos._value < en_vuelo:  # nunca más huecos que los permitidos
                    huecos.release()
    finally:
        envio.cancel()


def crear_app_tele(tele: Tele, pantalla, carpeta_web: Path, viendo=None) -> web.Application:
    """La página de la tele (solo en la red de casa y con la clave del momento)."""
    carpeta_web = Path(carpeta_web)
    abiertos = {"n": 0}

    async def pagina(request: web.Request) -> web.StreamResponse:
        if not tele.clave_valida(request.query.get("t")):
            raise web.HTTPForbidden(text=frases.f(tele.cfg, "tele_pagina"))
        return web.FileResponse(carpeta_web / "tv.html", headers={"Cache-Control": "no-store"})

    async def flujo(request: web.Request) -> web.WebSocketResponse:
        clave = request.query.get("t")
        if not tele.clave_valida(clave):
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=20)
        await ws.prepare(request)
        abiertos["n"] += 1
        if viendo:
            viendo(True)
        logging.info("Tele: viendo la pantalla")
        try:
            await emitir(ws, tele, clave, pantalla)  # hasta ~8 imágenes por segundo en casa
        finally:
            abiertos["n"] -= 1
            if viendo and abiertos["n"] == 0:
                viendo(False)
            logging.info("Tele: deja de ver la pantalla")
        return ws

    app = web.Application()
    app.router.add_get("/tv", pagina)
    app.router.add_get("/tv/ws", flujo)
    return app
