"""Ninguna clave del cliente se queda en un fichero sin cifrar (DPAPI con su cuenta de Windows)."""
import json

from nexo import altas, correo, equipos, gastos, generadores, movil, push, secreto

CLAVE = "gsk_ClaveDePrueba1234567890"


def _en_claro(ruta, texto):
    """Lo que hay en el disco no deja leer la clave."""
    datos = ruta.read_bytes()
    assert datos.startswith(secreto.MARCA)
    assert texto.encode() not in datos


def test_leer_y_escribir_texto_cifrado(tmp_path):
    f = tmp_path / "x.env"
    secreto.escribir_texto(f, f"GROQ_API_KEY = {CLAVE}\n")
    _en_claro(f, CLAVE)
    assert secreto.leer_texto(f) == f"GROQ_API_KEY = {CLAVE}\n"


def test_un_fichero_viejo_sin_cifrar_se_cifra_al_leerlo(tmp_path):
    f = tmp_path / "apis.env"
    f.write_text(f"GROQ_API_KEY = {CLAVE}\n", encoding="utf-8")
    assert gastos.cargar_claves(f) == {"GROQ_API_KEY": CLAVE}
    _en_claro(f, CLAVE)
    assert gastos.cargar_claves(f) == {"GROQ_API_KEY": CLAVE}  # y se sigue leyendo igual
    assert generadores.cargar_claves(f) == {"GROQ_API_KEY": CLAVE}
    assert altas._claves(f) == {"GROQ_API_KEY"}


def test_guardar_clave_la_deja_cifrada(tmp_path):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("guardar_clave", Path(__file__).parents[1] / "herramientas" / "guardar_clave.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    f = tmp_path / "apis.env"
    g.guardar("GROQ_API_KEY", CLAVE, f)
    g.guardar("GEMINI_API_KEY", "AIzaOtraClave123456", f)
    _en_claro(f, CLAVE)
    assert gastos.cargar_claves(f) == {"GROQ_API_KEY": CLAVE, "GEMINI_API_KEY": "AIzaOtraClave123456"}


def test_correo_cifrado(tmp_path):
    f = tmp_path / "correo.env"
    f.write_text("ana@gmail.com = abcd efgh ijkl mnop\n", encoding="utf-8")
    assert correo.cargar_cuentas(f) == {"ana@gmail.com": "abcdefghijklmnop"}
    _en_claro(f, "abcd efgh")
    correo.anadir_cuenta("luis@gmail.com", "qrst uvwx yzab cdef", f)
    _en_claro(f, "qrstuvwx")
    assert set(correo.cargar_cuentas(f)) == {"ana@gmail.com", "luis@gmail.com"}


def test_llave_del_movil_cifrada(tmp_path):
    f = tmp_path / "movil.env"
    llave = movil.cargar_llave(f)
    _en_claro(f, llave)
    assert movil.cargar_llave(f) == llave  # no cambia


def test_otros_ordenadores_cifrados(tmp_path):
    f = tmp_path / "equipos.json"
    e = equipos.anadir("Portátil", "https://otro.example/entrar?llave=" + "k" * 30, f)
    _en_claro(f, "k" * 30)
    assert equipos.cargar(f) == [e]
    viejo = tmp_path / "viejo.json"
    viejo.write_text(json.dumps([e]), encoding="utf-8")
    assert equipos.cargar(viejo) == [e]
    _en_claro(viejo, "k" * 30)


def test_clave_de_los_avisos_cifrada(tmp_path):
    f = tmp_path / "push.pem"
    publica = push.clave_publica(f)
    _en_claro(f, "PRIVATE KEY")
    assert push.clave_publica(f) == publica


def test_la_licencia_no_queda_en_config(tmp_path):
    from nexo import config
    f = tmp_path / "config.json"
    f.write_text(json.dumps({"licencia": "I-ABCDEF123456", "nombre": "Ana"}), encoding="utf-8")
    cfg = config.cargar(f)
    assert cfg["licencia"] == "I-ABCDEF123456"
    assert "I-ABCDEF123456" not in f.read_text(encoding="utf-8")
    assert json.loads(f.read_text(encoding="utf-8"))["nombre"] == "Ana"
    assert config.cargar(f)["licencia"] == "I-ABCDEF123456"
