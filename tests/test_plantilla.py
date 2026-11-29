from nexo import plantilla


def test_rellena_los_huecos_con_los_datos_del_cliente(tmp_path):
    base = tmp_path / "instrucciones.md"
    base.write_text("Speak {{LANGUAGE}}. City: {{CITY}}. Folders:\n{{FOLDERS}}\nBrowser: {{BROWSER}}. Word: {{HOTWORD}}.",
                    encoding="utf-8")
    cfg = {"idioma": "es", "ciudad": {"nombre": "Sevilla"}, "palabra": "nexo", "navegador": "Chrome",
           "carpetas": {"escritorio": "C:/Users/x/Desktop", "documentos": "C:/Users/x/Documents"}}
    salida = tmp_path / "datos" / "instrucciones.md"
    plantilla.generar(cfg, base, salida)
    t = salida.read_text(encoding="utf-8")
    assert "Speak Spanish" in t and "City: Sevilla" in t and "Chrome" in t and "Word: Nexo" in t
    assert "- Desktop: C:/Users/x/Desktop" in t and "- Documents: C:/Users/x/Documents" in t
    assert "{{" not in t


def test_sin_ciudad_ni_navegador_quedan_neutros(tmp_path):
    base = tmp_path / "i.md"
    base.write_text("{{CITY}}|{{BROWSER}}|{{LANGUAGE}}", encoding="utf-8")
    salida = tmp_path / "o.md"
    plantilla.generar({"idioma": "en"}, base, salida)
    assert salida.read_text(encoding="utf-8") == "(not set)|the default browser|English"


def test_la_plantilla_del_producto_no_lleva_datos_personales():
    from pathlib import Path
    t = (Path(__file__).parent.parent / "instrucciones.md").read_text(encoding="utf-8")
    for prohibido in ["Natal", "SEMP", "Disco C", "F:\\", "REAPER", "rekordbox", "TeraBox", "Kodi 21", "CEP", "CPF"]:
        assert prohibido not in t, prohibido
