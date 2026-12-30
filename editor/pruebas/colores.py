"""Los colores que entran son los que salen: clips de móvil, de cámara antigua y de pantalla, fotos y lo que dibuja la página.
Uso: colores.py    (medio minuto; monta un vídeo corto en una carpeta de usar y tirar)"""
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from nucleo import canal, comun, medios, montar  # noqa: E402
from nucleo.comun import carpeta, corre, escribe, ffmpeg  # noqa: E402

CARTA = ["#ff0000", "#00a651", "#0047ff", "#ff7a45", "#c2381a", "#ffd400", "#7b2ff7", "#808080", "#ffffff", "#101010", "#e8c1a0", "#00c2c2"]
CLIPS = {"hd": ("bt709", "tv", "yuv420p", "bt709"), "antiguo": ("bt601", "tv", "yuv420p", "smpte170m"), "pantalla": ("bt709", "pc", "yuvj420p", "bt709"), "sin_etiqueta": ("bt709", "tv", "yuv420p", None)}
NADA = {"lut": "cine", "fuerza": 0, "halo": 0, "vineta": 0}  # pasa por todo el camino del color sin cambiar nada


def casos() -> list[dict]:
    clip = lambda n, **k: {"clip": f"{n}.mp4", "de": 0, "a": 1.0, "audio": False, "look": NADA, **k}
    return [{"imagen": "carta.png", "dura": 0.8, "look": False}, {"imagen": "carta.jpg", "dura": 0.8, "look": NADA, "encuadre": {"zoom": [1, 1.01]}}, *(clip(n) for n in CLIPS), clip("hd", entra="fundido")]


def main() -> int:
    d = Path(tempfile.mkdtemp())
    try:
        comun.usa(d, "colores")
        canal.abre_canal("colores", nuevo=True)
        v = canal.nuevo("Carta de colores")
        en = carpeta(v)
        im = Image.new("RGB", (1080, 1920))
        for i, c in enumerate(CARTA):
            im.paste(Image.new("RGB", (360, 480), c), (i % 3 * 360, i // 3 * 480))
        im.save(en / "carta.png")
        im.save(en / "carta.jpg", quality=97, subsampling=0)
        for n, (matriz, rango, formato, dice) in CLIPS.items():
            ffmpeg("-loop", 1, "-framerate", 30, "-t", 2, "-i", en / "carta.png", "-vf", f"scale=out_color_matrix={matriz}:out_range={rango}:{medios.JUSTO},format={formato}", "-c:v", "libx264", "-preset", "veryfast", "-crf", 6,
                   *(["-colorspace", dice, "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", rango] if dice else []), en / f"{n}.mp4")
        ps = casos()
        escribe(en / "montaje.json", {"id": v, "titulo": "Colores", "estilo": "impacto", "look": {"grano": 0}, "subtitulos": False, "musica": False, "efectos": False, "planos": ps})
        f = montar.monta(v, rapido=True)
        mal = 0
        for p in comun.lee(comun.sitio().obra(v) / "linea.json")["planos"]:
            t = p["en"] + (0.12 if ps[p["n"] - 1].get("entra") else (p["fin"] - p["en"]) / 2)  # la que entra con una transición, justo en medio: ahí dibuja la página
            crudo = corre(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", 1, "-vf", f"scale=54:96:in_color_matrix=bt709:in_range=tv:out_range=pc:{medios.JUSTO},format=rgb24", "-f", "rawvideo", "-"]).stdout
            x = np.frombuffer(crudo, np.uint8).reshape(96, 54, 3).astype(float)
            peor = max((float(np.abs(x[i // 3 * 24 + 8:i // 3 * 24 + 16, i % 3 * 18 + 6:i % 3 * 18 + 12].mean((0, 1)) - [int(c[j:j + 2], 16) for j in (1, 3, 5)]).max()), c) for i, c in enumerate(CARTA))
            que = ps[p["n"] - 1].get("clip") or ps[p["n"] - 1].get("imagen")
            print(f"{'✓' if peor[0] < 7 else '✗'} {que}{' con transición' if ps[p['n'] - 1].get('entra') else ''}: el que más cambia, {peor[1]}, {peor[0]:.0f} de 255")
            mal += peor[0] >= 7
        return mal
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(bool(main()))
