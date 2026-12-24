"""Aprender de un vídeo que te gusta: cómo corta, qué colores usa, cuánto habla y cómo suena. Con eso y mirando la hoja, la IA
hace un estilo propio del canal. Se copia la manera de contar, nunca sus imágenes ni su música."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from . import habla, medios, musica, sonido
from .comun import Fallo, corre, dos, escribe, huella, huella_archivo, lee, nombra, sitio
from .texto import transcribe
from .vistas import hoja_revision


def cortes(p: Path) -> list[float]:
    """Los cambios de plano, por lo que cambia la imagen de un fotograma al siguiente."""
    x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-i", p, "-vf", "fps=12,scale=48:48,format=rgb24", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, 48, 48, 3).astype(np.float32)
    if len(x) < 3:
        return []
    # Se compara el reparto de color, no los píxeles: un movimiento brusco no es un corte
    h = np.stack([np.concatenate([np.histogram(f[..., c][z], 16, (0, 256))[0] for z in (np.s_[:24], np.s_[24:]) for c in range(3)]) for f in x]).astype(np.float32) / (48 * 24)
    d = np.abs(np.diff(h, axis=0)).sum(1) / 6
    pix = np.abs(np.diff(x, axis=0)).mean((1, 2, 3))
    base = np.array([np.median(d[max(0, i - 8) : i + 9]) for i in range(len(d))])
    salen: list[float] = []
    for i in np.flatnonzero((d > 0.22) & (d > base * 3 + 0.05) & (pix > 14)):
        t = (i + 1) / 12
        if not salen or t - salen[-1] > 0.2:
            salen.append(round(t, 2))
    return salen


def colores(p: Path, n: int = 6) -> list[dict]:
    """Los colores que mandan: k-medias sobre unos cuantos fotogramas."""
    d = medios.datos(p)["dura"]
    x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-i", p, "-vf", f"fps={min(4, 40 / max(1, d)):.3f},scale=40:40,format=rgb24", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, 3).astype(np.float32)
    x = x[:: max(1, len(x) // 20000)]
    r = np.random.default_rng(1)
    c = x[r.choice(len(x), n, replace=False)]
    for _ in range(14):
        k = ((x[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.stack([x[k == i].mean(0) if (k == i).any() else c[i] for i in range(n)])
    peso = np.bincount(k, minlength=n) / len(k)
    return [{"color": "#" + "".join(f"{int(round(v)):02x}" for v in c[i]), "peso": round(float(peso[i]), 2)} for i in np.argsort(-peso) if peso[i] > 0.02]


def estudia(p: Path) -> dict:
    """Todo lo que se puede medir de un vídeo de referencia, y una hoja con sus planos para mirarla."""
    d = medios.datos(p)
    if not d["video"]:
        raise Fallo(dos("La referencia tiene que ser un vídeo", "The reference has to be a video"))
    base = sitio().trabajo / "referencias" / f"{p.stem}_{huella(2, huella_archivo(p))}"
    if r := lee(base.with_suffix(".json")):
        return r
    base.parent.mkdir(parents=True, exist_ok=True)
    cs = [t for t in cortes(p) if t < d["dura"] - 0.1]
    planos = np.diff([0, *cs, d["dura"]])
    ws = transcribe(p) if d["audio"] else []
    r = {"archivo": p.name, "dura": d["dura"], "ancho": d["ancho"], "alto": d["alto"], "planos": len(planos), "plano_medio": round(float(np.median(planos)), 2), "plano_max": round(float(np.percentile(planos, 90)), 2), "primer_corte": cs[0] if cs else None,
         "cortes": cs, "colores": colores(p), "habla": {"palabras_s": round(len(ws) / d["dura"], 2), "texto": " ".join(w["t"] for w in ws)[:3000], "primera": habla.frases(ws)[0]["t"] if ws else None} if ws else None}
    if d["audio"]:
        try:
            r["volumen"] = round(float(sonido.mide(p)["input_i"]), 1)
            r["bpm"] = musica.ritmo(p)["bpm"]
        except (Fallo, ValueError, KeyError):
            pass
    medios_ = [((a + b) / 2, f"{b - a:.1f}s") for a, b in zip([0, *cs], [*cs, d["dura"]])]
    paso = max(1, -(-len(medios_) // 40))
    r["hoja"] = str(hoja_revision(p, [(0.05, "inicio"), *medios_[::paso]], base.with_suffix(".png")))
    escribe(base.with_suffix(".json"), r)
    return r


def cuenta(r: dict) -> str:
    t = [f"{r['archivo']}: {r['dura']:.0f} s, {r['ancho']}×{r['alto']}", f"- {r['planos']} planos; el normal dura {r['plano_medio']} s y los largos {r['plano_max']} s. Primer corte: {r['primer_corte'] or 'no hay'} s",
         "- Colores: " + ", ".join(f"{c['color']} ({c['peso'] * 100:.0f} %)" for c in r["colores"])]
    if h := r.get("habla"):
        t.append(f"- Habla a {h['palabras_s']} palabras por segundo. Empieza: «{h['primera']}»")
    if r.get("bpm"):
        t.append(f"- Música o ritmo a {r['bpm']:g} golpes por minuto; volumen {r.get('volumen')} LUFS")
    return "\n".join([*t, f"- Mira la hoja: {nombra(Path(r['hoja']))}"])


def limpia_id(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:30] or "mio"
