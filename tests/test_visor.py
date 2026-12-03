"""El Visualizador: lo que Claude o Nexo mandan para que el usuario lo vea (web, proyecto, foto, PDF, vídeo)."""
import zipfile

import pytest

from nexo import visor


@pytest.fixture
def v(tmp_path):
    return visor.Visor(tmp_path / "visor")


def test_una_web(v):
    x = v.mostrar("https://example.com/precios", "Precios")
    assert x["tipo"] == "web" and x["url"] == "https://example.com/precios" and x["titulo"] == "Precios"
    assert v.lista()[0]["id"] == x["id"]


def test_una_foto_se_copia(v, tmp_path):
    foto = tmp_path / "logo.png"
    foto.write_bytes(b"\x89PNG\r\n\x1a\nxx")
    x = v.mostrar(str(foto))
    assert x["tipo"] == "imagen" and x["titulo"] == "logo.png"
    assert v.archivo(x["id"], "").read_bytes() == foto.read_bytes()
    foto.unlink()  # aunque se borre el original, se sigue viendo
    assert v.archivo(x["id"], "").is_file()


def test_un_proyecto_web_se_ve_entero_sin_salirse_de_su_carpeta(v, tmp_path):
    p = tmp_path / "web"
    (p / "css").mkdir(parents=True)
    (p / "index.html").write_text("<h1>Hola</h1>", encoding="utf-8")
    (p / "css" / "estilo.css").write_text("h1{}", encoding="utf-8")
    (tmp_path / "secreto.txt").write_text("no", encoding="utf-8")
    x = v.mostrar(str(p), "Mi web")
    assert x["tipo"] == "proyecto"
    assert v.archivo(x["id"], "").name == "index.html"
    assert v.archivo(x["id"], "css/estilo.css").read_text(encoding="utf-8") == "h1{}"
    assert v.archivo(x["id"], "../secreto.txt") is None
    assert v.archivo(x["id"], "..\\secreto.txt") is None


def test_carpeta_sin_index_no_vale(v, tmp_path):
    (tmp_path / "vacia").mkdir()
    assert "error" in v.mostrar(str(tmp_path / "vacia"))
    assert "error" in v.mostrar(str(tmp_path / "no-existe.png"))


def test_tipos_por_extension(v, tmp_path):
    for nombre, tipo in [("a.pdf", "pdf"), ("b.mp4", "video"), ("c.html", "html"), ("d.JPG", "imagen"), ("e.zip", "archivo")]:
        f = tmp_path / nombre
        f.write_bytes(nombre.encode())  # cada uno distinto: los iguales no se repiten
        assert v.mostrar(str(f))["tipo"] == tipo


def test_lo_ultimo_primero_y_con_tope(v):
    for i in range(visor.MAXIMO + 5):
        v.mostrar(f"https://example.com/{i}")
    lista = v.lista()
    assert len(lista) == visor.MAXIMO and lista[0]["url"].endswith(f"/{visor.MAXIMO + 4}")


def test_se_guarda_entre_reinicios_y_se_quita(v, tmp_path):
    x = v.mostrar("https://example.com")
    otro = visor.Visor(tmp_path / "visor")
    assert otro.lista()[0]["id"] == x["id"]
    assert otro.quitar(x["id"]) and otro.lista() == []


def test_para_whatsapp_un_proyecto_va_en_zip(v, tmp_path):
    p = tmp_path / "web"
    p.mkdir()
    (p / "index.html").write_text("<h1>Hola</h1>", encoding="utf-8")
    x = v.mostrar(str(p), "Mi web")
    z = v.para_whatsapp(x["id"])
    assert z["ruta"].endswith(".zip") and "index.html" in zipfile.ZipFile(z["ruta"]).namelist()
    w = v.mostrar("https://example.com", "Ejemplo")
    assert v.para_whatsapp(w["id"]) == {"texto": "Ejemplo: https://example.com"}
    assert "error" in v.para_whatsapp("no-existe")


def test_como_mucho_cinco_y_se_borran_los_ficheros_viejos(v, tmp_path):
    assert visor.MAXIMO == 5
    for i in range(7):
        f = tmp_path / f"foto{i}.png"
        f.write_bytes(b"\x89PNG" + bytes([i]) * 20)
        v.mostrar(str(f))
    assert len(v.lista()) == 5
    guardados = [p for p in (tmp_path / "visor").iterdir() if p.suffix == ".png"]
    assert len(guardados) == 5  # los dos más antiguos ya no ocupan sitio


def test_imagen_en_memoria_y_sin_repetir(v):
    jpg = b"\xff\xd8\xff" + b"captura" * 50
    x = v.mostrar_datos(jpg, ".jpg", "Lo que ha mirado Nexo")
    assert x["tipo"] == "imagen" and x["titulo"] == "Lo que ha mirado Nexo"
    assert v.mostrar_datos(jpg, ".jpg", "otra vez").get("repetida")  # la misma imagen no sale dos veces
    assert len(v.lista()) == 1


def test_el_mismo_fichero_no_sale_dos_veces(v, tmp_path):
    f = tmp_path / "a.png"
    f.write_bytes(b"\x89PNG" + b"x" * 40)
    v.mostrar(str(f))
    assert v.mostrar(str(f)).get("repetida")
    assert len(v.lista()) == 1


def test_enviar_no_falla_nunca(tmp_path, monkeypatch):
    monkeypatch.setattr(visor, "CARPETA", tmp_path / "visor")
    assert visor.enviar(tmp_path / "no-existe.png", "x") is None
    f = tmp_path / "b.jpg"
    f.write_bytes(b"\xff\xd8\xff" + b"y" * 40)
    assert visor.enviar(f, "Imagen de la IA")["titulo"] == "Imagen de la IA"
    assert visor.enviar(b"\xff\xd8\xff" + b"z" * 40, "Captura")["tipo"] == "imagen"
