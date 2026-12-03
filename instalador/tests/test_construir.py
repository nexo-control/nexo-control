"""construir.py: el paquete de habilidades sale igual byte a byte y en GitHub Actions se usa uno bajado con su huella."""
import hashlib
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import construir  # noqa: E402


def test_poner_da_siempre_el_mismo_zip(tmp_path):
    huellas = []
    for i in range(2):
        z = tmp_path / f"{i}.zip"
        with zipfile.ZipFile(z, "w") as f:
            construir.poner(f, "a/b.txt", b"hola")
            construir.poner(f, "c.bin", b"\x00\x01")
        huellas.append(hashlib.sha256(z.read_bytes()).hexdigest())
    assert huellas[0] == huellas[1]


def test_cerebro_bajado_con_huella_buena(tmp_path):
    z = tmp_path / "cerebro.zip"
    z.write_bytes(b"contenido")
    huella = tmp_path / "cerebro.sha256"
    huella.write_text(hashlib.sha256(b"contenido").hexdigest() + "\n")
    assert construir.cerebro_comprobado(z, huella) == z


def test_cerebro_bajado_con_huella_mala_para(tmp_path):
    z = tmp_path / "cerebro.zip"
    z.write_bytes(b"cambiado")
    huella = tmp_path / "cerebro.sha256"
    huella.write_text(hashlib.sha256(b"contenido").hexdigest())
    with pytest.raises(SystemExit):
        construir.cerebro_comprobado(z, huella)
