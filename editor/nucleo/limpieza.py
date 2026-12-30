"""La voz, como si la hubieras grabado en un estudio: sin ruido, con el tono equilibrado, sin eses que pinchan y siempre a la misma altura.

Quita el ruido DPDFNet (Ceva, Apache 2.0): 10 MB que se bajan una vez. Lo demás son cuentas.
"""
from __future__ import annotations

import threading
import urllib.request
from pathlib import Path

import numpy as np

from . import medios
from .comun import SR, a_medias, acaba, aviso, di, escribe, huella, huella_archivo, lee, modelos, sitio, solo_uno

VERSION = 3
BLOQUE, UNION = 8.0, 0.05  # segundos
MODELO = "dpdfnet2_48khz_hr.onnx"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/speech-enhancement-models/{MODELO}"
FUERZA = {"suave": 9.0, True: 22.0, "fuerte": 0.0}  # dB que se baja el ruido, como mucho (0 = todo lo que pueda)
# Cómo reparte la energía una voz bien grabada (media de hombres y mujeres, Byrne 1994, con algo más de presencia y aire)
BANDAS = np.array([100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500], float)
VOZ = np.array([54.4, 57.7, 56.8, 60.2, 60.3, 59.0, 62.1, 62.1, 60.5, 56.8, 53.7, 53.0, 52.0, 48.7, 48.1, 46.8, 45.6, 44.5, 44.3, 43.7, 43.4, 41.3])
VOZ = VOZ + np.interp(np.log2(BANDAS), np.log2([100, 200, 400, 1500, 3500, 6000, 12500]), [2, 1, -1, 1, 3, 1.5, 2])
_motores: dict[float, object] = {}
_cerrojo = threading.RLock()


def _motor(tope: float):
    if tope not in _motores:
        import sherpa_onnx as so
        p = modelos() / MODELO
        if not p.exists():
            modelos().mkdir(parents=True, exist_ok=True)
            di("Bajando el limpiador de ruido (10 MB, solo la primera vez)…")
            m = p.with_suffix(".parte")
            urllib.request.urlretrieve(URL, m)
            m.replace(p)
        _motores[tope] = so.OfflineSpeechDenoiser(so.OfflineSpeechDenoiserConfig(model=so.OfflineSpeechDenoiserModelConfig(
            num_threads=2, provider="cpu", dpdfnet=so.OfflineSpeechDenoiserDpdfNetModelConfig(model=str(p), attenuation_limit_db=tope))))
    return _motores[tope]


def sin_ruido(x: np.ndarray, fuerza=True) -> np.ndarray:
    """Mono a 48 kHz → lo mismo sin ruido de fondo."""
    try:
        with _cerrojo:
            y = np.array(_motor(FUERZA.get(fuerza, 22.0)).run(np.ascontiguousarray(x, np.float32), SR).samples, np.float32)
    except (ImportError, OSError, RuntimeError) as e:
        aviso(f"No se ha podido quitar el ruido ({e}); la voz va como está")
        return x
    return np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]


def _espectro(x: np.ndarray) -> np.ndarray:
    """Energía por tercios de octava (dB) de los momentos en que se habla."""
    n = 4096
    if len(x) < n * 4:
        return VOZ - VOZ.mean()
    t = np.lib.stride_tricks.sliding_window_view(x, n)[:: n // 2]
    e = (t**2).mean(1)
    t = t[e > max(np.percentile(e, 60), 1e-8)][:1500]
    p = (np.abs(np.fft.rfft(t * np.hanning(n).astype(np.float32), axis=1)) ** 2).mean(0)
    w = np.fft.rfftfreq(n, 1 / SR)
    s = np.array([10 * np.log10(p[(w >= f / 1.13) & (w < f * 1.13)].sum() + 1e-12) for f in BANDAS])
    return s - s.mean()


def ecualiza(x: np.ndarray, tope: float = 5.0) -> np.ndarray:
    """La curva (dB por banda) que acerca esta voz a una bien grabada. Con tope: arregla el micro, no cambia a la persona."""
    d = (VOZ - VOZ.mean()) - _espectro(x)
    d = np.convolve(np.pad(d, 2, mode="edge"), [0.1, 0.2, 0.4, 0.2, 0.1], "valid")  # sin dientes: solo el carácter general
    alto = BANDAS >= 8000
    if (s := _espectro(x))[alto].mean() < (VOZ - VOZ.mean())[alto].mean() - 14:  # el micro no llega ahí: subirlo sería subir siseo
        d[alto] = np.minimum(d[alto], 0)
    d = np.clip(d * 0.75, -tope - 1, tope)
    return d - np.average(d, weights=10 ** ((VOZ - VOZ.max()) / 10))


def _filtra(x: np.ndarray, curva: np.ndarray, graves: float = 75.0) -> np.ndarray:
    """Aplica una curva en dB y corta lo que hay por debajo de la voz. Sin retardo."""
    n, m = 1 << 16, 4096
    w = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)
    g = 10 ** (np.interp(np.log2(w), np.log2(BANDAS), curva) / 20) / np.sqrt(1 + (graves / w) ** 8)
    y, paso = np.zeros_like(x), n - 2 * m
    for i in range(0, len(x), paso):
        a = max(0, i - m)
        t = np.fft.irfft(np.fft.rfft(x[a : a + n], n) * g, n)
        k = min(paso, len(x) - i)
        y[i : i + k] = t[i - a : i - a + k]
    return y


def _sigue(e: np.ndarray, sube: float, baja: float) -> np.ndarray:
    """Un seguidor de nivel con su ataque y su caída (coeficientes por paso)."""
    s, v = np.empty_like(e), float(e[0]) if len(e) else 0.0
    for i, z in enumerate(e.tolist()):
        v += (z - v) * (sube if z > v else baja)
        s[i] = v
    return s


def _nivel(x: np.ndarray, paso: int) -> np.ndarray:
    k = -(-len(x) // paso)
    return np.sqrt((np.pad(x, (0, k * paso - len(x))).reshape(k, paso) ** 2).mean(1))


def _aplica(x: np.ndarray, g: np.ndarray, paso: int) -> np.ndarray:
    return x * np.interp(np.arange(len(x)), (np.arange(len(g)) + 0.5) * paso, g).astype(np.float32)


def eses(x: np.ndarray) -> np.ndarray:
    """Baja las eses solo cuando sobresalen."""
    from .sonido import _banda
    s = _banda(x[:, None], 5200, 11000)[:, 0]
    p = SR // 400
    a, b = _nivel(s, p), _nivel(x, p)
    r = 20 * np.log10((a + 1e-6) / (_sigue(b, 0.5, 0.03) + 1e-6))
    g = 10 ** (-np.clip((_sigue(r, 0.7, 0.12) + 9) * 0.7, 0, 9) / 20)
    g[_sigue(b, 0.6, 0.02) < 10 ** (-50 / 20)] = 1
    return x - s + _aplica(s, g, p)


def comprime(x: np.ndarray, umbral: float = -7.0, razon: float = 3.0) -> np.ndarray:
    """Acerca lo flojo a lo fuerte. El umbral va respecto a la propia voz, así que da igual a qué volumen se grabó."""
    p = SR // 200
    n = _nivel(x, p)
    if not (n > 1e-5).any():
        return x
    medio = 20 * np.log10(np.percentile(n[n > n.max() * 0.03], 75) + 1e-9)
    e = 20 * np.log10(_sigue(n, 0.45, 0.045) + 1e-9)
    g = -np.maximum(0, e - (medio + umbral)) * (1 - 1 / razon)
    return _aplica(x, 10 ** ((g - np.median(g[n > n.max() * 0.03])) / 20), p)


def _bloque(ruta: Path, k: int, fuerza) -> np.ndarray:
    """El bloque k de un archivo (8 s, más un poco para unirlo con el siguiente) sin ruido. Se guardan: mover un corte no repite el trabajo."""
    f = sitio().trabajo / "voz" / f"{huella(VERSION, huella_archivo(ruta), fuerza)}_{k}.npy"
    if not f.exists():
        with solo_uno(f):
            if not f.exists():
                return _limpia(ruta, k, fuerza, f)
    return np.load(f).astype(np.float32)


def _limpia(ruta: Path, k: int, fuerza, f: Path) -> np.ndarray:
    antes = min(1.0, k * BLOQUE)  # contexto: el limpiador necesita oír cómo es el ruido
    x = medios.sonido(ruta, k * BLOQUE - antes, (k + 1) * BLOQUE + UNION, canales=1)[:, 0]
    x = sin_ruido(x, fuerza)[int(round(antes * SR)) :][: int(round((BLOQUE + UNION) * SR))] if len(x) else x
    f.parent.mkdir(parents=True, exist_ok=True)
    m = a_medias(f)
    with open(m, "wb") as h:
        np.save(h, x.astype(np.float16))
    acaba(m, f)
    return x


def limpio(ruta: Path, de: float, a: float, fuerza=True) -> np.ndarray:
    if fuerza is False:
        return medios.sonido(ruta, de, a, canales=1)[:, 0]
    n, u, i0 = int(round(BLOQUE * SR)), int(round(UNION * SR)), int(round(de * SR))
    y = np.zeros(max(0, int(round((a - de) * SR))), np.float32)
    for k in range(int(de / BLOQUE), int(a / BLOQUE) + 1):
        b = _bloque(ruta, k, fuerza).copy()
        if k:
            b[:u] *= np.linspace(0, 1, u, dtype=np.float32)[: len(b)]
        if len(b) > n:
            b[n:] *= np.linspace(1, 0, u, dtype=np.float32)[: len(b) - n]
        p = k * n - i0  # dónde cae este bloque
        d, h = max(0, p), min(len(y), p + len(b))
        if h > d:
            y[d:h] += b[d - p : h - p]
    return y


def curva_de(ruta: Path, fuerza=True) -> np.ndarray:
    """La ecualización de un archivo entero, para que el tono no cambie de un corte a otro."""
    f = sitio().trabajo / "voz" / f"tono_{huella(VERSION, huella_archivo(ruta), fuerza)}.json"
    if d := lee(f):
        return np.array(d["curva"])
    dura = medios.datos(ruta)["dura"]
    trozos = [(0, dura)] if dura < 4 * BLOQUE else [(BLOQUE * int(dura * q / BLOQUE), BLOQUE * int(dura * q / BLOQUE) + BLOQUE) for q in (0.05, 0.35, 0.6, 0.85)]
    c = ecualiza(np.concatenate([limpio(ruta, a, min(b, dura), fuerza) for a, b in trozos]))
    escribe(f, {"curva": [round(float(v), 2) for v in c]})
    return c


def voz(ruta: Path, de: float, a: float, fuerza=True) -> np.ndarray:
    """Un trozo de voz ya tratado (mono, 48 kHz). `fuerza`: suave · true · fuerte · false (solo tono y volumen, sin quitar ruido)."""
    antes = min(0.6, de)
    x = limpio(ruta, de - antes, min(a + 0.2, medios.datos(ruta)["dura"]), fuerza)
    if len(x) < SR // 20:
        return x
    x = comprime(eses(_filtra(x, curva_de(ruta, fuerza))))
    i = int(round(antes * SR))
    return x[i : i + int(round((a - de) * SR))]
