"""Guarda en ~/.jarvis/apis.env la clave que hay en el portapapeles, sin enseñarla, y vacía el portapapeles.

    python herramientas/guardar_clave.py FAL_KEY

Solo dice cuántos caracteres tiene la clave guardada.
"""
import ctypes
import sys
from pathlib import Path

FICHERO = Path.home() / ".jarvis" / "apis.env"
NOMBRES = {"HF_KEY", "KIE_API_KEY", "GROQ_API_KEY", "DEEPGRAM_API_KEY", "HUGGINGFACE_TOKEN", "RUNWAYML_API_SECRET", "FAL_KEY", "FAL_MODELO", "ELEVENLABS_API_KEY", "GEMINI_API_KEY", "CREEM_API_KEY", "CREEM_API_KEY_TEST", "CREEM_LICENCIA_PRUEBA", "PAYPAL_CLIENT_ID", "PAYPAL_SECRET", "PAYPAL_LIVE_CLIENT_ID", "PAYPAL_LIVE_SECRET", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_AI_TOKEN"}


def portapapeles(vaciar: bool = False) -> str:
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetClipboardData.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not u.OpenClipboard(None):
        return ""
    try:
        h = u.GetClipboardData(13)  # texto
        texto = ""
        if h:
            p = k.GlobalLock(h)
            texto = ctypes.wstring_at(p) if p else ""
            k.GlobalUnlock(h)
        if vaciar:
            u.EmptyClipboard()
        return texto.strip()
    finally:
        u.CloseClipboard()


def guardar(nombre: str, valor: str, fichero: Path = FICHERO) -> None:
    fichero.parent.mkdir(parents=True, exist_ok=True)
    lineas = fichero.read_text(encoding="utf-8").splitlines() if fichero.exists() else []
    lineas = [l for l in lineas if not l.split("=", 1)[0].strip() == nombre]
    lineas.append(f"{nombre} = {valor}")
    fichero.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(args: list) -> None:
    if len(args) != 1 or args[0] not in NOMBRES:
        print(f"Uso: guardar_clave.py <{'|'.join(sorted(NOMBRES))}>")
        sys.exit(1)
    valor = portapapeles(vaciar=True)
    if len(valor) < 8 or " " in valor or "\n" in valor:
        print("En el portapapeles no hay una clave válida (copia la clave con el botón de copiar de la web).")
        sys.exit(1)
    guardar(args[0], valor)
    print(f"{args[0]} guardada ({len(valor)} caracteres). Portapapeles vaciado.")


if __name__ == "__main__":
    main(sys.argv[1:])
