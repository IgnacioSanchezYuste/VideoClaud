"""Los instrumentos de la música: muestras reales de dominio público (editor/banco/instrumentos) y sintetizadores propios.

Cada nota sale en estéreo a 48 kHz y a un volumen parecido (unos −20 dB), para que la mezcla se haga con números.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from . import medios
from .comun import APP, SR, Fallo, lee

BANCO = APP / "editor/banco/instrumentos"
F = np.float32


def hz(midi: float) -> float:
    return 440 * 2 ** ((midi - 69) / 12)


@lru_cache(maxsize=None)
def indice() -> dict:
    return lee(BANCO / "instrumentos.json")


@lru_cache(maxsize=None)
def _muestras(nombre: str) -> tuple[list, np.ndarray]:
    m = indice()[nombre]["m"]
    x = medios.sonido(BANCO / f"{nombre}.opus")
    trozos = [x[int(a * SR) : int((a + d) * SR)] for *_, a, d in m]
    return trozos, np.array([c[0] if len(c) > 2 else 0.0 for c in m])


# ---------------------------------------------------------------- muestras
def _afina(x: np.ndarray, semitonos: float) -> np.ndarray:
    """Cambia la altura leyendo más deprisa o más despacio (interpolación cúbica)."""
    if abs(semitonos) < 0.01:
        return x
    r = 2 ** (semitonos / 12)
    p = np.arange(int((len(x) - 4) / r)) * r + 1
    i = p.astype(np.int64)
    f = (p - i)[:, None].astype(F)
    a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def _alarga(x: np.ndarray, n: int) -> np.ndarray:
    """Una nota sostenida, tan larga como haga falta: repite el centro fundiendo un trozo con otro."""
    if len(x) >= n:
        return x[:n]
    a, z = min(int(1.3 * SR), len(x) // 3), int(len(x) - min(0.25 * SR, len(x) * 0.08))
    k = min(int(0.7 * SR), (z - a) // 3)
    sube = np.sin(np.linspace(0, np.pi / 2, k, dtype=F))[:, None]
    y, tapa = [x[: z - k]], x[z - k : z] * sube[::-1]
    largo = z - k
    while largo < n:
        t = x[a : z].copy()
        t[:k] = t[:k] * sube + tapa
        y.append(t[: len(t) - k])
        largo += len(t) - k
        tapa = t[len(t) - k :] * sube[::-1]
    return np.concatenate(y)[:n]


def _forma(x: np.ndarray, ataque: float = 0.0, suelta: float = 0.0) -> np.ndarray:
    n = len(x)
    if (a := min(int(ataque * SR), n)) > 1:
        x[:a] *= np.sin(np.linspace(0, np.pi / 2, a, dtype=F))[:, None] ** 1.5
    if (s := min(int(suelta * SR), n)) > 1:
        x[-s:] *= np.linspace(1, 0, s, dtype=F)[:, None] ** 1.5
    return x


# Dos capas de fuerza de un mismo instrumento
CAPAS = {"chelos": "chelos_fuerte", "violas": "violas_fuerte", "violines": "violines_fuerte", "piano_suave": "piano"}


def _de_muestra(nombre: str, midi: float, seg: float, vel: float, vuelta: int, ataque: float, suelta: float) -> np.ndarray:
    if nombre in CAPAS and vel > 0.72:
        nombre = CAPAS[nombre]
    trozos, alturas = _muestras(nombre)
    d = np.abs(alturas - midi)
    cerca = np.flatnonzero(d <= d.min() + 0.6)
    i = cerca[vuelta % len(cerca)]
    x = _afina(trozos[i], midi - alturas[i])
    if indice()[nombre].get("sostiene"):
        x = _forma(_alarga(x, int((seg + suelta) * SR)).copy(), ataque, suelta or 0.3)
    elif seg:
        n = min(len(x), int((seg + max(suelta, 0.12)) * SR))
        x = _forma(x[:n].copy(), ataque, max(suelta, 0.12) if n < len(x) else 0)
    return x


# ---------------------------------------------------------------- sintetizadores
N = 2048


@lru_cache(maxsize=None)
def _tablas(forma: str) -> tuple[np.ndarray, np.ndarray]:
    """Un ciclo de la onda con cada vez más armónicos: moverse entre ellas es abrir un filtro."""
    hs = np.geomspace(1, 400, 44)
    k = np.arange(1, N // 2 - 1)
    amp = {"sierra": 1 / k, "cuadrada": np.where(k % 2, 1 / k, 0), "pulso": np.abs(np.sin(np.pi * k * 0.22)) / k}[forma]
    t = np.zeros((len(hs), N + 1), F)
    for i, h in enumerate(hs):
        e = np.zeros(N // 2 + 1, complex)
        e[1 : N // 2 - 1] = -1j * amp * 1 / np.sqrt(1 + (k / h) ** 7) * (1 + 0.5 * np.exp(-(((k - h) / (0.25 * h + 0.6)) ** 2)))
        t[i, :N] = np.fft.irfft(e) * N / 2
    t[:, N] = t[:, 0]
    return np.log(hs), t


def onda(forma: str, f, n: int, corte, fase: float = 0.0) -> np.ndarray:
    """Oscilador con filtro: `f` y `corte` en hercios, fijos o uno por muestra."""
    lh, t = _tablas(forma)
    f = np.broadcast_to(np.asarray(f, np.float64), n)
    c = np.log(np.clip(np.broadcast_to(corte, n) / f, 1, np.minimum(390, 14000 / f)))
    i = np.interp(c, lh, np.arange(len(lh)))
    i0 = np.minimum(i.astype(np.int32), len(lh) - 2)
    a = (i - i0).astype(F)
    p = ((np.cumsum(f) / SR + fase) % 1) * N
    p0 = p.astype(np.int32)
    b = (p - p0).astype(F)
    plano = t.ravel()
    z = i0.astype(np.int64) * (N + 1) + p0
    y0 = plano[z] * (1 - b) + plano[z + 1] * b
    z += N + 1
    return y0 * (1 - a) + (plano[z] * (1 - b) + plano[z + 1] * b) * a


def _tiempo(seg: float) -> np.ndarray:
    return np.arange(int(seg * SR), dtype=np.float64) / SR


def _env(t: np.ndarray, seg: float, a: float, d: float, s: float, r: float) -> np.ndarray:
    """Ataque, caída, sostenido y suelta."""
    e = np.minimum(1, t / max(a, 1e-4)) * (s + (1 - s) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4)))
    return (e * np.clip(1 - (t - seg) / max(r, 1e-3), 0, 1) ** 1.5).astype(F)


def _coro_de_sierras(forma: str, f: float, n: int, corte, voces: int = 5, desafina: float = 11, abre: float = 0.8, azar=None) -> np.ndarray:
    azar = azar or np.random.default_rng(int(f * 7))
    y = np.zeros((n, 2), F)
    for i in range(voces):
        q = 0.0 if voces == 1 else i / (voces - 1) * 2 - 1
        x = onda(forma, f * 2 ** (q * desafina / 1200), n, corte, azar.random())
        p = q * abre * (1 if i % 2 else -1)
        y[:, 0] += x * np.sqrt((1 - p) / 2)
        y[:, 1] += x * np.sqrt((1 + p) / 2)
    return y / np.sqrt(voces)


def _iguala(y: np.ndarray, vel: float = 1.0, db: float = -20.0, tramo: float = 0.25) -> np.ndarray:
    if y.ndim == 1:
        y = np.repeat(y[:, None], 2, 1)
    n = min(len(y), int(tramo * SR))
    k = max(1, len(y) // n)
    m = y[: k * n].mean(1).reshape(k, -1)
    r = np.sqrt((m**2).mean(1)).max() + 1e-9
    return (y * (10 ** (db / 20) / r)).astype(F)


def _colchon(f, seg, vel, corte=900.0, ataque=0.5, suelta=0.8, forma="sierra", desafina=13, **_):
    t = _tiempo(seg + suelta)
    c = corte * (0.55 + 0.45 * np.minimum(1, t / max(ataque * 2, 0.1))) * (1 + 0.12 * np.sin(2 * np.pi * 0.17 * t + f)) * (0.6 + 0.6 * vel)
    return _iguala(_coro_de_sierras(forma, f, len(t), c, 5, desafina) * _env(t, seg, ataque, 1, 1, suelta)[:, None], tramo=0.5)


def _pulsa(f, seg, vel, corte=4200.0, cae=0.16, forma="sierra", suelta=0.25, dura=0.45, voces=3, **_):
    t = _tiempo(min(seg, 1.2) + suelta)
    c = 260 + corte * (0.4 + 0.8 * vel) * np.exp(-t / cae)
    return _iguala(_coro_de_sierras(forma, f, len(t), c, voces, 8, 0.7) * (_env(t, min(seg, 1.2), 0.002, dura, 0.05, suelta))[:, None])


def _organo(f, seg, vel, **_):
    t = _tiempo(seg + 0.09)
    y = sum(a * np.sin(2 * np.pi * f * k * t + k) * np.exp(-t * d) for k, a, d in ((1, 1, 1.5), (2, 0.55, 2), (3, 0.32, 3), (4, 0.2, 4), (6, 0.12, 9), (8, 0.06, 12)))
    y += 0.18 * onda("sierra", f, len(t), 600 + 2600 * vel * np.exp(-t / 0.09))
    e = _env(t, seg, 0.003, 0.5, 0.45, 0.08)
    d = int(0.0007 * SR)
    return _iguala(np.stack([y * e, np.concatenate([np.zeros(d), (y * e)[:-d]])], 1))


def _bajo(f, seg, vel, corte=700.0, sub=0.8, cae=0.22, forma="sierra", satura=1.3, **_):
    t = _tiempo(seg + 0.06)
    c = f * 1.5 + corte * (0.4 + 0.8 * vel) * np.exp(-t / cae)
    y = onda(forma, f, len(t), c, 0.0) * 0.8 + sub * np.sin(2 * np.pi * f * t)
    return _iguala(np.tanh(satura * y) * _env(t, seg, 0.004, 0.5, 0.65, 0.05), tramo=0.12)


def _bajo_redondo(f, seg, vel, **_):
    t = _tiempo(seg + 0.07)
    y = np.sin(2 * np.pi * f * t) + 0.32 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.35) + 0.14 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.12)
    return _iguala(np.tanh(1.5 * y) * _env(t, seg, 0.005, 0.7, 0.6, 0.06), tramo=0.12)


def _bajo_slap(f, seg, vel, **_):
    t = _tiempo(min(seg, 0.6) + 0.05)
    c = f * 2 + 5200 * vel * np.exp(-t / 0.045)
    y = onda("pulso", f, len(t), c) + 0.7 * np.sin(2 * np.pi * f * t) + 0.35 * onda("sierra", f * 2, len(t), 200 + 3000 * np.exp(-t / 0.02))
    return _iguala(np.tanh(1.6 * y) * _env(t, min(seg, 0.6), 0.001, 0.25, 0.35, 0.04), tramo=0.1)


def _808(f, seg, vel, desde=0.0, satura=2.4, **_):
    """Grave de trap. Se satura para que también se oiga en el altavoz de un móvil. `desde`: semitonos desde los que resbala."""
    t = _tiempo(seg + 0.06)
    g = f * (1 + 1.6 * np.exp(-t / 0.012)) * 2 ** (desde / 12 * np.exp(-t / 0.05))
    y = np.sin(2 * np.pi * np.cumsum(g) / SR) * np.exp(-t / max(0.7, seg * 0.9))
    y = np.tanh(satura * y) + 0.16 * np.tanh(6 * y)
    return _iguala(y * _env(t, seg, 0.002, 1, 1, 0.05), tramo=0.12)


def _campana(f, seg, vel, razon=3.5, indice=2.2, cae=0.9, **_):
    t = _tiempo(min(max(seg, 0.4), 2.5) + 0.8)
    y = np.sin(2 * np.pi * f * t + indice * vel * np.exp(-t / (cae * 0.35)) * np.sin(2 * np.pi * f * razon * t)) * np.exp(-t / cae)
    y2 = np.sin(2 * np.pi * f * 1.003 * t + indice * 0.8 * vel * np.exp(-t / (cae * 0.3)) * np.sin(2 * np.pi * f * razon * 1.001 * t + 1)) * np.exp(-t / cae)
    return _iguala(np.stack([y + 0.4 * y2, 0.4 * y + y2], 1))


def _cencerro(f, seg, vel, **_):
    t = _tiempo(min(seg, 0.5) + 0.25)
    y = onda("cuadrada", f, len(t), 5200) + 0.8 * onda("cuadrada", f * 1.4826, len(t), 6400)
    return _iguala(np.tanh(1.8 * y * (np.exp(-t / 0.025) * 0.6 + np.exp(-t / 0.22) * 0.6)), tramo=0.1)


def _coro(f, seg, vel, ataque=0.45, suelta=0.7, vocal="a", **_):
    """Un coro sintético: armónicos con la forma de una vocal, varias voces que vibran cada una a su aire."""
    t = _tiempo(seg + suelta)
    forman = {"a": ((680, 90, 1), (1120, 110, 0.55), (2700, 190, 0.25), (3400, 260, 0.14)), "o": ((430, 80, 1), (820, 100, 0.4), (2600, 190, 0.1), (3300, 250, 0.06)), "u": ((330, 70, 1), (680, 90, 0.2), (2400, 200, 0.05), (3200, 250, 0.03))}[vocal]
    k = np.arange(1, N // 2 - 1)
    fk = k * f
    e = np.zeros(N // 2 + 1, complex)
    amp = sum(g / (1 + ((fk - c) / b) ** 2) for c, b, g in forman) * k**-1.0 * (fk < 7000) / (1 + (fk / 3800) ** 4)
    azar = np.random.default_rng(int(f * 13) + ord(vocal))
    e[1 : N // 2 - 1] = amp * np.exp(2j * np.pi * azar.random(len(k)))
    tabla = np.fft.irfft(e) * N
    tabla = np.append(tabla, tabla[0])
    y = np.zeros((len(t), 2), F)
    for i in range(6):
        v = f * 2 ** ((azar.normal(0, 7) + 16 * np.minimum(1, t / 0.8) * np.sin(2 * np.pi * azar.uniform(4.6, 5.8) * t + azar.uniform(0, 6))) / 1200)
        x = np.interp(((np.cumsum(v) / SR + azar.random()) % 1) * N, np.arange(N + 1), tabla)
        p = i / 5 * 1.6 - 0.8
        y += (x[:, None] * np.sqrt([(1 - p) / 2, (1 + p) / 2])).astype(F)
    aire = _filtra(np.random.default_rng(3).normal(size=len(t)), 900, 5200, 1) * 0.012 * np.abs(y).max()
    return _iguala((y + aire[:, None].astype(F)) * _env(t, seg, ataque, 1, 1, suelta)[:, None], tramo=0.5)


def _cuerda(f, seg, vel, brillo=0.55, apaga=1.0, suelta=0.12, pua=0.17, **_):
    """Guitarra: una cuerda pulsada (Karplus-Strong) con el sitio de la púa y la caja."""
    p = max(8, int(SR / f))
    n = int((seg + suelta) * SR * (SR / p) / f) + p * 2
    azar = np.random.default_rng(int(f * 11) + int(vel * 50))
    c = azar.uniform(-1, 1, p)
    for _i in range(1 + int((1 - brillo * (0.5 + 0.6 * vel)) * 7)):
        c = 0.5 * (c + np.roll(c, 1))
    c -= np.roll(c, int(p * pua)) * 0.9
    c -= c.mean()
    g = 0.5 ** (1 / (f * 1.1 * apaga)) if f > 0 else 1  # a la mitad cada 1,1 s
    s = 0.12 + 0.3 * (1 - brillo)
    trozos, u = [c], c
    for _i in range(n // p):
        u = g * ((1 - s) * u + s * 0.5 * (np.roll(u, 1) + np.roll(u, -1)))
        trozos.append(u)
    y = np.concatenate(trozos)[:n]
    y = np.interp(np.arange(int((seg + suelta) * SR)) * (f * p / SR), np.arange(len(y)), y)
    t = np.arange(int(0.12 * SR)) / SR  # la caja de madera: cuatro resonancias cortas
    caja = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * h * t) for h, d, a in ((104, 0.05, 0.5), (205, 0.035, 0.6), (390, 0.02, 0.35), (640, 0.012, 0.2)))
    m = 1 << int(np.ceil(np.log2(len(y) + len(caja))))
    cuerpo = np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(caja, m), m)[: len(y)]
    y = y / (np.abs(y).max() + 1e-9) + 0.55 * cuerpo / (np.abs(cuerpo).max() + 1e-9)
    e = np.ones(len(y))
    r = int(suelta * SR)
    e[-r:] = np.linspace(1, 0, r) ** 1.5
    return _iguala(y * e)


def _solista(f, seg, vel, corte=2600.0, forma="cuadrada", **_):
    t = _tiempo(seg + 0.12)
    v = f * 2 ** (0.18 * np.clip((t - 0.18) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.3 * t) / 12)
    y = _coro_de_sierras(forma, f, len(t), corte * (0.5 + 0.7 * vel), 1)[:, 0] * 0.4 + onda(forma, v, len(t), corte * (0.5 + 0.7 * vel) * (0.7 + 0.5 * np.exp(-t / 0.2)))
    return _iguala(y * _env(t, seg, 0.012, 0.4, 0.75, 0.1))


def _zumbido(f, seg, vel, corte=420.0, ataque=1.2, suelta=1.5, **_):
    t = _tiempo(seg + suelta)
    c = corte * (1 + 0.5 * np.sin(2 * np.pi * 0.09 * t + f) + 0.25 * np.sin(2 * np.pi * 0.23 * t))
    y = _coro_de_sierras("sierra", f, len(t), c, 4, 18, 0.9) + 0.5 * _coro_de_sierras("sierra", f * 1.5, len(t), c * 0.7, 2, 9, 0.9)
    return _iguala(y * _env(t, seg, ataque, 1, 1, suelta)[:, None], tramo=0.5)


SINTES = {
    "colchon": _colchon, "pulsada": _pulsa, "arpegio": lambda f, s, v, **k: _pulsa(f, s, v, **{"forma": "pulso", "corte": 3600, "cae": 0.1, "dura": 0.22, "voces": 2, **k}), "organo": _organo, "bajo": _bajo, "bajo_redondo": _bajo_redondo,
    "bajo_slap": _bajo_slap, "808": _808, "campana": _campana, "cencerro_fm": _cencerro, "coro": _coro, "guitarra": _cuerda, "guitarra_tapada": lambda f, s, v, **k: _cuerda(f, 0.09, v, brillo=0.8, apaga=0.05, suelta=0.05), "solista": _solista,
    "zumbido": _zumbido, "sub": lambda f, s, v, **k: _iguala(np.sin(2 * np.pi * f * _tiempo(s + 0.1)) * _env(_tiempo(s + 0.1), s, 0.02, 1, 1, 0.09)),
}


@lru_cache(maxsize=900)
def _nota(nombre: str, midi: float, seg: float, vel: float, vuelta: int, ataque: float, suelta: float, mas: tuple) -> np.ndarray:
    if nombre in SINTES:
        k = dict(mas)
        if ataque:
            k["ataque"] = ataque
        if suelta:
            k["suelta"] = suelta
        return SINTES[nombre](hz(midi), seg, vel, **k)
    if nombre not in indice():
        raise Fallo(f"No existe el instrumento «{nombre}»")
    return _de_muestra(nombre, midi, seg, vel, vuelta, ataque, suelta)


def nota(nombre: str, midi: float, seg: float, vel: float = 0.8, vuelta: int = 0, ataque: float = 0.0, suelta: float = 0.0, **mas) -> np.ndarray:
    """Una nota. La fuerza cambia el volumen y, en los sintetizadores, también el brillo."""
    x = _nota(nombre, round(float(midi), 2), round(float(seg), 2), round(float(vel), 1), vuelta % 4, ataque, suelta, tuple(sorted(mas.items())))
    return x * F(0.25 + 0.75 * vel * vel if vel < 1 else vel)


# ---------------------------------------------------------------- percusión
def _filtra(x: np.ndarray, lo: float = 0, hi: float = 0, orden: int = 4) -> np.ndarray:
    n = 1 << int(np.ceil(np.log2(len(x) + 512)))
    w = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    g = np.ones(len(w))
    if lo:
        g /= np.sqrt(1 + (lo / w) ** (2 * orden))
    if hi:
        g /= np.sqrt(1 + (w / hi) ** (2 * orden))
    return np.fft.irfft(np.fft.rfft(x, n) * g, n)[: len(x)]


def _bombo(fin, ini, baja, cae, satura, clic=0.25):
    t = _tiempo(cae * 3.2)
    y = np.sin(2 * np.pi * np.cumsum(fin + (ini - fin) * np.exp(-t * baja) + 900 * np.exp(-t * 700)) / SR) * np.exp(-((t / cae) ** 1.4))
    y = np.tanh(satura * y) / np.tanh(satura)
    r = np.random.default_rng(1).normal(size=len(t)) * np.exp(-t / 0.0025)
    return y + clic * _filtra(r, 1800, 9000)


def _caja(tono, ruido, cae, lo=1400, hi=9500):
    t = _tiempo(max(0.3, cae * 4))
    y = np.sin(2 * np.pi * np.cumsum(tono * (1 + 0.5 * np.exp(-t * 90))) / SR) * np.exp(-t / 0.055) + 0.5 * np.sin(2 * np.pi * tono * 1.74 * t) * np.exp(-t / 0.035)
    r = _filtra(np.random.default_rng(2).normal(size=(len(t))), lo, hi, 2) * (np.exp(-t / cae) + 0.8 * np.exp(-t / 0.012))
    return np.tanh(1.5 * (0.7 * y + ruido * r / (np.abs(r).max() + 1e-9) * 1.6))


def _palma(semilla=4, cae=0.09, lo=900, hi=7000):
    t = _tiempo(0.4)
    z = np.random.default_rng(semilla)
    y = np.zeros((len(t), 2))
    for c in range(2):
        r = _filtra(z.normal(size=len(t)), lo, hi, 2)
        e = sum(np.where(t >= d, np.exp(-(t - d) / 0.006), 0) for d in (0, 0.0105 + 0.001 * c, 0.022)) * 0.8 + np.where(t >= 0.03, np.exp(-(t - 0.03) / cae), 0)
        y[:, c] = r * e
    return np.tanh(1.4 * y / (np.abs(y).max() + 1e-9))


def _metal(cae, hp=7000, base=1.0):
    t = _tiempo(cae * 6)
    y = sum(np.sign(np.sin(2 * np.pi * f * base * t + i)) for i, f in enumerate((417.3, 619.8, 751.2, 1062, 1100, 1637)))
    y = _filtra(y, hp, 17000, 3) + 0.5 * _filtra(np.random.default_rng(5).normal(size=len(t)) * 2, hp, 16000, 2)
    return y * (np.exp(-t / cae) * 0.8 + 0.5 * np.exp(-t / 0.004))


def _roce(seg=0.06, lo=5200):
    t = _tiempo(seg * 2)
    return _filtra(np.random.default_rng(8).normal(size=len(t)), lo, 13000, 2) * np.sin(np.pi * np.minimum(1, t / (seg * 2))) ** 1.5


def _aro(f=1750):
    t = _tiempo(0.09)
    return (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 0.61 * t)) * np.exp(-t / 0.012)


GOLPES = {
    "bombo_casa": lambda: _bombo(50, 200, 42, 0.17, 2.0), "bombo_trap": lambda: _bombo(48, 240, 55, 0.13, 2.4, 0.35), "bombo_lofi": lambda: _filtra(_bombo(56, 150, 34, 0.15, 1.6, 0.12), 0, 3800, 2), "bombo_electro": lambda: _bombo(47, 270, 60, 0.16, 2.8, 0.4),
    "bombo_funk": lambda: _bombo(58, 180, 50, 0.12, 1.8, 0.45), "bombo_cine": lambda: _bombo(36, 120, 20, 0.42, 1.7, 0.15), "latido": lambda: _filtra(_bombo(44, 90, 26, 0.16, 1.2, 0.0), 0, 900, 2), "caja_trap": lambda: _caja(205, 0.9, 0.11), "caja_lofi": lambda: _filtra(_caja(185, 0.75, 0.09, 1000, 6500), 0, 6000, 2),
    "caja_electro": lambda: _caja(190, 1.0, 0.14, 1200, 11000), "caja_funk": lambda: _caja(215, 0.8, 0.085), "palma_sinte": _palma, "palma_corta": lambda: _palma(6, 0.045, 1100, 8000), "chas": lambda: _palma(9, 0.02, 1900, 9000)[: int(0.12 * SR)], "charles_sinte": lambda: _metal(0.028), "charles_sinte_abierto": lambda: _metal(0.2, 6500),
    "charles_suave": lambda: _metal(0.02, 8200, 1.13), "roce": _roce, "aro": _aro, "tic": lambda: _filtra(_aro(3400), 1500, 0)[: int(0.03 * SR)], "clic_digital": lambda: _aro(5200)[: int(0.02 * SR)],
}


@lru_cache(maxsize=None)
def _golpe(nombre: str, vuelta: int, tono: float) -> np.ndarray:
    if nombre in GOLPES:
        x = GOLPES[nombre]().astype(F)
        x = np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x
        x = x * F(0.5 / (np.abs(x).max() + 1e-9))
    else:
        trozos, _ = _muestras(nombre)
        x = trozos[vuelta % len(trozos)]
    return _afina(x, tono) if tono else x


def golpe(nombre: str, vel: float = 0.8, vuelta: int = 0, tono: float = 0.0) -> np.ndarray:
    n = 1 if nombre in GOLPES else len(indice()[nombre]["m"]) if nombre in indice() else 0
    if not n:
        raise Fallo(f"No existe el golpe «{nombre}»")
    return _golpe(nombre, vuelta % n, round(tono, 2)) * F(vel**1.5)


@lru_cache(maxsize=32)
def subida(seg: float, tono: float = 0.0) -> np.ndarray:
    """Ruido que se abre y crece hasta el momento justo (el final del trozo)."""
    n = int(seg * SR)
    t = np.linspace(0, 1, n)
    z = np.random.default_rng(12)
    y = np.zeros((n, 2))
    bandas = np.geomspace(300, 9000, 9)
    for c in range(2):
        r = z.normal(size=n)
        for i, b in enumerate(bandas):
            y[:, c] += _filtra(r, b * 0.75, b * 1.35, 2) * np.exp(-(((t * 9.5 - i) / 1.9) ** 2))
    return _iguala((y * (t**2.2)[:, None]).astype(F), tramo=0.2)


@lru_cache(maxsize=8)
def vinilo(seg: float) -> np.ndarray:
    """Chasquidos y siseo de disco."""
    n = int(seg * SR)
    z = np.random.default_rng(21)
    y = np.zeros((n, 2))
    for c in range(2):
        d = np.zeros(n)
        k = z.integers(0, n, int(seg * 9))
        d[k] = z.normal(size=len(k)) * z.exponential(1, len(k))
        y[:, c] = _filtra(d, 900, 7000, 1) * 9 + _filtra(z.normal(size=n), 500, 6000, 1) * 0.045
    return _iguala(y.astype(F), db=-30, tramo=1.0)
