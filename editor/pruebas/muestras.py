"""Los vídeos de muestra de los estilos: el primer montaje que enseña la guía de cada uno, hecho con el motor.

    python editor/pruebas/muestras.py [estilo…] [--fotos]     → editor/estilos/<id>/muestra.mp4, muestra.en.mp4 y muestra.jpg
    --fotos: solo una hoja para mirarlo, en editor/pruebas/salida/muestra_<id>.jpg
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "editor"))
from nucleo import canal, comun, ejemplo, medios, montar  # noqa: E402

SALIDA = Path(__file__).parent / "salida"


def prepara(estilo: str, idioma: str):
    guia = RAIZ / "editor/estilos" / estilo / "guia.md"
    m, escenas = ejemplo.montaje(estilo, idioma)
    codigo = f"V{list(sorted((RAIZ / 'editor/estilos').iterdir())).index(guia.parent) * 2 + (idioma == 'en') + 1:03d}"
    d = comun.sitio().videos / f"{codigo}-{estilo}-{idioma}"
    for f in (x for x in ejemplo.BANCO.iterdir() if x.suffix != ".json"):
        (d / "clips").mkdir(parents=True, exist_ok=True)
        if not (d / "clips" / f.name).exists():
            (d / "clips" / f.name).hardlink_to(f)
    if escenas:
        (d / "escenas").mkdir(exist_ok=True)
        for n, js in escenas.items():
            (d / "escenas" / n).write_text(js, "utf-8")
    comun.escribe(d / "montaje.json", m)
    return codigo, m


def fotos(estilo: str, idioma: str = "es", paso: float = 0.45, ancho: int = 300) -> Path:
    from PIL import Image
    codigo, m = prepara(estilo, idioma)
    total = montar.compone(codigo, m)["total"]
    ims = [Image.open(x).convert("RGB") for x in montar.foto(codigo, [round(0.15 + i * paso, 2) for i in range(int((total - 0.2) / paso) + 1)], ancho, m)]
    w, h = ims[0].size
    cols = 9
    hoja = Image.new("RGB", (cols * (w + 6), -(-len(ims) // cols) * (h + 6)), "#555")
    for i, x in enumerate(ims):
        hoja.paste(x, (i % cols * (w + 6), i // cols * (h + 6)))
    SALIDA.mkdir(exist_ok=True)
    f = SALIDA / f"muestra_{estilo}{'' if idioma == 'es' else '_en'}.jpg"
    hoja.save(f, quality=84)
    print(f, f"{total:.1f} s", len(ims))
    return f


def hace(estilo: str) -> None:
    for idioma in ("es", "en"):
        codigo, m = prepara(estilo, idioma)
        v = montar.monta(codigo)
        sale = RAIZ / "editor/estilos" / estilo / ("muestra.mp4" if idioma == "es" else "muestra.en.mp4")
        comun.ffmpeg("-i", v, "-vf", "scale=540:-2:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", 27, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "72k", "-movflags", "+faststart", sale)
        if idioma == "es":
            comun.ffmpeg("-ss", (m.get("portada") or {}).get("en", medios.datos(v)["dura"] * 0.3), "-i", v, "-frames:v", 1, "-vf", f"scale=540:-2:{medios.EN_JPG}", "-q:v", 4, sale.with_name("muestra.jpg"))
        print(f"✓ {estilo} {idioma} · {medios.datos(v)['dura']:.1f} s · {sale.stat().st_size / 1e3:.0f} KB", flush=True)


if __name__ == "__main__":
    import os
    ids = [x for x in sys.argv[1:] if x[0] != "-"] or [d.name for d in sorted((RAIZ / "editor/estilos").iterdir()) if (d / "guia.md").exists()]
    t = Path(os.environ.get("VC_MUESTRAS", SALIDA / "taller"))
    comun.usa(t, "muestras")
    if not (t / "canales/muestras").exists():
        canal.abre_canal("muestras", True)
        comun.usa(t, "muestras")
    for i in ids:
        fotos(i, "en" if "--en" in sys.argv else "es") if "--fotos" in sys.argv else hace(i)
