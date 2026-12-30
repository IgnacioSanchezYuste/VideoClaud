"""Los colores que entran son los que salen: clips de móvil (también en HDR y tumbados, como los guarda un iPhone), de cámara antigua y de pantalla, fotos y lo que dibuja la página.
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
MOVILES = {"iphone": ("hlg", "arib-std-b67"), "android": ("pq", "smpte2084")}
NADA = {"lut": "cine", "fuerza": 0, "halo": 0, "vineta": 0}  # pasa por todo el camino del color sin cambiar nada


def casos() -> list[dict]:
    clip = lambda n, **k: {"clip": f"{n}.mp4", "de": 0, "a": 1.0, "audio": False, "look": NADA, **k}
    return [{"imagen": "carta.png", "dura": 0.8, "look": False}, {"imagen": "carta.jpg", "dura": 0.8, "look": NADA, "encuadre": {"zoom": [1, 1.01]}}, *(clip(n) for n in CLIPS), clip("hd", entra="fundido"), *(clip(n) for n in MOVILES)]


def en_hdr(rgb: np.ndarray, curva: str) -> np.ndarray:
    """Un color de siempre como lo grabaría un móvil en HDR, con el blanco a 203 nits."""
    luz = np.clip(rgb, 0, 1) ** 2.4 @ np.array([[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0114], [0.0164, 0.0880, 0.8956]]).T * 203
    if curva == "pq":
        p = (luz / 10_000) ** 0.1593017578125
        return ((0.8359375 + 18.8515625 * p) / (1 + 18.6875 * p)) ** 78.84375
    luz = luz / 1000
    e = np.clip(luz * np.maximum(luz @ [0.2627, 0.6780, 0.0593], 1e-9)[:, None] ** (1 / 1.2 - 1), 0, 1)
    return np.where(e <= 1 / 12, np.sqrt(3 * e), 0.17883277 * np.log(np.maximum(12 * e - 0.28466892, 1e-9)) + 0.55991073)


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
        rgb = np.array([[int(c[j:j + 2], 16) for j in (1, 3, 5)] for c in CARTA], float)
        espero = {f"{n}.mp4": medios._de_hdr(en_hdr(rgb / 255, curva), curva) * 255 for n, (curva, _) in MOVILES.items()}
        for n, (curva, trc) in MOVILES.items():  # se graban tumbados y con una nota que dice cuánto hay que girarlos
            x = np.rot90(np.kron((en_hdr(rgb / 255, curva).reshape(4, 3, 3) * 65535).round().astype("<u2"), np.ones((480, 360, 1), "<u2")), 1)
            corre(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", "1920x1080", "-r", 30, "-i", "-", "-vf", f"scale=out_color_matrix=bt2020:out_range=tv:{medios.JUSTO},format=yuv420p10le,setparams=colorspace=bt2020nc:color_primaries=bt2020:color_trc={trc}:range=tv",
                   "-c:v", "libx265", "-preset", "ultrafast", "-crf", 4, "-x265-params", "log-level=error", "-tag:v", "hvc1", "-colorspace", "bt2020nc", "-color_primaries", "bt2020", "-color_trc", trc, "-color_range", "tv", en / "tumbado.mov"],
                  entrada=np.ascontiguousarray(x).tobytes() * 40)
            ffmpeg("-display_rotation", -90, "-i", en / "tumbado.mov", "-c", "copy", en / f"{n}.mp4")
            (en / "tumbado.mov").unlink()
        ps = casos()
        escribe(en / "montaje.json", {"id": v, "titulo": "Colores", "estilo": "impacto", "look": {"grano": 0}, "subtitulos": False, "musica": False, "efectos": False, "planos": ps})
        f = montar.monta(v, rapido=True)
        mal = 0
        for p in comun.lee(comun.sitio().obra(v) / "linea.json")["planos"]:
            t = p["en"] + (0.12 if ps[p["n"] - 1].get("entra") else (p["fin"] - p["en"]) / 2)  # la que entra con una transición, justo en medio: ahí dibuja la página
            crudo = corre(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", 1, "-vf", f"scale=54:96:in_color_matrix=bt709:in_range=tv:out_range=pc:{medios.JUSTO},format=rgb24", "-f", "rawvideo", "-"]).stdout
            x = np.frombuffer(crudo, np.uint8).reshape(96, 54, 3).astype(float)
            que = ps[p["n"] - 1].get("clip") or ps[p["n"] - 1].get("imagen")
            debe = espero.get(que, rgb)
            peor = max((float(np.abs(x[i // 3 * 24 + 8:i // 3 * 24 + 16, i % 3 * 18 + 6:i % 3 * 18 + 12].mean((0, 1)) - debe[i]).max()), c) for i, c in enumerate(CARTA))
            vale = 24 if que in espero else 7  # en HDR, los colores más puros se salen de lo que da una pantalla normal
            print(f"{'✓' if peor[0] < vale else '✗'} {que}{' con transición' if ps[p['n'] - 1].get('entra') else ''}: el que más cambia, {peor[1]}, {peor[0]:.0f} de 255")
            mal += peor[0] >= vale
        return mal
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(bool(main()))
