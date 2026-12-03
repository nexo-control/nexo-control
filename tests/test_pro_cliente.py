"""Plan Pro en el PC del cliente: pega la clave y el móvil entra desde fuera por el servidor de NexoControl."""
import json

import pytest

from nexo import pro


def _respuesta_buena(url, datos):
    _respuesta_buena.pedido = (url, datos)
    return 200, {"dominio": "a1b2c3d4e5.r.ejemplo.com", "puerto": 48003, "servidor": "ssh.ejemplo.com",
                 "usuario": "nexopro"}


def test_activar_deja_el_pc_listo(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text('{"idioma": "es", "movil": {"puerto": 47401, "llave_fichero": "x"}}', encoding="utf-8")
    llave = tmp_path / "nexo_pro"
    llave.write_text("privada", encoding="utf-8")
    llave.with_suffix(".pub").write_text("ssh-ed25519 AAAAprueba nexo-pro\n", encoding="utf-8")
    r = pro.activar(" CLAVE-1 ", "https://pro.ejemplo.com/", cfg, llave, nombre="PC de casa", pedir=_respuesta_buena)
    url, datos = _respuesta_buena.pedido
    assert url == "https://pro.ejemplo.com/activar"
    assert datos == {"clave": "CLAVE-1", "nombre": "PC de casa", "llave": "ssh-ed25519 AAAAprueba nexo-pro"}
    m = json.loads(cfg.read_text(encoding="utf-8"))["movil"]
    assert m == {"puerto": 47401, "llave_fichero": "x", "activo": True, "vps": "ssh.ejemplo.com",
                 "usuario_vps": "nexopro", "llave_ssh": str(llave), "dominio": "a1b2c3d4e5.r.ejemplo.com",
                 "puerto_vps": 48003, "pro": True}
    assert r["dominio"] == "a1b2c3d4e5.r.ejemplo.com"
    assert json.loads(cfg.read_text(encoding="utf-8"))["idioma"] == "es"  # no toca lo demás
    from nexo import secreto
    assert "CLAVE-1" not in cfg.read_text(encoding="utf-8")  # la licencia no queda en claro
    assert secreto.leer("licencia") == "CLAVE-1"  # cifrada; la manda el latido


def test_clave_mala_explica_por_que_y_no_toca_nada(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text("{}", encoding="utf-8")
    llave = tmp_path / "nexo_pro"
    llave.write_text("p", encoding="utf-8")
    llave.with_suffix(".pub").write_text("ssh-ed25519 AAAA x", encoding="utf-8")
    with pytest.raises(pro.ErrorPro, match="no vale"):
        pro.activar("MALA", "https://pro.ejemplo.com", cfg, llave,
                    pedir=lambda u, d: (402, {"error": "Esa clave no vale"}))
    assert cfg.read_text(encoding="utf-8") == "{}"


def test_sin_internet(tmp_path):
    llave = tmp_path / "nexo_pro"
    llave.write_text("p", encoding="utf-8")
    llave.with_suffix(".pub").write_text("ssh-ed25519 AAAA x", encoding="utf-8")

    def caido(u, d):
        raise OSError("sin red")
    with pytest.raises(pro.ErrorPro, match="conectar"):
        pro.activar("K", "https://pro.ejemplo.com", tmp_path / "c.json", llave, pedir=caido)


def test_sin_clave():
    with pytest.raises(pro.ErrorPro):
        pro.activar("  ", "https://pro.ejemplo.com", None, None)
