from nexo import config, tunel


def cfg_tunel(tmp_path):
    c = config.cargar(tmp_path / "no.json")
    c["movil"].update({"activo": True, "vps": "1.2.3.4", "usuario_vps": "root", "llave_ssh": r"C:\llave",
                       "dominio": "nexo.ejemplo"})
    return c


def test_orden_ssh_inversa_solo_en_local_del_vps(tmp_path):
    o = tunel.orden(cfg_tunel(tmp_path))
    assert o[0].lower().endswith(("ssh", "ssh.exe"))
    assert "-N" in o and "root@1.2.3.4" in o
    assert o[o.index("-R") + 1] == "127.0.0.1:47401:127.0.0.1:47401"
    assert "ExitOnForwardFailure=yes" in o and "BatchMode=yes" in o
    assert o[o.index("-i") + 1] == r"C:\llave"


def test_enlace_lleva_llave_y_dominio(tmp_path):
    assert tunel.enlace(cfg_tunel(tmp_path), "abc") == "https://nexo.ejemplo/entrar?llave=abc"


def test_sin_activar_no_hay_enlace(tmp_path):
    c = config.cargar(tmp_path / "no.json")
    assert c["movil"]["activo"] is False and tunel.enlace(c, "abc") is None


def test_segundo_pc_usa_otro_puerto_en_el_vps(tmp_path):
    c = cfg_tunel(tmp_path)
    c["movil"]["puerto_vps"] = 47402
    o = tunel.orden(c)
    assert o[o.index("-R") + 1] == "127.0.0.1:47402:127.0.0.1:47401"
