"""Ojos: dónde están las caras de un clip, qué es persona y qué es fondo, y recortar objetos de fotos. Todo en local."""
from __future__ import annotations

import os
import shutil
import tempfile
import threading
import urllib.request
from pathlib import Path

import numpy as np

from . import medios
from .comun import APP, FPS, Fallo, a_medias, acaba, corre, di, escribe, ffmpeg, huella, huella_archivo, lee, modelos, sitio

_G, _R = "https://storage.googleapis.com/mediapipe-models", "https://github.com/danielgatis/rembg/releases/download/v0.0.0"
MODELOS = {  # todos Apache-2.0: se pueden usar en algo de pago
    "blaze_face_full_range.tflite": f"{_G}/face_detector/blaze_face_full_range/float16/latest/blaze_face_full_range.tflite",
    "selfie_segmenter.tflite": f"{_G}/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite",
    "selfie_multiclass_256x256.tflite": f"{_G}/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite",
    "isnet-general-use.onnx": f"{_R}/isnet-general-use.onnx",
}
_cerrojo = threading.RLock()


def modelo(nombre: str) -> Path:
    p = modelos() / nombre
    if not p.exists():
        with _cerrojo:
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                di(f"Bajando {nombre} (solo la primera vez)…")
                tmp = a_medias(p)
                try:
                    urllib.request.urlretrieve(MODELOS[nombre], tmp)
                except OSError as e:
                    raise Fallo(f"No se ha podido bajar {nombre}: {e}") from e
                acaba(tmp, p)
    return p


def hilos() -> int:
    return min(6, max(1, (os.cpu_count() or 4) - 1))


def _node(que: str, encargo: dict) -> None:
    f = Path(encargo["carpeta"]).with_suffix(".json")
    escribe(f, encargo | {"modelos": str(modelos()), "hilos": hilos()})
    try:
        corre(["node", APP / "editor/vision/vision.mjs", que, f])
    finally:
        f.unlink(missing_ok=True)


def _tmp() -> Path:
    base = sitio().trabajo / "tmp"
    base.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=base))


def caras(ruta: Path) -> list[list]:
    """[[t, [[x, y, alto, ancho, seguridad], …]], …], cinco veces por segundo. Medidas de 0 a 1 sobre el clip."""
    s = sitio().trabajo / "vistas" / f"caras_{ruta.stem}_{huella(1, huella_archivo(ruta))}.json"
    if not s.exists():
        modelo("blaze_face_full_range.tflite")
        d = _tmp()
        try:
            v = 1 if medios.es_foto(ruta) else 5
            ffmpeg("-i", ruta, "-vf", f"fps={v},scale='if(gt(iw,ih),960,-2)':'if(gt(iw,ih),-2,960)'", "-q:v", 4, d / "%05d.jpg")
            _node("caras", {"carpeta": str(d), "salida": str(d) + ".sale.json"})
            r = lee(Path(str(d) + ".sale.json"))
            escribe(s, [[round((int(f[:5]) - 1) / v, 2), c] for f, c in sorted(r.items())])
        finally:
            shutil.rmtree(d, ignore_errors=True)
            Path(str(d) + ".sale.json").unlink(missing_ok=True)
    return lee(s)


def personas(ruta: Path) -> list[dict]:
    """Las personas que salen en un clip de cámara quieta, de izquierda a derecha: [{n, x, y, alto, rato, pista}]. Se distinguen por el sitio."""
    d = medios.datos(ruta)
    asp = d["ancho"] / d["alto"]
    hilos_: list[list] = []  # cada uno, una cara seguida de una foto a la siguiente
    for t, cs in caras(ruta):
        libres = [h for h in hilos_ if t - h[-1][0] < 1.6]
        for c in sorted(cs, key=lambda c: -c[2]):
            if c[4] < 0.45:
                continue
            cerca = lambda h: float(np.hypot((h[-1][1] - c[0]) * asp, h[-1][2] - c[1]))  # noqa: E731
            h = min(libres, key=cerca, default=None)
            if h and cerca(h) < 0.75 * c[2] + 0.03:
                libres.remove(h)
                h.append([t, c[0], c[1], c[2]])
            else:
                hilos_.append([[t, c[0], c[1], c[2]]])
    gente: list[dict] = []
    for h in sorted((h for h in hilos_ if len(h) >= 3), key=len, reverse=True):
        x, y, alto = np.median(np.array(h)[:, 1:], axis=0)
        ts = {q[0] for q in h}
        suya = next((g for g in gente if np.hypot((g["x"] - x) * asp, g["y"] - y) < 1.1 * max(alto, g["alto"]) and len(ts & g["ts"]) < 0.2 * len(ts)), None)
        if suya:
            suya["pista"] += h
            suya["ts"] |= ts
        else:
            gente.append({"x": float(x), "y": float(y), "alto": float(alto), "ts": ts, "pista": list(h)})
    fotos = max(1, len(caras(ruta)))
    gente = [g for g in gente if len(g["ts"]) >= min(20, 0.12 * fotos)]
    grande = max((g["alto"] for g in gente), default=0)
    gente = sorted((g for g in gente if g["alto"] > grande * 0.35), key=lambda g: g["x"])  # fuera los que pasan por detrás
    return [{"n": i, "x": round(g["x"], 3), "y": round(g["y"], 3), "alto": round(g["alto"], 3), "rato": round(len(g["ts"]) / fotos, 2), "pista": sorted(g["pista"])} for i, g in enumerate(gente, 1)]


def pista(ruta: Path, cual: int | None = None) -> list[list]:
    """[[t, x, y, alto], …] de la cara principal: la más grande que no va dando saltos. Con `cual`, la de esa persona contando desde la izquierda."""
    if cual:
        gente = personas(ruta)
        if not 1 <= cual <= len(gente):
            raise Fallo(f"En {ruta.name} no hay una persona {cual}: se ven {len(gente)}")
        return gente[cual - 1]["pista"]
    salen, antes = [], None
    todas = [c for _, cs in caras(ruta) for c in cs]
    if not todas:
        return []
    for t, cs in caras(ruta):
        if not cs:
            continue
        # tamaño manda, pero cuesta cambiar de persona
        c = max(cs, key=lambda c: c[2] * c[4] - (0.6 * np.hypot(c[0] - antes[0], c[1] - antes[1]) if antes else 0.15 * abs(c[0] - 0.5)))
        antes = c
        salen.append([t, c[0], c[1], c[2]])
    return salen


def mascara(video: Path, tramos: list[tuple[int, int]], sale: Path, fino: bool = True) -> Path:
    """Un vídeo en gris, del largo de `video`, con la silueta de la persona en los fotogramas de `tramos` y negro en el resto."""
    if sale.exists():
        return sale
    modelo("selfie_multiclass_256x256.tflite" if fino else "selfie_segmenter.tflite")
    d, m = _tmp(), _tmp()
    try:
        medio = medios.datos(video)
        W, H = medio["ancho"], medio["alto"]
        k = 540 / min(W, H)
        w, h = round(W * k / 2) * 2, round(H * k / 2) * 2
        cuadros(video, tramos, d, f"scale={w}:{h}", 3)
        _node("persona", {"carpeta": str(d), "salida": str(m), "modelo": "fino" if fino else "rapido"})
        total = round(medio["dura"] * FPS)
        trozos, i = [], 0
        lista = m / "lista.txt"
        for a, b in sorted(tramos):
            if a > i:
                trozos.append(("n", i, a))
            trozos.append(("s", a, b))
            i = b
        if i < total:
            trozos.append(("n", i, total))
        partes = []
        for j, (que, a, b) in enumerate(trozos):
            p = m / f"t{j}.mp4"
            fin = ["-frames:v", b - a, "-r", FPS, "-g", 15, "-c:v", "libx264", "-preset", "veryfast", "-crf", 12, "-pix_fmt", "yuv420p", "-video_track_timescale", 30000, p]
            if que == "n":
                ffmpeg("-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r={FPS}", *fin)
            else:
                ffmpeg("-framerate", FPS, "-start_number", a, "-i", m / "%05d.jpg", "-vf", "scale=in_range=pc:out_range=tv", *fin)
            partes.append(p)
        lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in partes), "utf-8")
        tmp = a_medias(sale)
        ffmpeg("-f", "concat", "-safe", 0, "-i", lista, "-c", "copy", tmp)
        acaba(tmp, sale)
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(m, ignore_errors=True)
    return sale


def cuadros(video: Path, tramos: list[tuple[int, int]], d: Path, filtro: str = "", calidad: int = 2, suma: int = 0) -> None:
    """Saca los fotogramas [a, b) de cada tramo a d/00012.jpg, con el color igual que se verá al final. `suma` va al número del archivo."""
    d.mkdir(parents=True, exist_ok=True)
    elige = "+".join(f"between(n,{a},{b - 1})" for a, b in tramos)
    desde = min(a for a, _ in tramos)
    ffmpeg("-i", video, "-vf", ",".join(x for x in (f"select='{elige}'", f"settb=1/{FPS},setpts=PTS+{suma}", filtro, "scale=in_color_matrix=bt709:in_range=tv:out_color_matrix=bt601:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int,format=yuvj420p") if x),
           "-fps_mode", "passthrough", "-enc_time_base", f"1/{FPS}", "-frame_pts", 1, "-q:v", calidad, d / "%05d.jpg")
    if not (d / f"{desde + suma:05d}.jpg").exists():
        raise Fallo(f"No se han podido sacar los fotogramas de {video.name}")


def _figura(im):
    """Lo que destaca en una foto, en gris y del mismo tamaño: personas, productos y lo que llevan en la mano."""
    from PIL import Image, ImageFilter
    import onnxruntime as ort
    r = ort.InferenceSession(str(modelo("isnet-general-use.onnx")), providers=["CPUExecutionProvider"])
    x = np.asarray(im.resize((1024, 1024), Image.LANCZOS), np.float32)
    x = ((x / max(1e-6, x.max()) - 0.5) / 1.0).transpose(2, 0, 1)[None]
    m = r.run(None, {r.get_inputs()[0].name: x})[0].squeeze()
    m = (m - m.min()) / max(1e-6, m.max() - m.min())
    a = Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, Image.LANCZOS)
    # Se come medio píxel del borde: así no queda una línea del fondo
    return Image.fromarray(np.clip((np.asarray(a.filter(ImageFilter.GaussianBlur(0.8)), np.float32) - 40) * 1.28, 0, 255).astype(np.uint8))


def silueta_parada(video: Path, t: float) -> Path | None:
    """La silueta de un fotograma suelto, en gris y con el tamaño del original. Al ser uno solo da tiempo a hacerla mucho mejor que en
    movimiento. Nada si lo que destaca en la imagen no es la persona."""
    s = sitio().trabajo / "vistas" / f"parada_{video.stem}_{huella(1, huella_archivo(video), round(t, 3))}.png"
    if s.exists():
        return s if s.stat().st_size > 200 else None
    from PIL import Image
    d, m = _tmp(), _tmp()
    try:
        ffmpeg("-ss", f"{t:.4f}", "-i", video, "-frames:v", 1, "-q:v", 2, d / "00000.jpg")
        im = Image.open(d / "00000.jpg").convert("RGB")
        im.resize((round(im.width * 540 / min(im.size)), round(im.height * 540 / min(im.size)))).save(d / "00000.jpg", quality=94)
        modelo("selfie_multiclass_256x256.tflite")
        _node("persona", {"carpeta": str(d), "salida": str(m), "modelo": "fino"})
        a = _figura(im)
        gente, figura = np.asarray(Image.open(m / "00000.jpg").convert("L").resize((256, 256))) > 100, np.asarray(a.resize((256, 256))) > 100
        s.parent.mkdir(parents=True, exist_ok=True)
        if (gente & figura).sum() < 0.6 * max(1, gente.sum()) or figura.sum() > 2.2 * max(1, gente.sum()):
            s.write_bytes(b"")
            return None
        tmp = a_medias(s)
        a.convert("RGB").save(tmp)
        acaba(tmp, s)
        return s
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(m, ignore_errors=True)


def recorte(ruta: Path) -> Path:
    """La foto sin fondo, en PNG. Sirve para productos, objetos y personas."""
    s = sitio().trabajo / "vistas" / f"recorte_{ruta.stem}_{huella(2, huella_archivo(ruta))}.png"
    if s.exists():
        return s
    from PIL import Image, ImageOps
    with Image.open(ruta) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "PA") and im.convert("RGBA").getextrema()[3][0] < 250:
            return ruta  # ya venía recortada
        im = im.convert("RGB")
    im.thumbnail((2400, 2400))
    a = _figura(im)
    im.putalpha(a)
    s.parent.mkdir(parents=True, exist_ok=True)
    caja = a.point(lambda v: 255 if v > 12 else 0).getbbox()
    tmp = a_medias(s)
    (im.crop(caja) if caja else im).save(tmp)
    acaba(tmp, s)
    return s
