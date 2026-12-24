"""Hoja de contactos de las piezas en cada estilo: para ver de un vistazo cómo quedan. También sirve de prueba: si una pieza
falla o se sale de la zona segura, lo dice.  Uso: muestrario.py [--estilos a,b] [--piezas x,y] [--formato 9:16] [--t 0.35,1.6] [--sale hoja.jpg]"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import estilos  # noqa: E402
from nucleo.comun import APP, FORMATOS, FPS, lee  # noqa: E402

CAT = lee(APP / "editor/capa/piezas/catalogo.json", {})


def muestra(estilo: str, piezas: list[str], formato: str, ts: list[float], alto: int, d: Path, dura: float = 4.0, siempre: bool = False) -> tuple[list[Path], dict]:
    F, est = FORMATOS[formato], estilos.resuelve(estilo)
    H = alto
    W = round(H * F["ancho"] / F["alto"] / 2) * 2
    planos, elementos, solo, nf = [], [], [], round(dura * FPS)
    for i, p in enumerate(piezas):
        ej = CAT[p].get("ejemplo", {})
        entera = CAT[p].get("entera")
        e = {"tipo": p, **ej}
        planos.append({"n": i + 1, "f0": i * nf, "nf": nf, "en": i * dura, "clase": "escena", "dom": [], "marco": None, "persona": None, "cara": None, "h": f"p{i}", "e": e if entera else {"tipo": "fondo", **CAT[p].get("sobre", {})}})
        if not entera:
            elementos.append({"en": i * dura, "dura": dura, "h": f"e{i}", **e, "ya": False})
        solo += [i * nf + round(t * FPS) for t in ts]
    if est["siempre"] and siempre:
        elementos += [{"en": 0, "dura": len(piezas) * dura, "h": f"s{i}", **x, "ya": True} for i, x in enumerate(est["siempre"])]
    sub = est["subtitulos"]
    frase = [("esto", 0), ("es", 0), ("lo", 0), ("importante", 1)]
    grupos = [{"en": i * dura + 0.1, "fin": (i + 1) * dura, "palabras": [{"t": t, "en": i * dura + 0.1 + j * 0.2, "fin": i * dura + 0.3 + j * 0.2, "clave": bool(c)} for j, (t, c) in enumerate(frase)]} for i, p in enumerate(piezas)] if siempre else []
    datos = {"ancho": W, "alto": H, "W": F["ancho"], "H": F["alto"], "zona": F["zona"], "fps": FPS, "fotogramas": len(piezas) * nf, "hilos": 2, "idioma": "es", "marca": {"nombre": "Tu marca", "usuario": "@tumarca", "web": "tumarca.com"},
             "estilo": {k: v for k, v in est.items() if k in ("id", "clase", "vars", "mov", "hojas", "modulos")}, "modulos": [], "planos": planos, "elementos": elementos, "mascara": [], "insertos": [], "subtitulos": {"grupos": grupos, "y": sub.get("y", 1200) if formato == "9:16" else F["alto"] * 0.82, "modo": sub.get("modo", "palabras")}, "capas": ["base"]}
    o = {"datos": datos, "salida": str(d / "s"), "almacen": str(d / "a"), "cuadros": str(d), "mapa": {"/_t/": os.environ["VC_MUESTRAS"]} if os.environ.get("VC_MUESTRAS") else {}, "resto": None, "sal": str(time.time()), "solo": solo}
    (d / "o.json").write_text(json.dumps(o), "utf-8")
    p = subprocess.run(["node", str(APP / "editor/capa/render.mjs"), str(d / "o.json")], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"{estilo}: " + "\n".join(p.stderr.strip().splitlines()[-14:]))
    r = json.loads(p.stdout.strip().splitlines()[-1])
    return [d / "s" / "o" / f"{i:05d}.jpg" for i in solo], r


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--estilos", default=",".join(estilos.carpetas()))
    a.add_argument("--piezas", default=",".join(CAT))
    a.add_argument("--formato", default="9:16")
    a.add_argument("--t", default="0.3,1.8")
    a.add_argument("--alto", type=int, default=0)
    a.add_argument("--cols", type=int, default=0)
    a.add_argument("--sale")
    a.add_argument("--entero", action="store_true", help="con subtítulos y con lo que el estilo lleva siempre")
    a = a.parse_args()
    from PIL import Image
    ts, piezas, alto = [float(x) for x in a.t.split(",")], a.piezas.split(","), a.alto or (640 if a.formato != "16:9" else 360)
    todas, mal = [], 0
    for e in a.estilos.split(","):
        with tempfile.TemporaryDirectory() as d:
            fs, r = muestra(e, piezas, a.formato, ts, alto, Path(d), siempre=a.entero)
            todas += [Image.open(f).convert("RGB") for f in fs]
            for x in (*r["fuera"].items(), *r["avisos"].items()):
                mal += 1
                print(f"{e}: {x[0]} → {x[1]}")
    if a.sale:
        w, h = todas[0].size
        cols = a.cols or min(len(todas), len(ts) * len(piezas) if len(ts) * len(piezas) <= 9 else 9 // len(ts) * len(ts) or len(ts))
        hoja = Image.new("RGB", ((w + 6) * cols, (h + 6) * -(-len(todas) // cols)), (120, 120, 120))
        for i, im in enumerate(todas):
            hoja.paste(im, (i % cols * (w + 6), i // cols * (h + 6)))
        hoja.save(a.sale, quality=88)
    print(f"{len(piezas)} piezas × {len(a.estilos.split(','))} estilos: {'bien' if not mal else f'{mal} avisos'}")
