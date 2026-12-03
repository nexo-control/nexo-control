"""Ninguna prueba toca los secretos de verdad de este ordenador: la caja cifrada va a una carpeta temporal.

La carpeta personal entera (Path.home(), y con ella ~/.jarvis) se cambia por una temporal ANTES de cargar nada de
nexo: el 03-dic una prueba leyó el apis.env de verdad del dueño, lo cifró y su Nexo dejó de arrancar."""
import os
import tempfile
from pathlib import Path

if "NEXO_CASA_REAL" not in os.environ:  # una sola vez, aunque este fichero se cargue dos veces
    os.environ["NEXO_CASA_REAL"] = str(Path.home())
    os.environ["USERPROFILE"] = os.environ["HOME"] = tempfile.mkdtemp(prefix="nexo-pruebas-casa-")
CASA_REAL = Path(os.environ["NEXO_CASA_REAL"])
assert Path.home() != CASA_REAL

import pytest  # noqa: E402

from nexo import secreto


@pytest.fixture(autouse=True)
def _caja_cifrada_aparte(tmp_path, monkeypatch):
    monkeypatch.setattr(secreto, "FICHERO", tmp_path / "secretos-prueba.dat")


@pytest.fixture(autouse=True)
def _visualizador_aparte(tmp_path, monkeypatch):
    """Lo que llega solo al Visualizador va a una carpeta temporal en las pruebas."""
    from nexo import visor
    monkeypatch.setattr(visor, "CARPETA", tmp_path / "visor-prueba")
