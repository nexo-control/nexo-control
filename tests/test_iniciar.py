"""Apagar solo apaga el Nexo de esta carpeta (en un PC puede haber más de uno: el del dueño y una copia de prueba)."""
import importlib.util
from pathlib import Path

RUTA = Path(__file__).parent.parent / "iniciar.pyw"
spec = importlib.util.spec_from_loader("iniciar", loader=None)
iniciar = importlib.util.module_from_spec(spec)
iniciar.__file__ = str(RUTA)
exec(compile(RUTA.read_text(encoding="utf-8"), str(RUTA), "exec"), iniciar.__dict__)


def test_apagar_solo_mira_los_procesos_de_su_carpeta(tmp_path):
    orden = iniciar.orden_apagar(tmp_path / "Mi Nexo")
    assert "ExecutablePath" in orden and str(tmp_path / "Mi Nexo" / ".venv") in orden
    assert "-m nexo" not in orden  # ya no basta con que la línea de órdenes diga «-m nexo»


def test_apagar_escapa_las_comillas_de_la_ruta(tmp_path):
    orden = iniciar.orden_apagar(Path("C:/Users/O'Neil/Nexo"))
    assert "O''Neil" in orden


def _lanzados(monkeypatch, argv):
    lanzados = []
    monkeypatch.setattr(iniciar.sys, "argv", ["iniciar.pyw", *argv])
    monkeypatch.setattr(iniciar, "responde", lambda url: True)
    monkeypatch.setattr(iniciar.config, "cargar", lambda: {"puerto": 47400})
    monkeypatch.setattr(iniciar, "navegador", lambda: "C:/chrome.exe")
    monkeypatch.setattr(iniciar.subprocess, "Popen", lambda args, **k: lanzados.append(args))
    monkeypatch.setattr(iniciar.os, "startfile", lambda u: lanzados.append([u]), raising=False)
    iniciar.main()
    return lanzados


def test_al_encender_windows_no_abre_ventana(monkeypatch):
    # --oculto: el acceso de Inicio de Windows. Nexo se queda en los iconos ocultos; la pantalla se abre desde allí
    assert _lanzados(monkeypatch, ["--oculto"]) == []


def test_desde_el_menu_inicio_abre_la_pantalla(monkeypatch):
    assert _lanzados(monkeypatch, []) == [["C:/chrome.exe", "--app=http://127.0.0.1:47400/", "--start-maximized"]]
