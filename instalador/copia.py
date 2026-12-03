"""La copia de seguridad vive en el programa (nexo/copia_seguridad.py), que también la usa para «Restablecer».
Aquí solo se carga ese mismo módulo con el nombre de siempre, para que el instalador y sus pruebas no cambien."""
import sys
from pathlib import Path

_raiz = str(Path(__file__).resolve().parents[1])
if _raiz not in sys.path:
    sys.path.insert(0, _raiz)
from nexo import copia_seguridad as _copia  # noqa: E402

sys.modules[__name__] = _copia
