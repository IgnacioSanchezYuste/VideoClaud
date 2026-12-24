"""Los dibujos del selector de transiciones: un bucle corto de cada una, entre dos planos de un clip.
Uso: pasos.py taller canal VIDEO clip a0,b0   (en VIDEO tiene que haber un clip con ese nombre)  →  editor/estudio/web/pasos/<id>.mp4"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import comun, montar  # noqa: E402
from nucleo.comun import APP, carpeta, codigo_de, escribe, ffmpeg, lee  # noqa: E402

taller, canal, video, clip, de = sys.argv[1:6]
comun.usa(Path(taller), canal)
a, b = map(float, de.split(","))
ids = list(montar.TRANSICIONES)
planos = []
for k in ids:
    planos += [{"clip": clip, "de": a, "a": a + 0.6, "encuadre": {"sigue": "cara"}}, {"clip": clip, "de": b, "a": b + 1.0, "entra": k, "encuadre": {"sigue": "cara"}}]
m = {"id": codigo_de(video), "titulo": "pasos", "estilo": "impacto", "subtitulos": False, "musica": False, "efectos": False, "planos": planos}
escribe(carpeta(video) / "montaje.json", m)
f = montar.monta(video, rapido=True)
l = lee(montar.sitio().obra(codigo_de(video)) / "linea.json")
sale = APP / "editor/estudio/web/pasos"
sale.mkdir(exist_ok=True)
for i, k in enumerate(ids):
    p, q = l["planos"][i * 2], l["planos"][i * 2 + 1]
    ffmpeg("-ss", f"{p['en'] + 0.02:.3f}", "-t", f"{q['fin'] - p['en'] - 0.04:.3f}", "-i", f, "-an", "-vf", "crop=iw:iw*4/3:0:ih*0.12,scale=180:240:flags=lanczos,fps=24", "-c:v", "libx264", "-preset", "veryslow", "-crf", 29, "-pix_fmt", "yuv420p", "-movflags", "+faststart", sale / f"{k}.mp4")
print(len(ids), "transiciones")
