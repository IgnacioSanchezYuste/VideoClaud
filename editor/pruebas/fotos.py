"""Las fotos de cualquier cámara llegan del derecho y con sus colores, y lo que destaca en ellas se separa del fondo: con «relieve» crece más
que él. Al recortar una foto para el móvil, o al meter un clip en un marco, a nadie se le corta la cara. La letra no tapa el producto ni
ensucia una foto clara, y de un vídeo de fotos sale un carrusel de fotos. También comprueba que las piezas que recortan, oyen y abren las
fotos del iPhone están instaladas y conviven.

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

from nucleo import canal, carrusel, comun, medios, montar, vision  # noqa: E402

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
    shutil.copy(banco / "puente.mp4", v / "puente.mp4")  # ella, que no es a quien sigue la cámara, en la mitad de arriba de la pantalla
    f = montar.foto("V001", [0.5], 540, {"formato": "4:5", "estilo": "editorial", "idioma": "es", "musica": False, "subtitulos": False, "planos": [{"clip": "puente.mp4", "de": 4.6, "dura": 1, "audio": False, "encuadre": {"x": 0.68}, "marco": "arriba"}]})[0]
    pelo = [round(float(c[1] - 0.95 * c[2]), 2) for _, cs in vision.caras(f) for c in cs]
    sale.append((bool(pelo) and min(pelo) > 0, f"en un marco, la cabeza entera: le queda aire por encima {pelo}"))
    return sale


def letra_limpia(v: Path) -> list[tuple[bool, str]]:
    """Un número y una frase en una foto clara de producto: ni encima de él, ni con una mancha gris detrás para que se lea la letra blanca."""
    im = Image.new("RGB", (900, 900), (222, 214, 198))
    ImageDraw.Draw(im).rectangle([0, 600, 900, 900], fill=(176, 150, 120))
    ImageDraw.Draw(im).rounded_rectangle([330, 340, 570, 700], 40, fill=(180, 40, 38))
    im.save(v / "producto.jpg", quality=95)
    base = {"formato": "9:16", "estilo": "escaparate", "idioma": "es", "musica": False, "subtitulos": False}
    piezas = [{"tipo": "dato", "valor": 12, "texto": "horas caliente"}, {"tipo": "texto", "texto": "Hecha a mano en *Granada*, una a una"}]
    planos = [{"imagen": "producto.jpg", "dura": 2, "piezas": [e]} for e in piezas]
    con, sin = ([np.asarray(Image.open(f).convert("RGB"), float) for f in montar.foto("V001", [1.5, 3.5], 540, {**base, "planos": ps})]
                for ps in (planos, [{k: x for k, x in p.items() if k != "piezas"} for p in planos]))
    sale = []
    for e, a, b in zip(piezas, con, sin):
        cambia, rojo = np.abs(a - b).max(2), (b[..., 0] > 110) & (b[..., 1] < 80)
        letra, sucio = (cambia > 60).mean(), ((cambia > 5) & (cambia < 45)).mean()
        sale.append((letra > 0.003 and (cambia[rojo] > 40).mean() < 0.01 and sucio < 0.6 * letra + 0.004, f"«{e['tipo']}» en una foto clara: letra {letra:.1%}, encima del producto {(cambia[rojo] > 40).mean():.1%}, sucio alrededor {sucio:.1%}"))
    return sale


def carrusel_de_fotos() -> tuple[bool, str]:
    """Cuatro fotos con un título al principio: cuatro láminas, cada una con la suya, y sin el «REC» del vídeo casero."""
    codigo = canal.nuevo("Cuatro fotos", encargo={"formato": "9:16", "cta": "Guárdalo"})
    d = comun.carpeta(codigo)
    (d / "clips").mkdir(exist_ok=True)
    for k, tono in enumerate(((60, 90, 140), (150, 90, 50), (50, 120, 80), (110, 60, 120))):
        Image.new("RGB", (900, 1200), tono).save(d / f"clips/{k}.jpg", quality=92)
    comun.escribe(d / "montaje.json", {"id": codigo, "titulo": "Cuatro fotos", "formato": "9:16", "estilo": "diario", "idioma": "es", "musica": False, "subtitulos": False,
                                       "planos": [{"imagen": f"{k}.jpg", "dura": 1.5, **({"piezas": [{"tipo": "titular", "texto": "Un día\n*en Granada*"}]} if not k else {})} for k in range(4)]})
    xs = [np.asarray(Image.open(f).convert("RGB"), float) for f in carrusel.haz(codigo)]
    tonos = [tuple(int(z) for z in x[620:640, 40:60].mean((0, 1))) for x in xs]
    liso = all(np.ptp(x[20:75].mean(2)) < 14 for x in xs[1:-1])  # arriba, donde iría el «REC»
    return len(xs) == 4 and all(max(abs(a - b) for a, b in zip(p, q)) > 12 for i, p in enumerate(tonos) for q in tonos[:i]) and liso, f"de cuatro fotos salen {len(xs)} láminas, cada una con la suya {tonos}{'' if liso else ' (y con algo encima)'}"


def en_jpg(v: Path) -> list[tuple[bool, str]]:
    """Lo que se mide en una foto, también en un JPG: ffmpeg lo deja sin imagen si se le pide «desde el segundo 0»."""
    f, oscura = v / "clips/gente.jpg", v / "clips/oscura.jpg"
    f.parent.mkdir(exist_ok=True)
    comun.ffmpeg("-ss", 1, "-i", comun.APP / "editor/banco/muestras/puente.mp4", "-frames:v", 1, "-vf", f"scale={medios.EN_JPG}", "-q:v", 2, f)
    Image.open(f).point(lambda c: 12 + c * 0.42).save(oscura, quality=95)
    s = vision.silueta_parada(f, 0)
    cubre = float((np.asarray(Image.open(s).convert("L")) > 128).mean()) if s else 0.0
    m = {"formato": "16:9", "estilo": "charla", "idioma": "es", "musica": False, "subtitulos": False, "planos": [{"imagen": "oscura.jpg", "dura": 1, "igualar": i} for i in (False, True)]}
    a, b = (float(np.asarray(Image.open(x).convert("L"), float).mean()) for x in montar.foto("V001", [0.5, 1.5], 480, m))
    sale = [(0.03 < cubre < 0.7, f"en una foto se recorta a la persona para poner letra por detrás ({cubre:.0%} de la imagen)"), (b > a * 1.15, f"«igualar» también aclara una foto oscura: de {a:.0f} a {b:.0f}")]
    # Una foto donde se espera un clip, o al revés: manda el archivo, no la palabra con la que se ha puesto
    shutil.copy(comun.APP / "editor/banco/muestras/noche.mp4", v / "clips")
    tel = lambda x: {"escena": {"tipo": "telefono", **x}, "dura": 1}  # noqa: E731
    parejas = {"un plano con «clip»": ({"imagen": "gente.jpg", "dura": 1}, {"clip": "gente.jpg", "dura": 1}), "un plano con «imagen»": ({"clip": "noche.mp4", "a": 1}, {"imagen": "noche.mp4", "a": 1}),
               "la pantalla de un teléfono": (tel({"imagen": "gente.jpg"}), tel({"clip": "gente.jpg"})), "un teléfono con un vídeo": (tel({"clip": "noche.mp4"}), tel({"imagen": "noche.mp4"}))}
    for que, planos in parejas.items():
        x, y = (np.asarray(Image.open(montar.foto("V001", [0.5], 270, {**m, "formato": "9:16", "planos": [k]})[0]).convert("RGB"), float) for k in planos)
        sale.append((x.std() > 20 and np.abs(x - y).mean() < 1, f"{que} acierta sea foto o vídeo ({np.abs(x - y).mean():.1f})"))
    x = np.asarray(Image.open(montar.foto("V001", [0.5], 270, {**m, "formato": "9:16", "planos": [{"clip": "noche.mp4", "a": 1, "audio": False, "abajo": {"imagen": "gente.jpg"}}]})[0]).convert("L"), float)
    return [*sale, (min(x[:230].std(), x[250:].std()) > 20, "en una pantalla partida cabe un vídeo y una foto")]


def recortes(v: Path) -> list[tuple[bool, str]]:
    """Un recorte de tijera pierde el fondo sin pedirlo, y quien va de oscuro en un sitio oscuro no sale medio transparente."""
    va = {t: montar._archivos({"tipo": t, "imagen": "uno.jpg"}, "V001", [], None, (0, 1))["imagen"] for t in ("recorte", "foto")}
    shutil.copy(comun.APP / "editor/banco/muestras/nao.jpg", v / "mapa.jpg")
    mapa = [montar._archivos({"tipo": "recorte", "imagen": "mapa.jpg"}, "V001", [], None, (0, 1))["imagen"] for _ in range(2)]  # la segunda, de memoria
    q = np.asarray(Image.open(vision.recorte(v / "uno.jpg")).split()[3])
    dudas = ((q > 20) & (q < 200)).sum() / max(1, (q >= 200).sum())
    return [("recorte_" in va["recorte"] and "recorte_" not in va["foto"], "a la pieza «recorte» se le quita el fondo sola, y a una foto normal no"),
            (dudas < 0.07 and (q >= 200).mean() > 0.2, f"alguien de noche se recorta macizo: {dudas:.0%} a medias"),
            (all(x.endswith("mapa.jpg") for x in mapa), "un mapa, que no tiene figura que recortar, sale entero y no a jirones")]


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
        for ok, que in (*en_jpg(v), *caras_enteras(v), *letra_limpia(v), carrusel_de_fotos(), *recortes(v)):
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
