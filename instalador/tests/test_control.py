"""Paso 5: copiar el programa NexoControl, instalarlo con instalar.ps1 (escondido) y dejarlo en marcha."""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control  # noqa: E402


def zip_programa(tmp_path):
    z = tmp_path / "programa.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("iniciar.pyw", "print('nexo')")
        f.writestr("nexo/__init__.py", "")
        f.writestr("instalar.ps1", "# instalador")
    return z


class Lineas:
    def __init__(self, lineas, codigo=0):
        self.lineas, self.codigo, self.ordenes = lineas, codigo, []

    def __call__(self, orden, al_leer):
        self.ordenes.append(orden)
        for l in self.lineas:
            al_leer(l)
        return self.codigo


def test_copia_el_programa_sin_borrar_sus_datos_e_instala_en_su_idioma(tmp_path):
    destino = tmp_path / "Programs" / "NexoControl"
    (destino / "datos").mkdir(parents=True)
    (destino / "datos" / "memoria.json").write_text("suyo", encoding="utf-8")
    vistas = []
    lineas = Lineas(["== Python 3.12", "@@paquetes", "   OK  paquetes", "@@voz", "@@accesos", "@@terminado"])
    lanzados = []
    p = control.PasoControl(destino=destino, zip_programa=zip_programa(tmp_path), idioma="pt",
                            leer_lineas=lineas, lanzar=lanzados.append)
    p._al_cambiar = lambda: vistas.append(dict(p.estado()["fases"]))
    p.hacer()
    assert (destino / "iniciar.pyw").is_file() and (destino / "nexo" / "__init__.py").is_file()
    assert (destino / "datos" / "memoria.json").read_text(encoding="utf-8") == "suyo"
    orden = lineas.ordenes[0]
    assert "-Language" in orden and orden[orden.index("-Language") + 1] == "pt"
    assert "-NoLaunch" in orden and "-NoLogin" in orden and str(destino / "instalar.ps1") in " ".join(orden)
    e = p.estado()
    assert e["fases"] == {"copiar": "hecho", "paquetes": "hecho", "voz": "hecho", "accesos": "hecho", "arranque": "hecho"}
    assert e["terminado"] and not e["error"]
    assert lanzados == [[str(destino / ".venv" / "Scripts" / "pythonw.exe"), str(destino / "iniciar.pyw"), "--oculto"]]
    assert any(v["voz"] == "instalando" for v in vistas)  # se ve avanzar fase a fase


def test_si_instalar_falla_se_dice_que_fase_y_el_motivo(tmp_path):
    lineas = Lineas(["@@paquetes", "   ERROR  Falló la instalación de los paquetes de Python (mira instalar.log).",
                     "   Detalles en C:/x/instalar.log"], codigo=1)
    lanzados = []
    p = control.PasoControl(destino=tmp_path / "NC", zip_programa=zip_programa(tmp_path), idioma="es",
                            leer_lineas=lineas, lanzar=lanzados.append)
    p.hacer()
    e = p.estado()
    assert e["fases"]["paquetes"] == "fallo" and e["fases"]["voz"] == "pendiente"
    assert e["terminado"] and "paquetes de Python" in e["error"]
    assert lanzados == []


def test_volver_a_intentar_empieza_de_nuevo(tmp_path):
    lineas = Lineas(["@@paquetes"], codigo=1)
    p = control.PasoControl(destino=tmp_path / "NC", zip_programa=zip_programa(tmp_path), idioma="es",
                            leer_lineas=lineas, lanzar=lambda o: None)
    p.hacer()
    assert p.estado()["error"]
    lineas.lineas, lineas.codigo = ["@@paquetes", "@@voz", "@@accesos", "@@terminado"], 0
    p.hacer()
    assert p.estado()["fases"]["arranque"] == "hecho" and not p.estado()["error"]


def test_el_zip_no_se_sale_de_la_carpeta(tmp_path):
    z = tmp_path / "malo.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("../fuera.txt", "x")
    p = control.PasoControl(destino=tmp_path / "NC", zip_programa=z, idioma="es", leer_lineas=Lineas([]), lanzar=lambda o: None)
    p.hacer()
    assert not (tmp_path / "fuera.txt").exists() and p.estado()["fases"]["copiar"] == "fallo"


def test_deja_la_eleccion_de_los_datos_anonimos_para_el_programa(tmp_path):
    import json
    for elegido in (True, False):
        destino = tmp_path / f"NC-{elegido}"
        p = control.PasoControl(destino=destino, zip_programa=zip_programa(tmp_path), idioma="es",
                                leer_lineas=Lineas(["@@terminado"]), lanzar=lambda o: None, datos_anonimos=elegido)
        p.hacer()
        assert json.loads((destino / "privacidad.json").read_text(encoding="utf-8")) == {"datos_anonimos": elegido}
