"""Las fotos de cualquier cámara llegan del derecho y con sus colores, y lo que destaca en ellas se separa del fondo: con «relieve» crece más
que él. Al recortar una foto para el móvil, nadie se queda con la cara cortada por el borde. También comprueba que las piezas que recortan,
oyen y abren las fotos del iPhone están instaladas y conviven.

    python3 editor/pruebas/fotos.py [imagen que se guarda]
"""
import base64
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from PIL import Image, ImageDraw, ImageFilter, ImageOps  # noqa: E402

from nucleo import comun, medios, montar, vision  # noqa: E402

# La misma pelota, en HEIC y a 128 × 128
HEIC = """
AAAAHGZ0eXBoZWljAAAAAG1pZjFoZWljbWlhZgAAAVVtZXRhAAAAAAAAACFoZGxyAAAAAAAAAABwaWN0AAAAAAAAAAAAAAAAAAAAACJpbG9jAAAAAERAAAEAAQAAAAABeQABAAAAAAAAAikAAAAjaWluZgAAAAAAAQAAABVpbmZlAgAAAAABAABodmMxAAAAAA5waXRt
AAAAAAABAAAA1WlwcnAAAAC2aXBjbwAAAHdodmNDAQNwAAAAkAAAAAAAHvAA/P34+AAADwNgAAEAGEABDAH//wNwAAADAJAAAAMAAAMAHroCQGEAAQAqQgEBA3AAAAMAkAAAAwAAAwAeoBAgIFlupJKa5uAhoMCAAAAMgAAAAwCEYgABAAdEAcFysCJAAAAAE2NvbHJu
Y2x4AAEADQAGgAAAABRpc3BlAAAAAAAAAIAAAACAAAAAEHBpeGkAAAAAAwgICAAAABdpcG1hAAAAAAAAAAEAAQSBAgMEAAACMW1kYXQAAAIlKAGvLqAb9fW0N7UGBAmACmnzOC+iWEsoNQr5cGhPSEL8XvNO8pIW72fk8MbK+/lcBvYYpm4Zglwb103vVKleiXTnh4E6
3J7uuBtoLknML40lGHtv52owoUw+X9cGvqf/qxoRUFtd366EdUIX5Ymqgf5qfLz7nxUFMU+xxK4GiSu983BJZ3YDt5AiMpUmFUscMuoG7A642/rmZ+qzdULEV0Wn6jzViR/EMbQ5I5L+SGJbWLJQb+E+FdFVosfOaZ7pMyil8DaRhOlnmwIHa8LrN/gi5+w04G7oNwwj
yNuJYhiWxPBe1KXAzGzzJc6q5MnhkmA2f7P5dOQNMpeIsIKyDotE0K1dlS/41pSXc6LZ4LOroWnqq7xc4MtVZtL4WY2hV/VrN8ovk3b537WOSTdV/yL3w66nNHorn8UQ3k9SkDFNg1UW8qTSIPxV3M/hUnvajbdpHkXqtOuPhjHNMsWCCfyocxk0qAFKbGp06OvKl+Hm
FyFDSuKbkU4/QhJH0LrviCJ2GWziqHAimkKXcZ0drwTMO0mqvAyp9GJ3Xu3T5paCmrDxV8Fjc/zvshW1iA276aQcoKAcZ2NmPfFN1GFWa/YEH2IcgdFheUUPGUBJgzA25kppMF1BTdTyH+lJ6icwSBZipFLVgYkniAFJuveJMI+BXsCU8uYKR/l3hNoi1kcCSuLpM1pv
wBmBGvBfQrG0DvO+iTU/Dlh1MQtAN/ZEPQ9WClTE
"""


def bola(lado: int = 900) -> Image.Image:
    """Una pelota roja encima de una mesa."""
    y, x = np.mgrid[0:lado, 0:lado] / lado
    im = np.where((y < 0.62)[..., None], np.dstack([150 + 40 * y, 175 + 30 * y, 205 - 20 * y]), np.dstack([150 - 40 * (y - 0.62), 112 - 40 * (y - 0.62), 78 + 0 * y]))
    im += np.random.default_rng(3).normal(0, 5, (lado, lado, 1))
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).ellipse([lado * 0.27, lado * 0.72, lado * 0.8, lado * 0.82], fill=150)
    im.paste((30, 22, 18), (0, 0), sombra.filter(ImageFilter.GaussianBlur(lado / 60)))
    r = np.hypot(x - 0.5, y - 0.52) / 0.26
    luz = np.clip(1.15 - np.hypot(x - 0.42, y - 0.42) / 0.42, 0.12, 1.1)[..., None]
    pinta = np.clip(np.dstack([214 + 0 * x, 34 + 0 * x, 40 + 0 * x]) * luz + 160 * np.clip(1 - np.hypot(x - 0.42, y - 0.4) / 0.05, 0, 1)[..., None], 0, 255)
    im.paste(Image.fromarray(pinta.astype(np.uint8)), (0, 0), Image.fromarray((np.clip((1 - r) * lado * 0.26, 0, 1) * 255).astype(np.uint8)))
    return im


def perfil_p3() -> bytes:
    """Un perfil de color como el que pone un iPhone: Display P3."""
    s15 = lambda *v: b"".join(struct.pack(">i", round(x * 65536)) for x in v)  # noqa: E731
    xyz = lambda *v: b"XYZ \0\0\0\0" + s15(*v)  # noqa: E731
    curva = b"para\0\0\0\0\0\3\0\0" + s15(2.4, 1 / 1.055, 0.055 / 1.055, 1 / 12.92, 0.04045)
    nombre = b"Display P3\0"
    tags = {b"desc": b"desc\0\0\0\0" + struct.pack(">I", len(nombre)) + nombre + b"\0" * 78, b"cprt": b"text\0\0\0\0libre\0", b"wtpt": xyz(0.9642, 1, 0.8249),
            b"rXYZ": xyz(0.51512, 0.2412, -0.00105), b"gXYZ": xyz(0.29198, 0.69225, 0.04189), b"bXYZ": xyz(0.1571, 0.06657, 0.78407), b"rTRC": curva, b"gTRC": curva, b"bTRC": curva}
    tabla, datos, en = b"", b"", 128 + 4 + 12 * len(tags)
    for k, v in tags.items():
        tabla += k + struct.pack(">II", en + len(datos), len(v))
        datos += v + b"\0" * (-len(v) % 4)
    cuerpo = struct.pack(">I", len(tags)) + tabla + datos
    return struct.pack(">I", 128 + len(cuerpo)) + b"\0\0\0\0\x04\0\0\0mntrRGB XYZ " + struct.pack(">6H", 2026, 1, 1, 0, 0, 0) + b"acsp" + b"\0" * 28 + s15(0.9642, 1, 0.8249) + b"\0" * 48 + cuerpo


def lejos(a: Image.Image, b: Image.Image) -> float:
    a, b = (np.asarray(x.convert("RGB").resize((90, 90), Image.BOX), float) for x in (a, b))
    return float(np.abs(a - b).mean())


def ancho_rojo(im: Image.Image) -> float:
    x = np.asarray(im.convert("RGB"), float)
    m = (x[..., 0] > 60) & (x[..., 0] > 2.2 * x[..., 1]) & (x[..., 0] > 2.2 * x[..., 2])
    return float(np.sqrt(m.sum()))


def caras_enteras(v: Path) -> list[tuple[bool, str]]:
    """Una foto apaisada con alguien a un lado, recortada para el móvil: se le ve la cara entera. Y si caben los dos, salen los dos."""
    banco, sale = Path(__file__).resolve().parents[1] / "banco/muestras", []
    for clip, t, foto in (("noche", 1, "uno.jpg"), ("puente", 0, "dos.jpg")):
        comun.ffmpeg("-ss", t, "-i", banco / f"{clip}.mp4", "-frames:v", 1, "-vf", f"scale=iw:ih:{medios.EN_JPG}", "-q:v", 2, v / foto)
    for forma, foto, cuantas in (("9:16", "uno.jpg", 1), ("9:16", "dos.jpg", 1), ("1:1", "dos.jpg", 2)):
        F = comun.FORMATOS[forma]
        p = montar.compone("V001", {"formato": forma, "estilo": "impacto", "idioma": "es", "planos": [{"imagen": foto, "dura": 1}], "musica": False, "subtitulos": False})["planos"][0]
        q = montar._bordes(p, F["ancho"], F["alto"])
        ve = [round(float(x), 2) for x in montar._se_ve(q[0])] if q else []
        sale.append((sum(x > 0.97 for x in ve) == cuantas and not any(0.06 < x < 0.97 for x in ve), f"{foto} en {forma}: {cuantas} cara{'s' * (cuantas > 1)} entera{'s' * (cuantas > 1)} y ninguna cortada {ve}"))
    return sale


def main() -> int:
    t0, mal, d = time.time(), [], Path(tempfile.mkdtemp(prefix="vc_fotos_"))
    di = lambda ok, que: (print(("✓ " if ok else "✗ ") + que), ok or mal.append(que))  # noqa: E731
    try:
        import sherpa_onnx  # noqa: F401  # primero la que oye: en Windows, dos versiones de la misma pieza se pueden pisar
        comun.usa(d, "fotos")
        v = comun.sitio().raiz / "videos/V001_fotos"
        v.mkdir(parents=True)
        im = bola()
        ex = Image.Exif()
        ex[0x0112] = 6
        ImageOps.mirror(im).transpose(Image.ROTATE_90).save(v / "girada.jpg", exif=ex, quality=95)
        im.convert("CMYK").save(v / "cmyk.jpg", quality=95)
        p3 = im.convert("RGB").point(lambda c: c)
        p3.save(v / "p3.jpg", quality=95, icc_profile=perfil_p3())
        im.save(v / "normal.png")
        di(lejos(Image.open(medios.derecha(v / "girada.jpg")), ImageOps.mirror(im)) < 2, "una foto girada se endereza")
        di(lejos(Image.open(medios.derecha(v / "cmyk.jpg")), im) < 4, "una foto de imprenta (CMYK) se abre")
        rojo = np.asarray(Image.open(medios.derecha(v / "p3.jpg")).resize((900, 900)), float)[560:600, 500:540].mean((0, 1))
        lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)  # noqa: E731
        era = np.asarray(im, float)[560:600, 500:540].mean((0, 1)) / 255
        debe = np.array([[1.2249, -0.2247, 0], [-0.0420, 1.0419, 0], [-0.0197, -0.0786, 1.0979]]) @ lin(era)
        debe = 255 * np.clip(np.where(debe <= 0.0031308, debe * 12.92, 1.055 * np.maximum(debe, 0) ** (1 / 2.4) - 0.055), 0, 1)
        di(np.abs(rojo - debe).max() < 5, f"los colores de iPhone (P3) se convierten: {rojo.round()} y debía ser {debe.round()}")
        di(medios.derecha(v / "normal.png") == v / "normal.png", "una foto normal se deja como está")
        (v / "iphone.heic").write_bytes(base64.b64decode(HEIC))
        di(lejos(Image.open(medios.derecha(v / "iphone.heic")), im) < 9, "una foto HEIC de iPhone se abre")
        c = vision.capas(v / "normal.png")
        di(bool(c and c["claro"]), f"la pelota se separa del fondo: {({k: c[k] for k in ('ancla', 'centro', 'arriba')}) if c else 'no la ve'}")
        planos = [{"imagen": "normal.png", "dura": 1.5, "encuadre": {"zoom": [1, 1.12], "relieve": r}} for r in (0, 1)]
        m = {"formato": "1:1", "estilo": "impacto", "idioma": "es", "planos": planos, "musica": False, "subtitulos": False}
        fs = [Image.open(f).convert("RGB").resize((540, 540)) for f in montar.foto("V001", [0.02, 1.45, 1.52, 2.95], 540, m)]
        sin, con = (ancho_rojo(fs[i + 1]) / ancho_rojo(fs[i]) for i in (0, 2))
        di(1.08 < sin < 1.16 and con > sin + 0.06, f"con relieve la pelota crece más que el fondo: {sin:.2f} sin él, {con:.2f} con él")
        for ok, que in caras_enteras(v):
            di(ok, que)
        if len(sys.argv) > 1:
            h = Image.new("RGB", (540 * 4, 540))
            for i, f in enumerate(fs):
                h.paste(f, (i * 540, 0))
            h.save(sys.argv[1], quality=90)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print(f"{'Todo bien' if not mal else f'{len(mal)} mal'} · {time.time() - t0:.0f} s")
    return len(mal)


if __name__ == "__main__":
    sys.exit(main())
