"""Moverse rápido por cualquier programa: WhatsApp directo, abrir programas y esperar a que la pantalla cambie."""
import numpy as np

from nexo import abrir, vista, whatsapp


# --- WhatsApp por su enlace interno ---------------------------------------------------------------
def test_enlace_de_whatsapp_con_texto_y_numero_limpio():
    e = whatsapp.enlace("+55 84 9 1234-5678", "Hola, ¿qué tal? https://x.y/a?b=1&c=2")
    assert e.startswith("whatsapp://send?phone=5584912345678&text=")
    assert "%C2%BFqu%C3%A9" in e and "%26c%3D2" in e and " " not in e
    assert whatsapp.enlace("+34 600", "") == "whatsapp://send?phone=34600"  # solo abrir el chat


def test_numero_propio_del_perfil(tmp_path):
    p = tmp_path / "perfil.json"
    p.write_text('{"telefono_internacional": "+34 600 11 22 33"}', encoding="utf-8")
    assert whatsapp.numero("yo", p) == "34600112233"
    assert whatsapp.numero("+351 912 345 678", p) == "351912345678"
    assert whatsapp.numero("Ana", p) is None  # un nombre no es un número: lo busca Nexo a mano


# --- abrir programas sin Windows-MCP -------------------------------------------------------------
APPS = [{"Name": "WhatsApp Beta", "AppID": "5319275A.WhatsAppBeta_cv1g1gvanyjgm!App"},
        {"Name": "Calculadora", "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"},
        {"Name": "Brave", "AppID": "Brave"},
        {"Name": "Visual Studio Code", "AppID": "Microsoft.VisualStudioCode"}]


def test_elegir_programa_por_nombre_aproximado():
    assert abrir.elegir("whatsapp", APPS)["Name"] == "WhatsApp Beta"
    assert abrir.elegir("calculadora", APPS)["Name"] == "Calculadora"
    assert abrir.elegir("vs code", APPS)["Name"] == "Visual Studio Code"
    assert abrir.elegir("photoshop", APPS) is None


# --- esperar a que la pantalla cambie y se quede quieta (en vez de segundos fijos) ----------------
def test_espera_hasta_que_cambia_y_se_queda_quieta():
    a, b, c = np.zeros((4, 4)), np.ones((4, 4)) * 50, np.ones((4, 4)) * 90
    cuadros = iter([a, a, b, c, c, c, c, c, c])
    reloj = iter(x * 0.1 for x in range(100))
    r = vista.esperar_cambio(a, captura=lambda: next(cuadros), reloj=lambda: next(reloj), dormir=lambda s: None,
                             maximo=3, quieto=0.3)
    assert r["cambio"] is True and r["segundos"] < 2  # mucho antes del máximo (3 s)


def test_si_no_cambia_nada_no_espera_mas_del_maximo():
    a = np.zeros((4, 4))
    reloj = iter(x * 0.1 for x in range(100))
    r = vista.esperar_cambio(a, captura=lambda: a, reloj=lambda: next(reloj), dormir=lambda s: None, maximo=1.5,
                             quieto=0.3)
    assert r["cambio"] is False and r["segundos"] >= 1.5
