from nexo import bandeja


def test_textos_en_los_tres_idiomas():
    for i in ("es", "en", "pt"):
        assert set(bandeja.menu_textos(i)) == {"abrir", "mostrar", "esconder", "salir", "titulo"}
    assert bandeja.menu_textos("fr") == bandeja.TEXTOS["en"]


def test_si_vscode_ya_estaba_abierto_no_se_toca(monkeypatch):
    abiertos = []
    monkeypatch.setattr(bandeja, "ventanas_vscode", lambda: [{"hwnd": 1, "escondida": False}])
    monkeypatch.setattr(bandeja.subprocess, "Popen", lambda *a, **k: abiertos.append(a))
    bandeja.vscode_escondido(espera=0)
    assert abiertos == []


def test_esconder_y_mostrar_solo_lo_que_toca(monkeypatch):
    hechos = []
    monkeypatch.setattr(bandeja, "ventanas_vscode", lambda: [{"hwnd": 1, "escondida": False}, {"hwnd": 2, "escondida": True}])
    monkeypatch.setattr(bandeja.ventanas, "esconder", lambda h: hechos.append(("esconder", h)))
    monkeypatch.setattr(bandeja.ventanas, "mostrar", lambda h: hechos.append(("mostrar", h)))
    assert bandeja.esconder_vscode() == 1 and bandeja.mostrar_vscode() == 1
    assert hechos == [("esconder", 1), ("mostrar", 2)]


def test_abrir_la_pantalla_como_app(monkeypatch):
    lanzados = []
    monkeypatch.setattr(bandeja, "chrome", lambda: "C:/chrome.exe")
    monkeypatch.setattr(bandeja.subprocess, "Popen", lambda args, **k: lanzados.append(args))
    bandeja.abrir_pantalla(47400)
    assert lanzados[0][:3] == ["C:/chrome.exe", "--app=http://127.0.0.1:47400/", "--start-maximized"]


def test_la_pantalla_se_abre_en_un_chrome_propio_que_no_se_frena(monkeypatch, tmp_path):
    """Tapada por VS Code tiene que seguir avisando de que está abierta (si no, hablan Nexo y el Lector a la vez)."""
    from nexo import bandeja
    lanzado = []
    monkeypatch.setattr(bandeja, "chrome", lambda: "chrome.exe")
    monkeypatch.setattr(bandeja.subprocess, "Popen", lambda args, **k: lanzado.append(args))
    bandeja.abrir_pantalla(47400, perfil=tmp_path / "perfil")
    args = lanzado[0]
    assert "--app=http://127.0.0.1:47400/" in args
    assert f"--user-data-dir={tmp_path / 'perfil'}" in args
    for f in ("--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
              "--disable-background-timer-throttling", "--autoplay-policy=no-user-gesture-required"):
        assert f in args
