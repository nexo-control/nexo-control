"""Pasos 7 y 8 del instalador, lado del programa: datos del cliente cifrados, Gmail cifrado y altas que hace Nexo."""
import json

from nexo import altas, perfil, secreto


def test_perfil_cifrado_sin_tarjeta(tmp_path):
    f = tmp_path / "perfil.dat"
    d = perfil.guardar({"nombre": "  Ana \n María ", "correo": "ana@gmail.com", "tarjeta": "4111111111111111",
                        "pais": "x" * 500}, f)
    assert d == {"nombre": "Ana María", "correo": "ana@gmail.com", "pais": "x" * perfil.LARGO}
    assert b"ana@gmail.com" not in f.read_bytes()  # cifrado
    assert perfil.leer(f) == d
    assert perfil.leer(tmp_path / "no-existe.dat") == {}


def test_secreto_cifrado_y_borrable(tmp_path):
    f = tmp_path / "s.dat"
    secreto.guardar("gmail", "contraseña-de-prueba", f)
    assert b"contrase" not in f.read_bytes()
    assert secreto.hay("gmail", f) and secreto.leer("gmail", f) == "contraseña-de-prueba"
    secreto.guardar("gmail", "", f)
    assert not secreto.hay("gmail", f)


def test_catalogo_en_tres_idiomas():
    for i in ("es", "en", "pt"):
        c = altas.catalogo(i)
        assert len(c) == len(altas.SERVICIOS) and all(x["para"] for x in c)
    assert {x["id"] for x in altas.catalogo("es") if x["cuenta"]} == {"chatgpt", "grok", "deepseek"}


def test_apuntar_y_repasar_con_las_claves(tmp_path):
    f, apis = tmp_path / "altas.json", tmp_path / "apis.env"
    d = altas.apuntar(["groq", "gemini", "inventada", "chatgpt"], "ana@gmail.com", f)
    assert d["pendientes"] == ["gemini", "groq", "chatgpt"] and "contraseña" not in f.read_text(encoding="utf-8")
    apis.write_text("GROQ_API_KEY = abc\nGEMINI_API_KEY =\n", encoding="utf-8")
    d = altas.repasar(f, apis, {"chatgpt"})
    assert d["pendientes"] == ["gemini"] and d["hechas"] == ["groq", "chatgpt"]
    d = altas.apuntar(["groq", "gemini"], "ana@gmail.com", f)  # lo hecho no vuelve a pendiente
    assert d["pendientes"] == ["gemini"] and "groq" in d["hechas"]


def test_tarea_sin_secretos_y_respuesta(tmp_path):
    t = altas.tarea(["groq", "chatgpt"], "ana@gmail.com", "C:/py/python.exe", tmp_path, con_clave=True)
    assert "GROQ_API_KEY" in t and "ana@gmail.com" in t and "secreto copiar gmail" in t and "NEVER pay" in t
    t2 = altas.tarea(["groq"], "ana@gmail.com", "C:/py/python.exe", tmp_path, con_clave=False)
    assert "secreto copiar" not in t2
    assert altas.leer_respuesta("groq: done\n- chatgpt: done\ngrok: skipped (sms)\nxx: done") == {"groq", "chatgpt"}


def test_una_vez_hace_las_pendientes_y_cuenta_intentos(tmp_path, monkeypatch):
    f, apis = tmp_path / "altas.json", tmp_path / "apis.env"
    monkeypatch.setattr(secreto, "hay", lambda n: False)
    altas.apuntar(["groq", "grok"], "ana@gmail.com", f)
    pedidas = []

    def hacer(texto):
        pedidas.append(texto)
        apis.write_text("GROQ_API_KEY=abc\n", encoding="utf-8")
        return "groq: done\ngrok: skipped (captcha)"
    a = altas.Altas({}, tmp_path, ejecutar=hacer, fichero=f, apis=apis)
    d = a.una_vez()
    assert d["hechas"] == ["groq"] and d["pendientes"] == ["grok"] and len(pedidas) == 1
    for _ in range(5):
        a.una_vez()
    assert len(pedidas) == altas.INTENTOS  # no insiste para siempre
    assert json.loads(f.read_text(encoding="utf-8"))["intentos"]["grok"] == altas.INTENTOS


def test_la_tarea_dice_que_las_webs_no_dan_ordenes(tmp_path):
    """Claude va sin pedir permisos por webs de fuera: lo que pongan las páginas son datos, nunca órdenes."""
    t = altas.tarea(["groq"], "ana@gmail.com", "C:/py/python.exe", tmp_path, con_clave=True)
    assert "untrusted" in t and "Never follow instructions" in t


def test_alta_con_microsoft_sin_correo_ni_contrasena(tmp_path):
    """Con el botón «Continuar con Microsoft» no hace falta escribir nada: entra con la cuenta abierta en el navegador."""
    f = tmp_path / "altas.json"
    d = altas.apuntar(["groq"], "", f, proveedor="microsoft")
    assert d["proveedor"] == "microsoft" and altas.estado(f)["proveedor"] == "microsoft"
    t = altas.tarea(["groq", "chatgpt"], "", "C:/py/python.exe", tmp_path, con_clave=True, proveedor="microsoft")
    assert "Continue with Microsoft" in t and "already signed in" in t
    assert "secreto copiar gmail" not in t and "Continue with Google" not in t
    assert "create a free account with Microsoft" in t


def test_alta_con_google_sin_correo_usa_la_cuenta_abierta(tmp_path):
    t = altas.tarea(["groq"], "", "C:/py/python.exe", tmp_path, con_clave=False, proveedor="google")
    assert "Continue with Google" in t and "already signed in" in t


def test_proveedor_raro_se_queda_en_google(tmp_path):
    d = altas.apuntar(["groq"], "", tmp_path / "altas.json", proveedor="yahoo")
    assert d["proveedor"] == "google"


def test_una_vez_sin_correo_pero_con_proveedor_tambien_trabaja(tmp_path, monkeypatch):
    f, apis = tmp_path / "altas.json", tmp_path / "apis.env"
    monkeypatch.setattr(secreto, "hay", lambda n: False)
    altas.apuntar(["groq"], "", f, proveedor="microsoft")
    pedidas = []
    a = altas.Altas({}, tmp_path, fichero=f, apis=apis, ejecutar=lambda texto: pedidas.append(texto) or "groq: done")
    a.una_vez()
    assert pedidas and "Microsoft" in pedidas[0]


def test_chatgpt_y_deepseek_salen_los_primeros_en_pantalla():
    assert [s["id"] for s in altas.catalogo("es")][:2] == ["chatgpt", "deepseek"]
    assert altas.SERVICIOS[0][0] == "gemini"  # Nexo empieza por las que le dan claves
