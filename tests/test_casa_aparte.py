"""Las pruebas nunca usan la carpeta personal de verdad ni cifran las claves del dueño."""
from pathlib import Path

from nexo import secreto
from tests.conftest import CASA_REAL


def test_ninguna_ruta_de_claves_apunta_a_la_casa_de_verdad():
    """Si esto falla, alguna prueba podría cifrar o borrar las claves de verdad de este ordenador."""
    from nexo import altas, correo, equipos, gastos, generadores, oficina, perfil, whatsapp
    for r in (altas.FICHERO, altas.APIS, correo.FICHERO, equipos.FICHERO, gastos.APIS, gastos.FIJOS,
              generadores.FICHERO, oficina.FICHERO, perfil.FICHERO, secreto.FICHERO, whatsapp.PERFIL):
        assert CASA_REAL / ".jarvis" not in Path(r).parents, r


def test_con_no_cifrar_las_claves_se_quedan_en_claro(tmp_path):
    """El PC del dueño lleva ~/.jarvis/no-cifrar: sus otros programas leen esas claves en claro."""
    (tmp_path / secreto.NO_CIFRAR).write_text("", encoding="utf-8")
    f = tmp_path / "apis.env"
    f.write_bytes(b"GROQ_API_KEY=abc\n")
    assert secreto.leer_texto(f) == "GROQ_API_KEY=abc\n"
    assert f.read_bytes() == b"GROQ_API_KEY=abc\n"  # no se ha cifrado al leer
    secreto.escribir_texto(f, "OTRA=1\n")
    assert f.read_bytes() == b"OTRA=1\n"  # ni al guardar


def test_sin_no_cifrar_se_cifra_como_siempre(tmp_path):
    f = tmp_path / "apis.env"
    f.write_bytes(b"GROQ_API_KEY=abc\n")
    assert secreto.leer_texto(f) == "GROQ_API_KEY=abc\n"
    assert f.read_bytes().startswith(secreto.MARCA)
