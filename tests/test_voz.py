from nexo import config, voz


def test_quita_formato_emojis_y_rutas():
    assert voz.limpiar_para_voz(r"**Hola** 😀 `C:\x`") == "Hola"


def test_quita_bloques_de_codigo_y_enlaces():
    t = "Listo.\n```\nrm x\n```\nMira [la web](https://a.b/c) o https://x.y/z ya."
    assert voz.limpiar_para_voz(t) == "Listo. Mira la web o ya."


def test_ruta_de_windows_suelta_se_quita():
    assert voz.limpiar_para_voz(r"Abierto D:\Mis Archivos\foto.jpg en Photoshop.") == "Abierto en Photoshop."


async def test_decir_con_lector_cerrado_devuelve_false(tmp_path):
    cfg = config.cargar(tmp_path / "no.json")
    cfg["lector_url"] = "http://127.0.0.1:9/decir"
    assert await voz.decir("hola", cfg) is False


async def test_decir_texto_vacio_no_manda_nada(tmp_path):
    cfg = config.cargar(tmp_path / "no.json")
    cfg["lector_url"] = "http://127.0.0.1:9/decir"
    assert await voz.decir("😀", cfg) is False


async def test_sintetizar_con_elvira_da_un_mp3():
    mp3 = await voz.sintetizar("Hola, soy **Nexo**.", "es-ES-ElviraNeural")
    assert mp3 and len(mp3) > 2000 and (mp3[:3] == b"ID3" or mp3[0] == 0xFF)


async def test_sintetizar_texto_vacio_no_hace_nada():
    assert await voz.sintetizar("😀", "es-ES-ElviraNeural") is None


async def test_sin_lector_habla_por_los_altavoces(monkeypatch):
    from nexo import voz
    sonado = []

    async def falso_sintetizar(texto, nombre_voz, idioma=None):
        return b"MP3" + texto.encode()

    monkeypatch.setattr(voz, "sintetizar", falso_sintetizar)
    monkeypatch.setattr(voz, "reproducir_mp3", lambda datos: sonado.append(datos))
    ok = await voz.decir("Hola, **qué tal**", {"lector_url": "", "voz_movil": "es-ES-ElviraNeural"})
    assert ok is True and sonado == [b"MP3" + "Hola, qué tal".encode()]
