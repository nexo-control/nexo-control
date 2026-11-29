"""Lo que Nexo dice por su cuenta (tiempo, alarmas, correos) sale en el idioma del cliente."""
import pytest

from nexo import agenda, correo, tiempo

DATOS = {"current": {"temperature_2m": 27.2, "weather_code": 0},
         "daily": {"temperature_2m_max": [31], "temperature_2m_min": [18], "precipitation_probability_max": [10]}}


@pytest.mark.parametrize("idioma,trozos", [
    ("es", ["En Lisboa ahora hace 27 grados, despejado", "máxima de 31", "10 % de probabilidad de lluvia"]),
    ("en", ["In Lisboa it's 27 degrees now, clear", "high of 31", "10 % chance of rain"]),
    ("pt", ["Em Lisboa agora faz 27 graus, céu limpo", "máxima de 31", "10 % de chance de chuva"]),
])
def test_tiempo_en_cada_idioma(idioma, trozos):
    f = tiempo.frase(DATOS, "Lisboa", idioma)
    assert all(t in f for t in trozos), f


@pytest.mark.parametrize("idioma,tipo,texto,esperado", [
    ("es", "alarma", "", "¡Es la hora de tu alarma!"),
    ("en", "alarma", "", "It's time for your alarm!"),
    ("pt", "temporizador", "pizza", "O temporizador acabou: pizza."),
    ("en", "recordatorio", "call Ana", "Reminder: call Ana."),
])
def test_avisos_de_agenda_en_cada_idioma(idioma, tipo, texto, esperado):
    assert agenda.frase({"tipo": tipo, "texto": texto}, idioma) == esperado


def test_correos_sin_leer_en_cada_idioma():
    ultimos = [{"de": "Ana <ana@x.com>", "asunto": "Hola"}]
    assert correo.frase_no_leidos(0, [], "en") == "You have no unread emails."
    assert correo.frase_no_leidos(1, ultimos, "en") == "You have 1 unread email. The latest, Ana: “Hola”."
    assert correo.frase_no_leidos(2, ultimos, "pt").startswith("Você tem 2 e-mails não lidos.")
    assert correo.frase_no_leidos(1, ultimos) == "Tienes 1 correo sin leer. El último, Ana: «Hola»."


def test_avisos_del_ordenador_en_cada_idioma():
    from nexo import analisis, config
    u = config.cargar()["umbrales"]
    datos = {"temperaturas": {"reciente": True, "cpu": 99, "gpu": 30, "discos": {}}, "ram_uso": 99,
             "discos": [{"letra": "C", "pct_libre": 1, "libre_gb": 2.0}], "dias_encendido": 40}
    extra = {"temporales_gb": 50, "papelera_gb": 50}
    en = " | ".join(a["texto"] for a in analisis.analizar(datos, extra, u, "en"))
    pt = " | ".join(a["texto"] for a in analisis.analizar(datos, extra, u, "pt"))
    for trozo in ["Processor at 99 °C", "Disk C: only 2.0 GB free (1 %)", "Memory at 99 %", "Temporary files: 50.0 GB",
                  "Recycle Bin takes up 50.0 GB", "40 days without restarting"]:
        assert trozo in en, (trozo, en)
    for trozo in ["Processador a 99 °C", "Memória em 99 %", "Arquivos temporários: 50.0 GB", "40 dias sem reiniciar"]:
        assert trozo in pt, (trozo, pt)
    assert analisis.analizar({"temperaturas": {"reciente": True}, "ram_uso": 1}, {}, u, "en")[0]["texto"] == "All good"
