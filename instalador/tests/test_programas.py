"""Instalar con winget lo que falta, uno a uno, sin que el cliente haga nada; si no se puede, abrir su página."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import programas  # noqa: E402


class Ejecutar:
    def __init__(self, codigos):
        self.codigos, self.ordenes = dict(codigos), []

    def __call__(self, orden, **kw):
        self.ordenes.append(orden)
        paquete = orden[orden.index("--id") + 1]
        return subprocess.CompletedProcess(orden, self.codigos.get(paquete, 0), "", "")


def test_orden_de_winget_silenciosa_y_aceptando_licencias():
    o = programas.orden_winget("vscode")
    assert o[:2] == ["winget", "install"] and "Microsoft.VisualStudioCode" in o
    for opcion in ("--silent", "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity", "-e"):
        assert opcion in o
    assert "user" in o  # VS Code para el usuario: sin pedir permiso de administrador


def test_instala_en_orden_y_marca_cada_uno():
    ej, abiertas = Ejecutar({}), []
    ins = programas.Instalador(ejecutar=ej, abrir=abiertas.append, hay_winget=lambda: True)
    ins.instalar(["ffmpeg", "vscode", "git"])
    assert [o[o.index("--id") + 1] for o in ej.ordenes] == ["Microsoft.VisualStudioCode", "Git.Git", "Gyan.FFmpeg"]
    assert ins.estado() == {"lista": ["vscode", "git", "ffmpeg"], "estados": {"vscode": "hecho", "git": "hecho", "ffmpeg": "hecho"},
                            "actual": None, "terminado": True}
    assert abiertas == []


def test_ya_instalado_cuenta_como_hecho_y_si_falla_abre_su_pagina():
    ej, abiertas = Ejecutar({"Git.Git": programas.YA_INSTALADO[0], "OpenJS.NodeJS.LTS": 1603}), []
    ins = programas.Instalador(ejecutar=ej, abrir=abiertas.append, hay_winget=lambda: True)
    ins.instalar(["git", "node"])
    assert ins.estado()["estados"] == {"git": "hecho", "node": "pagina"}
    assert len(ej.ordenes) == 2  # node no es «solo usuario»: un intento
    assert abiertas == [programas.PAGINAS["node"]]


def test_sin_winget_abre_las_paginas_de_descarga():
    ej, abiertas = Ejecutar({}), []
    ins = programas.Instalador(ejecutar=ej, abrir=abiertas.append, hay_winget=lambda: False)
    ins.instalar(["vscode"])
    assert ej.ordenes == [] and abiertas == [programas.PAGINAS["vscode"]]
    assert ins.estado()["estados"] == {"vscode": "pagina"}


def test_lo_que_no_instala_este_paso_se_ignora():
    ins = programas.Instalador(ejecutar=Ejecutar({}), abrir=lambda u: None, hay_winget=lambda: True)
    ins.instalar(["claude", "cerebro", "vscode"])
    assert ins.estado()["lista"] == ["vscode"]


def test_preparacion_hace_la_copia_antes_de_instalar_y_solo_una_vez():
    orden = []
    ins = programas.Instalador(ejecutar=lambda o, **k: (orden.append("instalar"), subprocess.CompletedProcess(o, 0))[1],
                               abrir=lambda u: None, hay_winget=lambda: True)
    prep = programas.Preparacion(hacer_copia=lambda: (orden.append("copia"), {"carpeta": "x"})[1], instalador=ins)
    assert prep.estado()["terminado"] is False
    prep.hacer(["git"])
    assert orden == ["copia", "instalar"]
    prep._empezada = True
    e = prep.estado()
    assert e["copia"] == "hecha" and e["estados"] == {"git": "hecho"} and e["terminado"] is True


def test_si_la_copia_falla_se_dice_y_no_se_rompe():
    def copia_mala():
        raise OSError("disco lleno")
    prep = programas.Preparacion(hacer_copia=copia_mala,
                                 instalador=programas.Instalador(ejecutar=None, abrir=lambda u: None, hay_winget=lambda: True))
    prep.hacer([])
    assert prep.estado()["copia"] == "fallo" and prep.copia_hecha is None
