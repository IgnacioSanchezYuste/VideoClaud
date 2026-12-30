"""Los dibujos del selector de gráficos: una foto y un bucle corto de cada pieza, cada una en un estilo que le sienta bien.
Uso: miniaturas.py [--piezas x,y] [--parte 0/3]   →  editor/estudio/web/piezas/<tipo>.jpg y .mp4"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from muestrario import APP, CAT, muestra

DE_GRUPO = {"titulos": "impacto", "datos": "senal", "fondos": "escaparate", "papel": "expediente", "mapas": "atlas", "pantallas": "senal", "social": "charla", "trazos": "cuaderno", "finales": "bruto", "producto": "escaparate"}
DE_PIEZA = {"cita": "editorial", "fecha": "cine", "capitulo": "cine", "texto": "editorial", "rotulo": "atlas", "nombre": "charla", "marquesina": "bruto", "numeral": "pop", "cuenta_atras": "pop", "palabra": "impacto", "gancho": "impacto",
            "cronologia": "atlas", "barras": "editorial", "tabla": "editorial", "proporcion": "atlas", "lista": "cuaderno", "pasos": "pop", "foto": "diario", "fotos": "diario", "periodico": "expediente", "recorte": "atlas",
            "sello": "expediente", "nota": "cuaderno", "resena": "escaparate", "comentario": "pop", "perfil": "impacto", "cierre": "impacto", "creditos": "cine", "marca_agua": "editorial", "barra": "impacto", "precio": "bruto", "bento": "senal",
            "antes_despues": "escaparate", "confeti": "pop", "estallido": "pop", "pegatina": "pop", "lupa": "expediente"}
FOTO, DESDE, HASTA, POR_S = 1.9, 0.0, 2.6, 15

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--piezas", default=",".join(k for k in CAT if k[0] != "_"))
    a.add_argument("--parte", default="0/1")
    a = a.parse_args()
    sale = APP / "editor/estudio/web/piezas"
    sale.mkdir(exist_ok=True)
    i, n = map(int, a.parte.split("/"))
    por = {}
    for p in a.piezas.split(","):
        por.setdefault(DE_PIEZA.get(p) or DE_GRUPO[CAT[p]["g"]], []).append(p)
    lotes = [(e, ps[k : k + 6]) for e, ps in sorted(por.items()) for k in range(0, len(ps), 6)]
    ts = [DESDE + k / POR_S for k in range(round((HASTA - DESDE) * POR_S))]
    for estilo, ps in lotes[i::n]:
        with tempfile.TemporaryDirectory() as d:
            fs, r = muestra(estilo, ps, "1:1", ts, 300, Path(d))
            for j, p in enumerate(ps):
                suyos = fs[j * len(ts) : (j + 1) * len(ts)]
                lista = Path(d) / f"{p}.txt"
                lista.write_text("".join(f"file '{f}'\nduration {1 / POR_S:.5f}\n" for f in suyos), "utf-8")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-vf", "scale=240:240:flags=lanczos,format=yuv420p", "-r", str(POR_S), "-c:v", "libx264", "-preset", "veryslow", "-crf", "31", "-movflags", "+faststart", sale / f"{p}.mp4"], check=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", suyos[round({"estallido": 0.27}.get(p, FOTO) * POR_S)], "-vf", "scale=240:240:out_range=pc:flags=lanczos,format=yuvj420p", "-q:v", "5", sale / f"{p}.jpg"], check=True)
        print(estilo, " ".join(ps), "→", r["avisos"] or "bien", flush=True)
