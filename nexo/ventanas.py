"""Ventanas abiertas: listarlas y traer una al frente aunque haya otra a pantalla completa (Kodi).

Windows no deja que un programa en segundo plano robe el primer plano (SetForegroundWindow falla en silencio),
así que se usa el truco de pulsar y soltar Alt antes y, si hace falta, unir la cola de entrada con la ventana activa.
"""
import ctypes
import os
from ctypes import wintypes

import psutil

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
_ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
SW_RESTORE, SW_MINIMIZE, SW_SHOW = 9, 6, 5
GWL_EXSTYLE, WS_EX_TOOLWINDOW = -20, 0x80
VK_MENU, KEYEVENTF_KEYUP = 0x12, 0x2
PANTALLA_COMPLETA = ("kodi.exe",)  # se minimizan para que lo nuevo se vea


def _titulo(hwnd) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def listar() -> list:
    """Ventanas de programas visibles (con título), de arriba abajo."""
    lista = []

    def cada(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW and not escondida(hwnd):
            return True
        titulo = _titulo(hwnd)
        if not titulo or titulo in ("Program Manager",):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            proceso = psutil.Process(pid.value).name()
        except psutil.Error:
            proceso = "?"
        lista.append({"hwnd": int(hwnd), "titulo": titulo, "proceso": proceso, "pid": pid.value,
                      "minimizada": bool(user32.IsIconic(hwnd)), "escondida": escondida(hwnd)})
        return True

    user32.EnumWindows(_ENUM(cada), 0)
    return lista


def buscar(que: str, lista: list | None = None) -> dict | None:
    """Por pid, nombre del programa («kodi», «brave.exe») o trozo del título («YouTube»)."""
    lista = listar() if lista is None else lista
    q = que.lower().strip()
    if q.isdigit():
        return next((v for v in lista if v["pid"] == int(q)), None)
    for campo in ("proceso", "titulo"):
        for v in lista:
            valor = v[campo].lower()
            if q == valor or q == os.path.splitext(valor)[0] or q in valor:
                return v
    return None


def _primer_plano(hwnd: int) -> bool:
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    else:
        user32.ShowWindow(hwnd, SW_SHOW)
    # Pulsar Alt da permiso para cambiar el primer plano
    user32.keybd_event(VK_MENU, 0, 0, 0)
    user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
    if user32.SetForegroundWindow(hwnd):
        return True
    activa = user32.GetForegroundWindow()
    hilo_activo = user32.GetWindowThreadProcessId(activa, None)
    hilo_mio = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(hilo_mio, hilo_activo, True)
    try:
        user32.BringWindowToTop(hwnd)
        return bool(user32.SetForegroundWindow(hwnd))
    finally:
        user32.AttachThreadInput(hilo_mio, hilo_activo, False)


def traer_delante(que: str) -> dict | None:
    lista = listar()
    v = buscar(que, lista)
    if not v:
        return None
    for otra in lista:  # lo que está a pantalla completa (Kodi) tapa todo: se minimiza
        if otra["hwnd"] != v["hwnd"] and otra["proceso"].lower() in PANTALLA_COMPLETA and not otra["minimizada"]:
            user32.ShowWindow(otra["hwnd"], SW_MINIMIZE)
    _primer_plano(v["hwnd"])
    return v


# ----- esconder una ventana sin cerrarla (VS Code en los iconos ocultos) -----
# Se aparta muy lejos de la pantalla y se quita de la barra de tareas (estilo «ventana de herramienta»). Sigue viva y
# recibe el teclado cuando Nexo la pone delante, pero no se ve. Se reconoce por estar ahí, así que no hace falta
# guardar nada: aunque Nexo se reinicie, sabe cuál está escondida.
LEJOS = -30000
WS_EX_APPWINDOW, SW_HIDE, SW_SHOWNOACTIVATE, SW_MAXIMIZE = 0x40000, 0, 4, 3
SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 0x1, 0x4, 0x10


def _rect(hwnd) -> tuple:
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def escondida(hwnd) -> bool:
    return _rect(hwnd)[0] <= LEJOS + 1000


def esconder(hwnd: int) -> None:
    if escondida(hwnd):
        return
    if user32.IsIconic(hwnd) or user32.IsZoomed(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    user32.ShowWindow(hwnd, SW_HIDE)
    estilo = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (estilo | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)
    user32.SetWindowPos(hwnd, 0, LEJOS, LEJOS, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)


def mostrar(hwnd: int) -> None:
    user32.ShowWindow(hwnd, SW_HIDE)
    estilo = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (estilo & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW)
    user32.SetWindowPos(hwnd, 0, 60, 40, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
    user32.ShowWindow(hwnd, SW_MAXIMIZE)
    _primer_plano(hwnd)
