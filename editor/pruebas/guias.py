"""Que todo lo que enseñan las guías funcione de verdad: monta cada ejemplo y saca una hoja para mirarlo.

    python editor/pruebas/guias.py [guía…]     → editor/pruebas/salida/guia_*.jpg
"""
from __future__ import annotations

import json
import re
import shutil
import struct
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "editor"))
from nucleo import canal, comun, montar, texto  # noqa: E402

SALIDA = Path(__file__).parent / "salida"


def bote() -> bytes:
    """Un cilindro de colores en .glb: lo mínimo para probar el 3D."""
    from math import cos, pi, sin
    n, pos, ix = 24, [], []
    for i in range(n + 1):
        a = 2 * pi * i / n
        pos += [(cos(a) * .3, y, sin(a) * .3) for y in (-.6, .6)]
    for i in range(n):
        ix += [2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 2, 2 * i + 1, 2 * i + 3]
    a, b = b"".join(struct.pack("<3f", *p) for p in pos), b"".join(struct.pack("<H", i) for i in ix)
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1, "material": 0}]}],
         "materials": [{"doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": [.9, .3, .1, 1], "metallicFactor": .2, "roughnessFactor": .4}}], "buffers": [{"byteLength": len(a) + len(b)}],
         "bufferViews": [{"buffer": 0, "byteLength": len(a)}, {"buffer": 0, "byteOffset": len(a), "byteLength": len(b)}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": [-.3, -.6, -.3], "max": [.3, .6, .3]}, {"bufferView": 1, "componentType": 5123, "count": len(ix), "type": "SCALAR"}]}
    t = json.dumps(j).encode()
    t += b" " * (-len(t) % 4)
    x = a + b
    x += b"\0" * (-len(x) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(x)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(x), b"BIN\0") + x


def material(clips: Path) -> None:
    """Los archivos que nombran las guías."""
    from PIL import Image, ImageDraw, ImageFont
    clips.mkdir(parents=True, exist_ok=True)
    m = RAIZ / "editor/banco/muestras/puente.mp4"
    for n in ("yo.mp4", "tu.mp4"):
        shutil.copy(m, clips / n)
    comun.ffmpeg("-i", m, "-vf", "hflip,crop=1200:1080", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", 26, clips / "mesa.mp4")
    comun.ffmpeg("-i", m, "-vf", "hue=h=60,crop=900:1080:900:0", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", 26, clips / "andando.mp4")
    f = ImageFont.truetype(str(RAIZ / "editor/capa/fuentes/inter-tight.woff2"), 90)
    for i, (n, w, h) in enumerate((("foto.jpg", 1200, 1500), ("antigua.jpg", 1000, 1300), ("antes.jpg", 1000, 1300), ("despues.jpg", 1000, 1300), ("captura.png", 780, 1688), ("web.png", 1440, 1800), ("producto.jpg", 1200, 1200), ("logo.png", 600, 300))):
        im = Image.new("RGB", (w, h), ["#d8b48a", "#8d8478", "#59636e", "#f0c75e", "#f6f7f9", "#ffffff", "#e9e4dc", "#222222"][i])
        d = ImageDraw.Draw(im)
        for k in range(9):
            d.rounded_rectangle((60, 120 + k * h // 10, w - 60 - (k * 97) % 300, 120 + k * h // 10 + h // 16), 20, fill=["#7c5c3c", "#4a453e", "#2d343b", "#a3591f", "#d5dae1", "#e4e7ec", "#2f6f5e", "#d9ff2b"][i])
        d.text((70, 20), n, font=f, fill="#111" if i != 7 else "#fff")
        im.save(clips / n)
    (clips / "producto.glb").write_bytes(bote())
    for x in (RAIZ / "editor/banco/muestras").iterdir():  # las guías de los estilos usan las muestras del programa
        if not (clips / x.name).exists():
            (clips / x.name).hardlink_to(x)


def ejemplos(md: str) -> list[dict]:
    """[{clase, linea, texto, escenas}] de una guía."""
    salen, escenas = [], {}
    for x in re.finditer(r"^```(\S+)(?: ([^\n]*))?\n(.*?)^```", md, re.S | re.M):
        n = md[: x.start()].count("\n") + 2
        if x[1] == "js":
            escenas[Path(x[2]).name] = x[3]
        elif x[1] == "json":
            try:
                salen.append({"clase": x[2] or "", "linea": n, "json": json.loads(x[3]), "escenas": dict(escenas)})
            except ValueError as e:
                salen.append({"clase": "mal", "linea": n, "json": str(e), "escenas": {}})
    return salen


def montaje(e: dict, estilo: str) -> dict:
    j = e["json"]
    if e["clase"] == "laminas":
        from nucleo import carrusel
        return {**carrusel.montaje(j, "4:5"), "estilo": estilo}
    m = dict(j) if e["clase"] == "montaje" else {"planos": j} if e["clase"] == "planos" else {"planos": [{"clip": "yo.mp4", "de": 0, "a": 7}], "elementos": [j]}
    m.setdefault("estilo", estilo)
    return m


def dichas(m: dict) -> list[str]:
    """Lo que alguien tiene que decir para que salgan los `al_decir`."""
    salen = []

    def anda(x):
        if isinstance(x, dict):
            for k, v in x.items():
                salen.append(str(v)) if k in ("al_decir", "hasta_decir") else anda(v)
        elif isinstance(x, list):
            [anda(y) for y in x]
    anda(m)
    return salen


def prueba(k: int, guia: str, e: dict, taller: Path, estilo: str) -> tuple[str, list]:
    donde = f"{guia}:{e['linea']}"
    if e["clase"] == "mal":
        return f"✗ {donde}: el JSON está mal: {e['json']}", []
    if e["clase"] not in ("montaje", "planos", "pieza", "laminas"):
        return "", []
    v = f"V{k:03d}"
    try:
        m = montaje(e, estilo)
        d = comun.carpeta(v)
        for n, js in e["escenas"].items():
            (d / "escenas").mkdir(exist_ok=True)
            (d / "escenas" / n).write_text(js, "utf-8")
        for q in dichas(m):
            a, _, n = q.partition("#")
            for i in range(int(n or 1)):
                HABLA.setdefault(v, []).append(a)
        c = montar.compone(v, m)
        t, n = c["total"], 6 if c["total"] > 5 else 4
        fotos = montar.foto(v, [p["fin"] - 0.1 for p in c["planos"]] if e["clase"] == "laminas" else [round(t * (i + 0.7) / (n + 0.2), 2) for i in range(n)], 270, m)
        return f"✓ {donde} · {t:.1f} s", fotos
    except Exception as x:  # noqa: BLE001
        return f"✗ {donde}: {x}", []


HABLA: dict[str, list[str]] = {}


def main() -> None:
    from PIL import Image
    taller, ini = Path(tempfile.mkdtemp(prefix="vc_guias_")), time.time()
    comun.usa(taller, "pruebas")
    canal.abre_canal("Pruebas", True)
    comun.usa(taller, "pruebas")
    fuentes = [(f"guias/{f.stem}", f) for f in sorted((RAIZ / "editor/guias").glob("*.md"))] + [(f"estilos/{f.parent.name}", f) for f in sorted((RAIZ / "editor/estilos").glob("*/guia.md"))]
    pide = sys.argv[1:]
    fuentes = [(n, f) for n, f in fuentes if not pide or n.split("/")[1] in pide]
    todos = [(n, e) for n, f in fuentes for e in ejemplos(f.read_text("utf-8"))]
    material(taller / "material")
    for i, (n, e) in enumerate(todos, 1):
        d = comun.sitio().videos / f"V{i:03d} {n.split('/')[1]}"
        (d / "clips").mkdir(parents=True)
        for x in (taller / "material").iterdir():
            (d / "clips" / x.name).hardlink_to(x)
    real = texto.transcribe

    def transcribe(p, *a, **k):  # se dice lo de siempre y, además, lo que pida cada ejemplo
        v = next((x for x in HABLA if x in str(p)), None)
        ws = [w for q in HABLA.get(v, []) for w in q.split()] if v and any(x in str(p) for x in ("yo.mp4", "puente")) else []
        base = [] if any(x in str(p) for x in ("mesa", "andando")) else "esto es lo que se dice en el clip de prueba para que salgan los subtítulos".split()
        return [{"t": w, "en": round(0.6 + i * 0.32, 2), "fin": round(0.85 + i * 0.32, 2)} for i, w in enumerate((ws + base)[:28])]
    for mod in list(sys.modules.values()):
        if getattr(mod, "transcribe", None) is real:
            mod.transcribe = transcribe
    SALIDA.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        hechos = list(ex.map(lambda x: prueba(x[0], x[1][0], x[1][1], taller, x[1][0].split("/")[1] if x[1][0].startswith("estilos") else "impacto"), enumerate(todos, 1)))
    mal = 0
    for g in dict.fromkeys(n for n, _ in todos):
        filas = [h for h, (n, _) in zip(hechos, todos) if n == g and h[0]]
        for texto_, _ in filas:
            print(texto_, flush=True)
            mal += texto_[0] == "✗"
        ims = [[Image.open(f).convert("RGB") for f in fs] for _, fs in filas if fs]
        if ims:
            w, h = max(i.width for r in ims for i in r), max(i.height for r in ims for i in r)
            cols = 2 if len(ims) > 3 else 1
            ancho = max(len(r) for r in ims) * (w + 6) + 14
            hoja = Image.new("RGB", (cols * ancho, -(-len(ims) // cols) * (h + 10)), "#444")
            for i, r in enumerate(ims):
                for j, im in enumerate(r):
                    hoja.paste(im, ((i % cols) * ancho + j * (w + 6), i // cols * (h + 10)))
            hoja.save(SALIDA / f"guia_{g.replace('/', '_')}.jpg", quality=82)
    shutil.rmtree(taller, ignore_errors=True)
    print(f"{len([h for h in hechos if h[0]])} ejemplos, {mal} mal, {time.time() - ini:.0f} s")
    sys.exit(bool(mal))


if __name__ == "__main__":
    main()
