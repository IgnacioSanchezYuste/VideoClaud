"""Lo que se grabó a la vez: varias cámaras, o una cámara y un micro aparte. Se sabe por el sonido, sin claqueta ni códigos de tiempo.

    encaja(a, b)      → {"d", "k", "seguro"}: el segundo `t` de `a` es el `t + d + k·t` de `b` (`k`: los relojes de dos aparatos no van igual)
    grupos(video)     → [{"base", "micro", "clips": [{"nombre", "d", "k", "video", "nivel"…}]}]
    pasa(a, b, t)     → el segundo de `b` que toca, o None si no se grabaron a la vez
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from . import medios
from .comun import a_medias, acaba, clips, codigo_de, huella, huella_archivo, sitio

HZ = 100      # rasgos por segundo
SR_ = 8000
SEGURO = 8.5  # cuántas veces por encima del ruido tiene que estar el encaje


def _rasgo(ruta: Path) -> np.ndarray:
    """Cuánto sube la energía en seis bandas, 100 veces por segundo: lo que se parece entre un micro de solapa y un móvil lejos."""
    f = sitio().trabajo / "juntos" / f"{huella(2, huella_archivo(ruta))}.npy"
    if f.exists():
        return np.load(f).astype(np.float32)
    x = medios.sonido(ruta, sr=SR_, canales=1).reshape(-1)
    paso, n = SR_ // HZ, 256
    if len(x) < n * 4:
        return np.zeros((0, 6), np.float32)
    filas = (len(x) - n) // paso
    bordes = [2, 5, 9, 15, 26, 48, 100]  # casillas de 31 Hz: de 60 a 3100 Hz
    v, salen = np.hanning(n).astype(np.float32), np.zeros((filas, 6), np.float32)
    for a in range(0, filas, 20000):  # por trozos: una hora no cabe de golpe
        i = np.arange(a, min(filas, a + 20000))[:, None] * paso + np.arange(n)
        e = np.abs(np.fft.rfft(x[i] * v, axis=1)) ** 2
        salen[a : a + len(i)] = np.log(np.stack([e[:, p:q].mean(1) for p, q in zip(bordes, bordes[1:])], 1) + 1e-7)
    d = np.maximum(0, np.diff(salen, axis=0, prepend=salen[:1]))
    d = np.minimum(d, np.percentile(d, 99, axis=0) + 1e-6)  # que un golpe no mande sobre todo lo demás
    d = (d - d.mean(0)) / (d.std(0) + 1e-6)
    f.parent.mkdir(parents=True, exist_ok=True)
    m = a_medias(f)
    np.save(m, d.astype(np.float16))
    acaba(m, f)
    return d.astype(np.float32)


def _cruza(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """(desfase en casillas, cuántas veces sobresale) entre dos rasgos: a[i] suena como b[i + desfase]."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    r = np.zeros(n, np.float32)
    for c in range(a.shape[1]):
        r += np.fft.irfft(np.conj(np.fft.rfft(a[:, c], n)) * np.fft.rfft(b[:, c], n), n).astype(np.float32)
    s = np.arange(n)
    s[n // 2 :] -= n
    junto = np.minimum(len(a), len(b) - s) - np.maximum(0, -s)  # cuánto se solapan en cada desfase
    vale = junto > min(300, 0.5 * min(len(a), len(b)))
    if not vale.any():
        return 0.0, 0.0
    r = np.where(vale, r / np.sqrt(np.maximum(junto, 1) * a.shape[1]), 0)
    k = int(r.argmax())
    lejos = vale & (np.abs(s - s[k]) > HZ // 2)
    ruido = r[lejos].std() if lejos.any() else 1.0
    y0, y1, y2 = r[k - 1], r[k], r[(k + 1) % n]
    fino = (y0 - y2) / (2 * (y0 - 2 * y1 + y2)) if y0 - 2 * y1 + y2 < 0 else 0.0
    return float(s[k] + np.clip(fino, -0.5, 0.5)), float(r[k] / max(ruido, 1e-6))


def _afina(a: Path, b: Path, t: float, d: float, dura: float = 6.0) -> tuple[float, float] | None:
    """El desfase con la onda de verdad, en el segundo `t` de `a`: (desfase, lo claro que se ve)."""
    if t < 0 or t + d - 0.2 < 0:
        return None
    x = medios.sonido(a, t, t + dura, sr=SR_, canales=1).reshape(-1)
    y = medios.sonido(b, t + d - 0.2, t + d + dura + 0.2, sr=SR_, canales=1).reshape(-1)
    if len(x) < SR_ * 2 or len(y) < len(x) * 0.8 or np.abs(x).max() < 1e-4 or np.abs(y).max() < 1e-4:
        return None
    n = 1 << int(np.ceil(np.log2(len(x) + len(y))))
    g = np.conj(np.fft.rfft(x, n)) * np.fft.rfft(y, n)
    f = np.fft.rfftfreq(n, 1 / SR_)
    g = g / (np.abs(g) ** 0.8 + 1e-9) * ((f > 120) & (f < 3400))
    r = np.fft.irfft(g, n)[: int(0.4 * SR_)]
    e = np.convolve(np.abs(r), np.ones(9) / 9, "same")
    k = int(e.argmax())
    return d - 0.2 + k / SR_, float(e[k] / (np.median(e) + 1e-9))


@lru_cache(256)
def _encaja(a: str, b: str, _ha: str, _hb: str) -> tuple | None:
    ra, rb = _rasgo(Path(a)), _rasgo(Path(b))
    if len(ra) < 200 or len(rb) < 200:
        return None
    d, z = _cruza(ra, rb)
    if z < SEGURO:
        return None
    d /= HZ
    de, hasta = max(0.0, -d), min(len(ra) / HZ, len(rb) / HZ - d)
    # La onda, en unos cuantos sitios repartidos: así sale también lo que se va separando un reloj del otro
    ps = [(t, q[0]) for t in np.linspace(de + 0.2, max(de + 0.2, hasta - 6.5), 7) if (q := _afina(Path(a), Path(b), float(t), d)) and q[1] > 6]
    if len(ps) >= 2:
        t, y = np.array(ps).T
        medio = np.median(y)
        bien = np.abs(y - medio) < 0.12
        t, y = t[bien], y[bien]
        if len(t) >= 4 and np.ptp(t) > 240:
            k, d = np.polyfit(t, y, 1)
            if abs(k) < 4e-4 and np.abs(y - (d + k * t)).max() < 0.03:
                return float(d), float(k), z
        d = float(np.median(y)) if len(y) else d
    elif ps:
        d = ps[0][1]
    return float(d), 0.0, z


def encaja(a: Path, b: Path) -> dict | None:
    if a == b:
        return {"d": 0.0, "k": 0.0, "seguro": 99.0}
    x, y = (str(a), huella_archivo(a)), (str(b), huella_archivo(b))
    if x <= y:
        r = _encaja(x[0], y[0], x[1], y[1])
        return {"d": round(r[0], 4), "k": r[1], "seguro": round(r[2], 1)} if r else None
    r = _encaja(y[0], x[0], y[1], x[1])
    return {"d": round(-r[0] / (1 + r[1]), 4), "k": 1 / (1 + r[1]) - 1, "seguro": round(r[2], 1)} if r else None


def pasa(a: Path, b: Path, t: float) -> float | None:
    r = encaja(a, b)
    return None if r is None else t + r["d"] + r["k"] * t


def _limpio(ruta: Path) -> float:
    """Lo claro que se oye: cuánto sobresale la voz del ruido de fondo, en dB."""
    f = medios.sonido(ruta, sr=SR_, canales=1, a=600).reshape(-1)
    n = SR_ // 20
    if len(f) < n * 20:
        return 0.0
    e = 10 * np.log10((f[: len(f) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-9)
    return float(np.percentile(e, 92) - np.percentile(e, 12))


def grupos(video: str) -> list[dict]:
    """Los clips de un vídeo que se grabaron a la vez. `base`: el vídeo por el que se corta. `micro`: el que mejor se oye."""
    con = [c for c in clips(codigo_de(video)) if not medios.es_foto(c) and medios.datos(c)["audio"] and medios.datos(c)["dura"] > 3]
    if not 1 < len(con) <= 24:
        return []
    libres, salen = sorted(con, key=lambda c: (not medios.datos(c)["video"], -medios.datos(c)["dura"])), []
    while libres:
        base = libres.pop(0)
        suyos = [(c, r) for c in libres if (r := encaja(base, c))]
        if not suyos:
            continue
        libres = [c for c in libres if c not in [x for x, _ in suyos]]
        gente = [{"nombre": c.name, "video": bool(medios.datos(c)["video"]), "dura": round(medios.datos(c)["dura"], 2), "claro": round(_limpio(c), 1), **r} for c, r in [(base, encaja(base, base)), *suyos]]
        if not gente[0]["video"]:
            continue
        # Un micro aparte casi siempre es mejor aunque no lo parezca: por eso parte con ventaja
        micro = max(gente, key=lambda x: x["claro"] + (0 if x["video"] else 12) + min(0, (x["dura"] - gente[0]["dura"] * 0.8)) * 0.5)
        salen.append({"base": base.name, "micro": micro["nombre"], "clips": gente})
    return salen
