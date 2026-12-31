"""Ojos: dónde están las caras de un clip, qué es persona y qué es fondo, y recortar objetos de fotos. Todo en local."""
from __future__ import annotations

import io
import os
import shutil
import tempfile
import threading
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import medios
from .comun import APP, FPS, Fallo, a_medias, acaba, aviso, corre, di, dos, en_lista, escribe, ffmpeg, huella, huella_archivo, lee, modelos, sitio, solo_uno

_G, _R = "https://storage.googleapis.com/mediapipe-models", "https://github.com/danielgatis/rembg/releases/download/v0.0.0"
MODELOS = {  # todos Apache-2.0: se pueden usar en algo de pago
    "blaze_face_full_range.tflite": f"{_G}/face_detector/blaze_face_full_range/float16/latest/blaze_face_full_range.tflite",
    "face_landmarker.task": f"{_G}/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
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
    """[[t, [[x, y, alto, ancho, seguridad], …]], …], cinco veces por segundo (menos si dura mucho). Medidas de 0 a 1 sobre el clip."""
    s = sitio().trabajo / "vistas" / f"caras_{ruta.stem}_{huella(3 if medios.es_foto(ruta) else 2, huella_archivo(ruta))}.json"
    if not s.exists():
        with solo_uno(s):
            if not s.exists():
                _caras(ruta, s)
    return lee(s)


def _caras(ruta: Path, s: Path) -> None:
    modelo("blaze_face_full_range.tflite")
    d = _tmp()
    try:
        dura = medios.datos(ruta)["dura"]
        v = 1 if medios.es_foto(ruta) or dura > 1800 else 2 if dura > 600 else 5  # de una charla de una hora no hacen falta 18.000 fotogramas
        ritmo = "" if medios.es_foto(ruta) else f"fps={v}:start_time=0,"  # de una foto, `fps` no saca nada en casi ningún ffmpeg
        ffmpeg("-i", medios.derecha(ruta), "-vf", f"{ritmo}scale='if(gt(iw,ih),960,-2)':'if(gt(iw,ih),-2,960)':{medios.EN_JPG}", "-q:v", 4, d / "%05d.jpg")
        _node("caras", {"carpeta": str(d), "salida": str(d) + ".sale.json"})
        r = lee(Path(str(d) + ".sale.json"))
        escribe(s, [[round((int(f[:5]) - 1) / v, 2), c] for f, c in sorted(r.items())])
    finally:
        shutil.rmtree(d, ignore_errors=True)
        Path(str(d) + ".sale.json").unlink(missing_ok=True)


def gestos(fotos: dict[str, "Image.Image"]) -> dict[str, list[float] | None]:
    """De cada recorte de una cara, [ojos abiertos, mira a la cámara, expresión, boca a medio decir algo], de 0 a 1. None: no se le ve bien."""
    modelo("face_landmarker.task")
    d = _tmp()
    try:
        ks = list(fotos)
        for i, k in enumerate(ks, 1):
            fotos[k].convert("RGB").save(d / f"{i:05d}.jpg", quality=92)
        _node("gestos", {"carpeta": str(d), "salida": str(d) + ".sale.json"})
        r = lee(Path(str(d) + ".sale.json"))
        return {k: r.get(f"{i:05d}.jpg") for i, k in enumerate(ks, 1)}
    finally:
        shutil.rmtree(d, ignore_errors=True)
        Path(str(d) + ".sale.json").unlink(missing_ok=True)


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


def a_la_vez(ruta: Path) -> list[dict]:
    """Las personas que se ven juntas en algún momento. Si nunca coinciden, lo normal es que sea la misma, que se ha movido o que el clip lleva cortes."""
    gente = personas(ruta)
    ts = [{q[0] for q in g["pista"]} for g in gente]
    return [g for i, g in enumerate(gente) if any(j != i and len(ts[i] & ts[j]) >= max(3, 0.05 * min(len(ts[i]), len(ts[j]))) for j in range(len(gente)))]


def cuantas(ruta: Path) -> int:
    """Cuántas personas llegan a verse a la vez, sin contar las que el detector cree ver en alguna foto suelta."""
    cs = [len(c) for _, c in caras(ruta) if c]
    basta = 1 if len(cs) < 4 else max(3, 0.04 * len(cs))
    return max((k for k in range(1, max(cs, default=0) + 1) if sum(n >= k for n in cs) >= basta), default=0)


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
    if not sale.exists():
        with solo_uno(sale):
            if not sale.exists():
                _mascara(video, tramos, sale, fino)
    return sale


def _mascara(video: Path, tramos: list[tuple[int, int]], sale: Path, fino: bool) -> None:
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
            fin = ["-frames:v", b - a, "-r", FPS, "-g", 15, "-c:v", "libx264", "-preset", "veryfast", "-crf", 12, "-pix_fmt", "yuv420p", *medios.EN_HD, "-video_track_timescale", 30000, p]
            if que == "n":
                ffmpeg("-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r={FPS}", *fin)
            else:
                ffmpeg("-framerate", FPS, "-start_number", a, "-i", m / "%05d.jpg", "-vf", "scale=in_range=pc:out_range=tv", *fin)
            partes.append(p)
        lista.write_text("".join(en_lista(p) for p in partes), "utf-8")
        tmp = a_medias(sale)
        ffmpeg("-f", "concat", "-safe", 0, "-i", lista, "-c", "copy", tmp)
        acaba(tmp, sale)
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(m, ignore_errors=True)


def cuadros(video: Path, tramos: list[tuple[int, int]], d: Path, filtro: str = "", calidad: int = 2, suma: int = 0) -> None:
    """Saca los fotogramas [a, b) de cada tramo a d/00012.jpg, con el color igual que se verá al final. `suma` va al número del archivo."""
    d.mkdir(parents=True, exist_ok=True)
    elige = "+".join(f"between(n,{a},{b - 1})" for a, b in tramos)
    desde = min(a for a, _ in tramos)
    ffmpeg("-i", video, "-vf", ",".join(x for x in (f"select='{elige}'", f"settb=1/{FPS},setpts=PTS+{suma}", filtro, f"scale=in_color_matrix=bt709:in_range=tv:{medios.EN_JPG}") if x),
           "-fps_mode", "passthrough", "-enc_time_base", f"1/{FPS}", "-frame_pts", 1, "-q:v", calidad, d / "%05d.jpg")
    if not (d / f"{desde + suma:05d}.jpg").exists():
        raise Fallo(f"No se han podido sacar los fotogramas de {video.name}")


@lru_cache(maxsize=1)
def sabe_recortar() -> bool:
    """La pieza que recorta no existe para todos los ordenadores (los Mac con Intel más nuevos, por ejemplo). Sin ella, las fotos van enteras."""
    try:
        import onnxruntime  # noqa: F401
        return True
    except ImportError:
        aviso(dos("En este ordenador falta la pieza que recorta fotos (onnxruntime), así que irán enteras", "This computer is missing the part that cuts out photos (onnxruntime), so they will stay whole"))
        return False


def _gente(im):
    """Dónde hay personas en una foto, en gris y a su tamaño: menos fino que `_figura`, pero no se pierde con la ropa oscura."""
    from PIL import Image
    d, m = _tmp(), _tmp()
    try:
        im.resize((round(im.width * 540 / min(im.size)), round(im.height * 540 / min(im.size)))).save(d / "00000.jpg", quality=94)
        modelo("selfie_multiclass_256x256.tflite")
        _node("persona", {"carpeta": str(d), "salida": str(m), "modelo": "fino"})
        return Image.open(m / "00000.jpg").convert("L")
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(m, ignore_errors=True)


def _trozos(b, menos: float):
    """De un dibujo en blanco y negro, los trozos seguidos que no son una mota."""
    sale, visto = np.zeros_like(b), ~b
    for y, x in zip(*np.nonzero(b)):
        if visto[y, x]:
            continue
        visto[y, x], cola = True, [(y, x)]
        for v, u in cola:
            for j, i in ((v - 1, u), (v + 1, u), (v, u - 1), (v, u + 1)):
                if 0 <= j < b.shape[0] and 0 <= i < b.shape[1] and not visto[j, i]:
                    visto[j, i] = True
                    cola.append((j, i))
        if len(cola) >= menos:
            sale[tuple(np.array(cola).T)] = True
    return sale


def _sin_dudas(im, m):
    """Alguien de oscuro sobre un fondo oscuro sale medio transparente: donde la primera mirada duda, decide la que busca personas."""
    from PIL import Image, ImageFilter
    duda = (m > 0.06) & (m < 0.85)
    if duda.sum() < 0.08 * (m >= 0.85).sum():  # solo dudan los bordes
        return m
    g = np.asarray(_gente(im).resize(m.shape[::-1], Image.BICUBIC), np.float32) / 255
    if ((g > 0.5) & (m > 0.3)).sum() < 0.5 * max(1, (m > 0.3).sum()):  # lo que destaca no es una persona
        return m
    n = np.clip((np.maximum(m, g) - 0.35) / 0.2, 0, 1)
    poco = lambda x: np.asarray(Image.fromarray((x * 255).astype(np.uint8)).resize((128, 128), Image.BOX)) > 100  # noqa: E731
    trozos = _trozos(poco(duda & (m < 0.5) & (n > 0.5)), 0.008 * (m > 0.5).mean() * 128 * 128)  # un gorro o un hombro, sí; un resto suelto, no
    cerca = np.asarray(Image.fromarray(((duda & (m >= 0.5)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    entra = np.asarray(Image.fromarray((trozos * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).resize(m.shape[::-1], Image.BICUBIC).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    cerca = np.clip(np.maximum((cerca - 0.15) / 0.3, entra * 1.6), 0, 1)
    return m * (1 - cerca) + n * cerca


def _figura(im):
    """Lo que destaca en una foto, en gris y del mismo tamaño: personas, productos y lo que llevan en la mano."""
    import onnxruntime as ort
    from PIL import Image, ImageFilter
    r = ort.InferenceSession(str(modelo("isnet-general-use.onnx")), providers=["CPUExecutionProvider"])
    x = np.asarray(im.resize((1024, 1024), Image.LANCZOS), np.float32)
    x = ((x / max(1e-6, x.max()) - 0.5) / 1.0).transpose(2, 0, 1)[None]
    m = r.run(None, {r.get_inputs()[0].name: x})[0].squeeze()
    m = _sin_dudas(im, (m - m.min()) / max(1e-6, m.max() - m.min()))
    a = Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, Image.LANCZOS)
    # Se come medio píxel del borde: así no queda una línea del fondo
    return Image.fromarray(np.clip((np.asarray(a.filter(ImageFilter.GaussianBlur(0.8)), np.float32) - 40) * 1.28, 0, 255).astype(np.uint8))


def _claro(a) -> tuple[float, float]:
    """Cuánto cubre un recorte y cuánto duda. Con un mapa, un papel o un paisaje no hay ninguna figura, y casi todo son dudas."""
    x = np.asarray(a.resize((256, 256)), np.float32)
    cubre = float((x > 128).mean())
    return cubre, float(((x > 40) & (x < 215)).mean() / max(cubre, 1e-3))


def silueta_parada(video: Path, t: float) -> Path | None:
    """La silueta de un fotograma suelto, en gris y con el tamaño del original. Al ser uno solo da tiempo a hacerla mucho mejor que en
    movimiento. Nada si lo que destaca en la imagen no es la persona."""
    s = sitio().trabajo / "vistas" / f"parada_{video.stem}_{huella(2, huella_archivo(video), round(t, 3))}.png"
    if not s.exists():
        if not sabe_recortar():
            return None
        with solo_uno(s):
            if not s.exists():
                _parada(video, t, s)
    return s if s.stat().st_size > 200 else None


def _parada(video: Path, t: float, s: Path) -> None:
    from PIL import Image
    d = _tmp()
    try:
        ffmpeg(*medios.desde(video, t), "-i", video, "-frames:v", 1, "-vf", f"scale={medios.EN_JPG}", "-q:v", 2, d / "00000.jpg")
        im = Image.open(d / "00000.jpg").convert("RGB")
        a = _figura(im)
        gente, figura = np.asarray(_gente(im).resize((256, 256))) > 100, np.asarray(a.resize((256, 256))) > 100
        s.parent.mkdir(parents=True, exist_ok=True)
        if (gente & figura).sum() < 0.6 * max(1, gente.sum()) or figura.sum() > 2.2 * max(1, gente.sum()):
            s.write_bytes(b"")
            return
        tmp = a_medias(s)
        a.convert("RGB").save(tmp)
        acaba(tmp, s)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _rellena(x: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Tapa lo que no se ve (v = 0) con lo que hay alrededor, de lo muy pequeño a lo grande, para que no se note la costura."""
    from PIL import Image
    h, w = v.shape
    y = np.dstack([x * v[..., None], v])
    if min(h, w) <= 2:
        return y[..., :3] + y[..., :3].sum((0, 1)) / max(1e-6, v.sum()) * (1 - v[..., None])
    H, W = (h + 1) // 2, (w + 1) // 2
    y = np.pad(y, ((0, 2 * H - h), (0, 2 * W - w), (0, 0)), "edge").reshape(H, 2, W, 2, 4).sum((1, 3))
    chico = _rellena(y[..., :3] / np.maximum(y[..., 3:], 1e-6), np.minimum(1, y[..., 3]))
    grande = np.dstack([np.asarray(Image.fromarray(chico[..., i].astype(np.float32)).resize((2 * W, 2 * H), Image.BILINEAR))[:h, :w] for i in range(3)])
    return x * v[..., None] + grande * (1 - v[..., None])


def _mayor(m: np.ndarray) -> float:
    """Qué parte de lo marcado está en un solo trozo."""
    queda, mejor = m.copy(), 0
    while queda.any():
        zona = np.zeros_like(m)
        zona[np.unravel_index(int(queda.argmax()), m.shape)] = True
        while True:
            z = np.pad(zona, 1)
            crece = (z[1:-1, 1:-1] | z[:-2, 1:-1] | z[2:, 1:-1] | z[1:-1, :-2] | z[1:-1, 2:]) & m
            if (crece == zona).all():
                break
            zona = crece
        mejor = max(mejor, int(zona.sum()))
        queda &= ~zona
    return mejor / max(1, int(m.sum()))


def capas(ruta: Path, t: float | None = None) -> dict | None:
    """Una foto, o un fotograma quieto de un clip, en dos capas: lo que destaca, recortado, y el fondo con el hueco relleno. Al moverlas a
    distinta velocidad parece que hay profundidad. → {fondo, figura, ancla, centro, caja, una, claro}, o nada si no destaca nada. `una`:
    es una sola figura bien recortada. `claro`: y además es una foto, no una captura ni un dibujo; se le puede dar relieve sin mirarla."""
    ruta = medios.derecha(ruta)
    base = sitio().trabajo / "vistas" / f"capas_{ruta.stem}_{huella(5, huella_archivo(ruta), *([] if t is None else [round(t, 3)]))}"
    fin, fondo, figura = (Path(f"{base}{x}") for x in (".json", "_fondo.jpg", "_figura.png"))
    with _cerrojo, solo_uno(fin):  # de una en una: cada recorte ocupa un buen trozo de memoria
        if (d := lee(fin)) is None or d["vale"] and not (fondo.exists() and figura.exists()):
            if not sabe_recortar():
                return None
            from PIL import Image, ImageFilter
            if t is None:
                with Image.open(ruta) as f:
                    im = f.convert("RGB")
            else:
                crudo = corre(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", ruta, "-frames:v", 1, "-vf", ",".join([*medios.colores(ruta), "format=rgb24"]), "-f", "image2pipe", "-c:v", "png", "-"]).stdout
                im = Image.open(io.BytesIO(crudo)).convert("RGB")
            im.thumbnail((3200, 3200), Image.LANCZOS)
            chica = np.asarray(im.resize((384, 384)), np.float32).mean(2)
            lisa = float((chica.reshape(96, 4, 96, 4).std((1, 3)) < 0.4).mean())  # una captura o un dibujo tienen zonas planas del todo; una foto, no
            a = _figura(im)
            m, (cubre, dudas) = np.asarray(a.resize((256, 256)), np.float32) > 128, _claro(a)
            d = {"vale": 0.012 < cubre < 0.86 and dudas < 1}
            if d["vale"]:
                ys, xs = np.nonzero(m)
                izq, der, arr, aba = (float(np.percentile(xs, 1)) / 256, (float(np.percentile(xs, 99)) + 1) / 256, float(np.percentile(ys, 1)) / 256, (float(np.percentile(ys, 99)) + 1) / 256)
                # crece desde los pies, casi; si la foto se los corta, desde el pecho
                d |= {"ancla": [round((izq + der) / 2, 3), round(arr + (aba - arr) * (0.4 if aba > 0.97 else 0.75), 3)], "centro": [round((izq + der) / 2, 3), round((arr + aba) / 2, 3)], "arriba": round(arr, 3), "caja": [round(izq, 3), round(arr, 3), round(der, 3), round(aba, 3)],
                      "una": (una := dudas < 0.25 and 0.03 < cubre < 0.72 and _mayor(np.asarray(a.resize((128, 128))) > 128) > 0.85), "claro": una and lisa < 0.3}
                k = min(1, 1000 / max(im.size))
                w, h = max(4, round(im.width * k)), max(4, round(im.height * k))
                hueco = a.resize((w, h), Image.BILINEAR).filter(ImageFilter.MaxFilter(2 * max(2, round(min(w, h) * 0.011)) + 1)).filter(ImageFilter.GaussianBlur(2))
                chico = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32)
                v = 1 - np.asarray(hueco, np.float32) / 255
                grano = np.abs(chico - np.asarray(im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2)), np.float32)).mean(2)
                ruido = np.random.default_rng(1).normal(0, float(np.median(grano[v > 0.9])) * 0.9 if (v > 0.9).any() else 0, (h, w, 1))
                lleno = Image.fromarray(np.clip(_rellena(chico, v) + ruido * (1 - v[..., None]), 0, 255).astype(np.uint8)).resize(im.size, Image.BICUBIC)
                fondo.parent.mkdir(parents=True, exist_ok=True)
                for sale, que, k_ in ((fondo, Image.composite(lleno, im, hueco.resize(im.size, Image.BILINEAR)), {"quality": 94, "subsampling": 0}), (figura, None, {})):
                    if que is None:
                        im.putalpha(a)
                        que = im
                    tmp = a_medias(sale)
                    que.save(tmp, **k_)
                    acaba(tmp, sale)
            escribe(fin, d)
    return {**d, "fondo": fondo, "figura": figura} if d["vale"] else None


def recorte(ruta: Path) -> Path:
    """La foto sin fondo, en PNG. Sirve para productos, objetos y personas. Si no destaca nada, la foto como está."""
    s = sitio().trabajo / "vistas" / f"recorte_{ruta.stem}_{huella(4, huella_archivo(ruta))}.png"
    if not s.exists():
        with solo_uno(s):
            if not s.exists():
                return _recorte(ruta, s)
    return s if s.stat().st_size else ruta


def _recorte(ruta: Path, s: Path) -> Path:
    from PIL import Image
    with Image.open(medios.derecha(ruta)) as im:
        if im.mode in ("RGBA", "LA", "PA") and im.convert("RGBA").getextrema()[3][0] < 250:
            return ruta  # ya venía recortada
        if not sabe_recortar():
            return ruta
        im = im.convert("RGB")
    im.thumbnail((2400, 2400))
    a = _figura(im)
    cubre, dudas = _claro(a)
    s.parent.mkdir(parents=True, exist_ok=True)
    if cubre < 0.012 or dudas > 0.4:  # lo que tiene figura no pasa de 0,1; entera queda mejor que a jirones
        aviso(dos(f"En {ruta.name} no hay ninguna figura clara que recortar: sale entera", f"Nothing stands out in {ruta.name} to cut out: it stays whole"))
        s.touch()
        return ruta
    im.putalpha(a)
    caja = a.point(lambda v: 255 if v > 12 else 0).getbbox()
    tmp = a_medias(s)
    (im.crop(caja) if caja else im).save(tmp)
    acaba(tmp, s)
    return s
