"""El WhatsApp de NexoControl en el programa del cliente: si está unido, «mándamelo» sale por el número de NexoControl."""
import base64

from nexo import secreto, whatsapp_nexo as wn


class Servidor:
    def __init__(self, unido=False, caido=False):
        self.unido, self.caido, self.pedidas = unido, caido, []

    def __call__(self, url, datos):
        self.pedidas.append((url, datos))
        if self.caido:
            raise OSError("sin red")
        que = url.rsplit("/", 1)[-1]
        if que == "estado":
            return {"disponible": True, "unido": self.unido}
        if que == "codigo":
            return {"codigo": "NEXO-ABCDEF", "enlace": "https://wa.me/5584000000000?text=x"}
        if que == "enviar":
            return {"ok": True} if self.unido else {"error": "Primero conecta tu WhatsApp"}
        return {"ok": True}


class Escritorio:
    def __init__(self):
        self.llamadas = []

    def enviar(self, texto, destino="yo"):
        self.llamadas.append(("texto", texto, destino))
        return {"hecho": "escritorio"}

    def enviar_archivo(self, ruta, destino="yo", pie=""):
        self.llamadas.append(("archivo", ruta, destino))
        return {"hecho": "escritorio"}


def central(tmp_path, servidor, idioma="es"):
    return wn.WhatsappNexo({"pro_servidor": "https://pro.ejemplo.com/", "idioma": idioma}, tmp_path, pedir=servidor)


def test_el_secreto_va_en_la_caja_cifrada_y_no_cambia(tmp_path):
    s = Servidor()
    c = central(tmp_path, s)
    c.estado(fresco=True)
    c.estado(fresco=True)
    assert s.pedidas[0][0] == "https://pro.ejemplo.com/whatsapp/estado"
    assert s.pedidas[0][1]["secreto"] == s.pedidas[1][1]["secreto"] == secreto.leer(wn.NOMBRE)
    assert len(s.pedidas[0][1]["instalacion"]) == 32


def test_conectar_da_el_enlace_de_wa_me(tmp_path):
    s = Servidor()
    r = central(tmp_path, s, "pt").conectar()
    assert r == {"enlace": "https://wa.me/5584000000000?text=x"} and s.pedidas[0][1]["idioma"] == "pt"


def test_unido_manda_por_nexo_y_si_no_por_el_ordenador(tmp_path):
    foto = tmp_path / "foto.png"
    foto.write_bytes(b"\x89PNG")
    s, e = Servidor(unido=True), Escritorio()
    m = wn.Mensajero(central(tmp_path, s), e)
    assert "hecho" in m.enviar_archivo(str(foto), pie="hola") and not e.llamadas
    url, datos = s.pedidas[-1]
    assert url.endswith("/whatsapp/enviar") and base64.b64decode(datos["archivo"]) == b"\x89PNG" and datos["nombre"] == "foto.png"
    s2, e2 = Servidor(unido=False), Escritorio()
    wn.Mensajero(central(tmp_path, s2), e2).enviar("hola")
    assert e2.llamadas == [("texto", "hola", "yo")]


def test_otro_destino_o_servidor_caido_van_por_el_ordenador(tmp_path):
    s, e = Servidor(unido=True), Escritorio()
    m = wn.Mensajero(central(tmp_path, s), e)
    m.enviar("hola", destino="34600000000")
    assert e.llamadas == [("texto", "hola", "34600000000")]
    e2 = Escritorio()
    wn.Mensajero(central(tmp_path, Servidor(caido=True)), e2).enviar("hola")
    assert e2.llamadas == [("texto", "hola", "yo")]


def test_sin_servidor_configurado_nunca_esta_unido(tmp_path):
    c = wn.WhatsappNexo({}, tmp_path)
    assert c.estado(fresco=True) == {"disponible": False, "unido": False}
    assert "error" in c.conectar()


def test_archivo_demasiado_grande(tmp_path, monkeypatch):
    monkeypatch.setattr(wn, "MAX_ARCHIVO", 3)
    f = tmp_path / "a.png"
    f.write_bytes(b"1234")
    assert "8 MB" in central(tmp_path, Servidor(unido=True)).enviar_archivo(str(f))["error"]


def test_el_estado_no_se_pregunta_a_cada_rato(tmp_path):
    s = Servidor(unido=True)
    ahora = [0.0]
    c = wn.WhatsappNexo({"pro_servidor": "https://p"}, tmp_path, pedir=s, reloj=lambda: ahora[0])
    for _ in range(5):
        c.unido()
    assert len(s.pedidas) == 1
    ahora[0] += wn.GUARDAR + 1
    c.unido()
    assert len(s.pedidas) == 2
