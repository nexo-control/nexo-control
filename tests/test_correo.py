from email.message import EmailMessage

from nexo import correo


def test_cargar_cuentas_una_por_linea(tmp_path):
    f = tmp_path / "correo.env"
    f.write_text("# comentario\nana@gmail.com = abcd efgh ijkl mnop\n\notra@gmail.com=\nmala\n", encoding="utf-8")
    c = correo.cargar_cuentas(f)
    assert c == {"ana@gmail.com": "abcdefghijklmnop"}  # sin espacios; las vacías no cuentan


def test_cargar_cuentas_sin_fichero(tmp_path):
    assert correo.cargar_cuentas(tmp_path / "no.env") == {}


def test_servidores_segun_el_correo():
    assert correo.servidores("ana@gmail.com") == ("imap.gmail.com", "smtp.gmail.com")
    assert correo.servidores("ana@googlemail.com") == ("imap.gmail.com", "smtp.gmail.com")
    assert correo.servidores("ana@hotmail.com") is None  # Hotmail va con otro sistema (permiso de Microsoft)


def test_cabecera_codificada():
    assert correo.texto_cabecera("=?utf-8?q?Factura_de_la_luz_=E2=82=AC?=") == "Factura de la luz €"
    assert correo.texto_cabecera(None) == ""


def test_html_a_texto():
    t = correo.html_a_texto("<html><style>x{}</style><p>Hola&nbsp;Ana,</p><br>Tu <b>pedido</b> llega hoy.<script>a()</script></p>")
    assert t == "Hola Ana,\nTu pedido llega hoy."


def test_cuerpo_prefiere_texto_y_si_no_html():
    m = EmailMessage()
    m.set_content("Texto plano")
    m.add_alternative("<p>En html</p>", subtype="html")
    assert correo.cuerpo(m) == "Texto plano"
    h = EmailMessage()
    h.set_content("<p>Solo html</p>", subtype="html")
    assert correo.cuerpo(h) == "Solo html"


def test_resumen_de_cabeceras():
    m = EmailMessage()
    m["From"] = "Tienda <pedidos@tienda.com>"
    m["Subject"] = "Tu pedido"
    m["Date"] = "Sat, 28 Nov 2026 10:00:00 -0300"
    r = correo.resumen(m, uid="42", leido=False)
    assert r == {"id": "42", "de": "Tienda <pedidos@tienda.com>", "asunto": "Tu pedido",
                 "fecha": "28/11/2026 10:00", "leido": False}


def test_mensaje_para_enviar():
    m = correo.mensaje_nuevo("ana@gmail.com", "luis@ejemplo.com", "Hola", "Qué tal")
    assert m["From"] == "ana@gmail.com" and m["To"] == "luis@ejemplo.com" and m["Subject"] == "Hola"
    assert m.get_content().strip() == "Qué tal"


def test_cli_correo_sin_cuentas_y_envio_sin_confirmar(tmp_path, monkeypatch):
    import nexo_cli
    monkeypatch.setattr(correo, "FICHERO", tmp_path / "no.env")
    assert "No hay ninguna cuenta" in nexo_cli.main(["correo", "recientes"])["error"]
    f = tmp_path / "correo.env"
    f.write_text("ana@gmail.com=abcdabcdabcdabcd\n", encoding="utf-8")
    monkeypatch.setattr(correo, "FICHERO", f)
    assert nexo_cli.main(["correo", "cuentas"]) == {"cuentas": ["ana@gmail.com"]}
    r = nexo_cli.main(["correo", "enviar", "--para", "luis@x.com", "--asunto", "Hola", "--texto", "Qué tal"])
    assert r["borrador"]["para"] == "luis@x.com" and "No enviado" in r["aviso"]
    assert "No conozco" in nexo_cli.main(["correo", "recientes", "--cuenta", "otra@gmail.com"])["error"]


def test_frase_de_correos_sin_leer():
    ult = [{"de": "Google <no-reply@accounts.google.com>", "asunto": "Alerta de seguridad"},
           {"de": "\"Rockstar Games\" <noreply@rockstargames.com>", "asunto": "Tu código"},
           {"de": "pepe@x.com", "asunto": ""}]
    assert correo.frase_no_leidos(0, []) == "No tienes correos sin leer."
    f = correo.frase_no_leidos(60, ult)
    assert f.startswith("Tienes 60 correos sin leer.") and "Google: «Alerta de seguridad»" in f
    assert "Rockstar Games: «Tu código»" in f and "pepe@x.com: sin asunto" in f
    assert correo.frase_no_leidos(1, ult[:1]).startswith("Tienes 1 correo sin leer.")
