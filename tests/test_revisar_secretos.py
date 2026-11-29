from herramientas import revisar_secretos as r

FALSA = "sk-ant-" + "a" * 40  # clave falsa montada aquí para que este fichero no la lleve escrita


def test_bloquea_claves_y_llaves():
    assert r.revisar("nexo/x.py", f"CLAVE = '{FALSA}'")
    assert r.revisar("a.md", "-----BEGIN OPENSSH PRIVATE KEY-----")
    assert r.revisar("a.py", 'token = "' + "x" * 30 + '"')
    assert r.revisar("a.txt", "mi clave: abcd efgh ijkl mnop")


def test_bloquea_ficheros_de_secretos_por_su_nombre():
    for f in ["apis.env", ".env", "sub/.env.local", "llave.pem", ".ssh/id_ed25519", "id_rsa", "config.json",
              ".jarvis/correo.env"]:
        assert r.revisar(f, ""), f


def test_deja_pasar_el_codigo_normal():
    assert r.revisar("nexo/servidor.py", "def hola():\n    return 'hola'\n") == []
    assert r.revisar("README.md", "Put your key in ~/.jarvis/apis.env (KIE_API_KEY = ...)") == []
