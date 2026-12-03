"""Guarda en ~/.jarvis/apis.env (cifrado con la cuenta de Windows) la clave que hay en el portapapeles, sin enseñarla,
y vacía el portapapeles.

    python herramientas/guardar_clave.py FAL_KEY

Solo dice cuántos caracteres tiene la clave guardada.
"""
import ctypes
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nexo import secreto  # noqa: E402

FICHERO = Path.home() / ".jarvis" / "apis.env"
NOMBRES = {"HF_KEY", "KIE_API_KEY", "GROQ_API_KEY", "DEEPGRAM_API_KEY", "HUGGINGFACE_TOKEN", "RUNWAYML_API_SECRET", "FAL_KEY", "FAL_MODELO", "ELEVENLABS_API_KEY", "GEMINI_API_KEY", "CREEM_API_KEY", "CREEM_API_KEY_TEST", "CREEM_LICENCIA_PRUEBA", "PAYPAL_CLIENT_ID", "PAYPAL_SECRET", "PAYPAL_LIVE_CLIENT_ID", "PAYPAL_LIVE_SECRET", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_AI_TOKEN", "BREVO_API_KEY", "ZEP_API_KEY", "POSTIZ_API_KEY", "FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "TIKTOK_CLIENT_ID", "TIKTOK_CLIENT_SECRET", "LINKEDIN_CLIENT_ID", "LINKEDIN_CLIENT_SECRET", "THREADS_APP_ID", "THREADS_APP_SECRET", "OPENROUTER_API_KEY", "NVIDIA_API_KEY", "TOGETHER_API_KEY", "ASSEMBLYAI_API_KEY", "CARTESIA_API_KEY", "SPEECHMATICS_API_KEY", "NEBIUS_API_KEY", "E2B_API_KEY", "RUNPOD_API_KEY", "RUNWARE_API_KEY", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET", "OVH_API_KEY", "CEREBRAS_API_KEY", "MISTRAL_API_KEY", "SCALEWAY_API_KEY", "SENTRY_DSN", "POSTHOG_API_KEY"}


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
    lineas = secreto.leer_texto(fichero).splitlines() if fichero.exists() else []
    lineas = [l for l in lineas if not l.split("=", 1)[0].strip() == nombre]
    lineas.append(f"{nombre} = {valor}")
    secreto.escribir_texto(fichero, "\n".join(lineas) + "\n")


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
