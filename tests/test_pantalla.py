from nexo import pantalla

MONITOR = {"left": 0, "top": 0, "width": 1920, "height": 1080}


def test_capturar_da_jpeg_mas_pequeno_que_la_pantalla():
    jpeg, ancho, alto = pantalla.capturar(ancho=960)
    assert jpeg[:2] == b"\xff\xd8" and ancho == 960 and 400 < alto < 1000
    assert len(jpeg) < 400_000


def test_de_relativo_a_pixeles():
    assert pantalla.a_pixeles(0.5, 0.5, MONITOR) == (960, 540)
    assert pantalla.a_pixeles(0, 0, {"left": -1920, "top": 0, "width": 1920, "height": 1080}) == (-1920, 0)
    assert pantalla.a_pixeles(1.7, -3, MONITOR) == (1919, 0)  # nunca fuera de la pantalla


def test_solo_teclas_permitidas():
    assert pantalla.tecla_valida("enter") and pantalla.tecla_valida("alt+tab")
    assert not pantalla.tecla_valida("ctrl+alt+delete") and not pantalla.tecla_valida("windows+r; rm")


def test_mover_poco_a_poco_sin_salir_de_la_pantalla():
    assert pantalla.nueva_posicion((100, 100), 10, -20, MONITOR) == (110, 80)
    assert pantalla.nueva_posicion((5, 5), -50, -50, MONITOR) == (0, 0)
    assert pantalla.nueva_posicion((1900, 1070), 500, 500, MONITOR) == (1919, 1079)


def test_captura_con_el_puntero_dibujado():
    jpeg, ancho, alto = pantalla.capturar(ancho=640, cursor=(320, 180))
    assert jpeg[:2] == b"\xff\xd8" and ancho == 640


def test_dibujar_puntero_cambia_la_imagen():
    from PIL import Image
    img = Image.new("RGB", (200, 100), "black")
    pantalla.dibujar_puntero(img, (50, 50), escala=1.0)
    assert img.getpixel((52, 56)) != (0, 0, 0)


def test_teclas_del_escritorio_remoto():
    for t in ["a", "z", "5", "f5", "enter", "ctrl+c", "ctrl+shift+esc", "alt+f4", "windows", "shift+tab", "page down",
              "ctrl+alt+t", "space", "left", "delete"]:
        assert pantalla.tecla_libre_valida(t), t
    for t in ["ctrl+alt+delete", "rm -rf", "ctrl+", "a+b+c+d+e", "", "windows+r; calc", "x" * 30]:
        assert not pantalla.tecla_libre_valida(t), t


def test_botones_del_raton_validos():
    assert pantalla.boton_valido("izquierdo") and pantalla.boton_valido("derecho") and pantalla.boton_valido("medio")
    assert not pantalla.boton_valido("cuarto")


def test_elegir_pantalla_solo_las_que_hay():
    n = pantalla.monitores()
    assert n >= 1
    pantalla.elegir(n + 5)
    assert pantalla.elegida() == 1
    pantalla.elegir(n)
    assert pantalla.elegida() == n
    pantalla.elegir(1)


def test_silenciar_es_una_tecla_valida():
    assert pantalla.tecla_valida("volume mute")
