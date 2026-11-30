"""Plan Pro: licencias de pago y conexión por nuestro servidor (lado del servidor)."""
import pytest

from pro import licencias as lic

PUB = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGq0xRZmW1bVtE7m0yDk7sJbF2c0nT0b4q9mJ1o3dXyZ pc-casa"
PUB2 = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIB8bQ1x0e3hO7d1Yy3f9n2Kq0m5Vt8Wc4Rz6Jp2Ls9Xa portatil"
BASE = "r.ejemplo.com"


class Cobros:
    """Plataforma de cobros falsa: claves que valen y su estado."""

    def __init__(self):
        self.estado = {"CLAVE-BUENA": "active"}
        self.activaciones = []

    def activar(self, clave, nombre):
        if clave not in self.estado:
            raise lic.ClaveNoValida("Esa clave no existe")
        self.activaciones.append((clave, nombre))
        return {"estado": self.estado[clave], "instancia": f"inst-{len(self.activaciones)}"}

    def validar(self, clave, instancia):
        return self.estado.get(clave, "disabled")


@pytest.fixture
def almacen(tmp_path):
    return lic.Almacen(tmp_path / "pro.sqlite", base=BASE, primer_puerto=48001)


def test_activar_da_una_direccion_y_un_puerto_propios(almacen):
    r = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, Cobros())
    assert r["dominio"].endswith("." + BASE) and len(r["dominio"].split(".")[0]) >= 8
    assert r["puerto"] == 48001
    assert almacen.puerto_de(r["dominio"]) == 48001
    assert almacen.permitido(r["dominio"]) is True


def test_cada_ordenador_tiene_su_puerto_y_repetir_no_gasta_otra_activacion(almacen):
    cobros = Cobros()
    a = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, cobros)
    b = almacen.activar("CLAVE-BUENA", "Portátil", PUB2, cobros)
    assert a["puerto"] != b["puerto"] and a["dominio"] != b["dominio"]
    otra_vez = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, cobros)
    assert otra_vez == a and len(cobros.activaciones) == 2


def test_clave_que_no_existe_o_no_esta_pagada(almacen):
    cobros = Cobros()
    with pytest.raises(lic.ClaveNoValida):
        almacen.activar("CLAVE-FALSA", "PC", PUB, cobros)
    cobros.estado["CLAVE-IMPAGADA"] = "expired"
    with pytest.raises(lic.ClaveNoValida):
        almacen.activar("CLAVE-IMPAGADA", "PC", PUB, cobros)
    assert almacen.llaves() == ""


def test_llave_ssh_rara_no_se_acepta(almacen):
    for mala in ["", "hola", 'ssh-ed25519 AAAA" ,command="rm -rf /"', PUB + "\nssh-rsa AAAAB3 otra"]:
        with pytest.raises(ValueError):
            almacen.activar("CLAVE-BUENA", "PC", mala, Cobros())


def test_la_llave_solo_abre_su_propio_puerto(almacen):
    r = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, Cobros())
    linea = almacen.llaves().strip()
    assert linea == f'restrict,port-forwarding,permitlisten="127.0.0.1:{r["puerto"]}" {PUB}'


def test_si_deja_de_pagar_se_corta_y_si_vuelve_a_pagar_vuelve(almacen):
    cobros = Cobros()
    r = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, cobros)
    cobros.estado["CLAVE-BUENA"] = "expired"
    almacen.revisar(cobros)
    assert almacen.puerto_de(r["dominio"]) is None and almacen.permitido(r["dominio"]) is False
    assert almacen.llaves() == ""
    cobros.estado["CLAVE-BUENA"] = "active"
    almacen.revisar(cobros)
    assert almacen.puerto_de(r["dominio"]) == r["puerto"]


def test_si_la_plataforma_no_contesta_no_se_corta_a_nadie(almacen):
    class Caida(Cobros):
        def validar(self, clave, instancia):
            raise OSError("sin conexión")
    r = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, Cobros())
    almacen.revisar(Caida())
    assert almacen.puerto_de(r["dominio"]) == r["puerto"]


def test_direcciones_que_no_son_nuestras(almacen):
    almacen.activar("CLAVE-BUENA", "PC de casa", PUB, Cobros())
    for host in ["", "otra.com", "abc.r.ejemplo.com.malo.com", "r.ejemplo.com", "a.b." + BASE]:
        assert almacen.puerto_de(host) is None and almacen.permitido(host) is False


def test_el_host_puede_traer_puerto_y_mayusculas(almacen):
    r = almacen.activar("CLAVE-BUENA", "PC de casa", PUB, Cobros())
    assert almacen.puerto_de(r["dominio"].upper() + ":443") == r["puerto"]


def test_se_guarda_en_disco(tmp_path):
    a = lic.Almacen(tmp_path / "pro.sqlite", base=BASE)
    r = a.activar("CLAVE-BUENA", "PC", PUB, Cobros())
    b = lic.Almacen(tmp_path / "pro.sqlite", base=BASE)
    assert b.puerto_de(r["dominio"]) == r["puerto"]
