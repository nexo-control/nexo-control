"""Prepara para la web los clips y fotos de los anuncios estilo Apple (fase 2 del rediseño, dic-2026).

    python herramientas/medios_web.py [carpeta_de_anuncios]

Por defecto lee C:/Proyectos/Oficina-Marketing/anuncios-apple/output/<anuncio>/<escena>.mp4 y .png y deja en docs/media/:
- <escena>.mp4 (H.264) y <escena>.webm (VP9): sin audio, 1080 px en el lado largo como mucho, < 3 MB por clip de 8 s.
- <escena>-480/960/1600.avif, .webp y .jpg: la foto de la escena en tres tamaños (para srcset) y como póster del vídeo.
Solo hace lo que falta (se puede lanzar otra vez cuando haya escenas nuevas). Al final dice qué escenas faltan.
"""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "docs" / "media"
ORIGEN = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("C:/Proyectos/Oficina-Marketing/anuncios-apple/output")
ANCHOS = (480, 960, 1600)
# Escenas que usa la web (las del JSON de la web y las del anuncio 4)
USADAS = ["A1_E01", "A1_E02", "A1_E03", "A1_E04", "A1_E05", "A2_E03", "A2_E04", "A2_E05", "A2_E06",
          "A3_E01", "A3_E02", "A3_E03", "A3_E04", "A3_E05", "A3_E06", "A3_E07"]


def ff(*args) -> bool:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        print("   ffmpeg:", r.stderr.strip()[-300:])
    return r.returncode == 0


def buscar(escena: str, ext: str) -> Path | None:
    return next(iter(ORIGEN.glob(f"*/{escena}.{ext}")), None)


def video(escena: str, mp4: Path) -> None:
    escala = "scale='if(gt(iw,ih),min(1080,iw),-2)':'if(gt(iw,ih),-2,min(1080,ih))',fps=30,setsar=1"
    h264, webm = DESTINO / f"{escena}.mp4", DESTINO / f"{escena}.webm"
    if not h264.exists():
        ff("-i", mp4, "-an", "-vf", escala, "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-maxrate", "2600k",
           "-bufsize", "5200k", "-pix_fmt", "yuv420p", "-movflags", "+faststart", h264)
    if not webm.exists():
        ff("-i", mp4, "-an", "-vf", escala, "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-row-mt", "1",
           "-deadline", "good", "-cpu-used", "4", webm)


def fotos(escena: str, png: Path) -> None:
    for ancho in ANCHOS:
        base = DESTINO / f"{escena}-{ancho}"
        esc = f"scale={ancho}:-2"
        if not base.with_suffix(".jpg").exists():
            ff("-i", png, "-vf", esc, "-q:v", "4", base.with_suffix(".jpg"))
        if not base.with_suffix(".webp").exists():
            ff("-i", png, "-vf", esc, "-c:v", "libwebp", "-quality", "78", base.with_suffix(".webp"))
        if not base.with_suffix(".avif").exists():
            ff("-i", png, "-vf", f"{esc},format=yuv420p", "-c:v", "libaom-av1", "-still-picture", "1", "-crf", "32",
               "-cpu-used", "6", base.with_suffix(".avif"))


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    faltan, hechas = [], []
    for escena in USADAS:
        png, mp4 = buscar(escena, "png"), buscar(escena, "mp4")
        if png:
            fotos(escena, png)
        if mp4:
            video(escena, mp4)
        (hechas if (png and mp4) else faltan).append(escena if (png or mp4) is None else f"{escena}{'' if png else ' (sin foto)'}{'' if mp4 else ' (sin vídeo)'}")
    estado = {e: {"video": (DESTINO / f"{e}.mp4").exists(), "foto": (DESTINO / f"{e}-960.jpg").exists()} for e in USADAS}
    (DESTINO / "estado.json").write_text(json.dumps(estado, indent=1), encoding="utf-8")
    pesos = [p.stat().st_size for p in DESTINO.glob("*.mp4")]
    print(f"Listas: {len(hechas)}. Faltan: {faltan or 'ninguna'}")
    if pesos:
        print(f"MP4: {len(pesos)} clips, el más pesado {max(pesos) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
