"""Paso 4: extensión de Claude en VS Code y cuenta de Claude (abrir la página de entrada sola y esperar a que entre)."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cuenta  # noqa: E402


class Falso:
    """Hace de VS Code y de claude.exe: guarda las órdenes y contesta lo que toca."""
    def __init__(self, sesion=False, plan=None, extension_ok=True, hay_claude=False):
        self.sesion, self.plan, self.extension_ok, self.hay_claude = sesion, plan, extension_ok, hay_claude
        self.ordenes, self.lanzados, self.paginas = [], [], []

    def ejecutar(self, orden, **kw):
        self.ordenes.append(orden)
        if "--install-extension" in orden:
            self.hay_claude = self.extension_ok
            return subprocess.CompletedProcess(orden, 0 if self.extension_ok else 1, "", "")
        if orden[1:3] == ["auth", "status"]:
            datos = {"loggedIn": self.sesion, "subscriptionType": self.plan, "email": "alguien@correo.es", "orgName": "x"}
            return subprocess.CompletedProcess(orden, 0, json.dumps(datos), "")
        raise AssertionError(orden)

    def lanzar(self, orden):
        self.lanzados.append(orden)

    def claude_exe(self):
        return "C:/claude.exe" if self.hay_claude else None


def paso(f):
    return cuenta.PasoClaude(ejecutar=f.ejecutar, lanzar=f.lanzar, abrir=f.paginas.append,
                             claude_exe=f.claude_exe, code_cli=lambda: "C:/code.cmd")


def test_sin_extension_la_instala_y_sin_sesion_abre_la_pagina_de_entrada():
    f = Falso()
    p = paso(f)
    p.hacer()
    assert ["C:/code.cmd", "--install-extension", "anthropic.claude-code"] in f.ordenes
    assert f.lanzados == [["C:/claude.exe", "auth", "login", "--claudeai"]]  # abre la página de Claude solo
    e = p.estado()
    assert e["extension"] == "hecho" and e["sesion"] is False and e["entrando"] is True


def test_con_extension_y_sesion_de_pago_no_hace_nada_mas():
    f = Falso(sesion=True, plan="max", hay_claude=True)
    p = paso(f)
    p.hacer()
    assert not any("--install-extension" in o for o in f.ordenes) and f.lanzados == []
    e = p.estado()
    assert e == {"extension": "hecho", "sesion": True, "plan": "max", "de_pago": True, "entrando": False, "listo": True}


def test_el_correo_y_la_organizacion_no_salen_nunca():
    f = Falso(sesion=True, plan="pro", hay_claude=True)
    p = paso(f)
    p.hacer()
    assert "correo" not in json.dumps(p.estado()) and "orgName" not in json.dumps(p.estado())


def test_cuenta_gratis_avisa_y_abre_la_pagina_de_planes():
    f = Falso(sesion=True, plan=None, hay_claude=True)
    p = paso(f)
    p.hacer()
    e = p.estado()
    assert e["sesion"] is True and e["de_pago"] is False and e["listo"] is False
    p.mejorar_plan()
    assert f.paginas == [cuenta.PAGINA_PLANES]


def test_si_la_extension_no_se_instala_abre_su_pagina():
    f = Falso(extension_ok=False)
    p = paso(f)
    p.hacer()
    assert p.estado()["extension"] == "pagina" and f.paginas == [cuenta.PAGINA_EXTENSION]
    assert f.lanzados == []  # sin claude.exe no se puede entrar todavía


def test_comprobar_otra_vez_ve_la_sesion_cuando_el_cliente_entra():
    f = Falso(hay_claude=True)
    p = paso(f)
    p.hacer()
    assert p.estado()["listo"] is False
    f.sesion, f.plan = True, "pro"
    p.comprobar()
    assert p.estado()["listo"] is True and p.estado()["entrando"] is False


def test_entrar_otra_vez_no_lanza_dos_a_la_vez():
    f = Falso(hay_claude=True)
    p = paso(f)
    p.hacer()
    p.entrar()
    assert len(f.lanzados) == 1
    p.entrar(otra_vez=True)
    assert len(f.lanzados) == 2
