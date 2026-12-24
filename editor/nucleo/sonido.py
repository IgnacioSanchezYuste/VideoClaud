"""La mezcla: voz delante, música que se aparta sola, efectos y volumen de redes (−14 LUFS)."""
from __future__ import annotations

import json
import re
import wave
from pathlib import Path

import numpy as np

from . import medios
from .comun import SR, busca, corre, ffmpeg

VOZ_DB = -20.0  # nivel medio de la voz antes del ajuste final


def db(x: float) -> float:
    return 10 ** (x / 20)


def nivel(x: np.ndarray) -> float:
    """dB de lo que suena de verdad (percentil 80 por ventanas de 50 ms), sin contar los silencios."""
    m = x if x.ndim == 1 else x.mean(1)
    n = SR // 20
    if len(m) < n:
        return -90.0
    e = np.sqrt((m[: len(m) // n * n].reshape(-1, n) ** 2).mean(1))
    return float(20 * np.log10(np.percentile(e, 80) + 1e-7))


def bordes(x: np.ndarray, s: float = 0.03) -> np.ndarray:
    """30 ms de entrada y salida en cada corte: sin chasquidos."""
    n = min(int(s * SR), len(x) // 2)
    if n > 1:
        r = np.linspace(0, 1, n, dtype=np.float32)[:, None]
        x[:n] *= r
        x[-n:] *= r[::-1]
    return x


def _banda(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Lo que hay entre dos frecuencias, por tramos con solape para no gastar memoria en vídeos largos."""
    n, paso = 1 << 17, (1 << 17) - 8192
    w = np.fft.rfftfreq(n, 1 / SR)
    g = (1 / np.sqrt(1 + (lo / np.maximum(w, 1)) ** 4) / np.sqrt(1 + (w / hi) ** 4))[:, None].astype(np.float32)
    y = np.zeros_like(x)
    for i in range(0, len(x), paso):
        a = max(0, i - 4096)
        t = np.fft.irfft(np.fft.rfft(x[a : a + n], n, axis=0) * g, n, axis=0)
        k = min(paso, len(x) - i)
        y[i : i + k] = t[i - a : i - a + k]
    return y


class Mezcla:
    def __init__(self, dura: float):
        self.n = int(round(dura * SR))
        self.voz, self.resto, self.mus = (np.zeros((self.n, 2), np.float32) for _ in range(3))

    def pon(self, x: np.ndarray, en: float, voz: bool) -> None:
        if x.ndim == 1:
            x = np.repeat(x[:, None], 2, 1)
        self._suma(self.voz if voz else self.resto, x, en)

    def _suma(self, donde: np.ndarray, x: np.ndarray, en: float) -> None:
        i = int(round(en * SR))
        if i < 0:
            x, i = x[-i:], 0
        x = x[: max(0, self.n - i)]
        donde[i : i + len(x)] += x

    def tapa(self, de: float, a: float) -> None:
        """Un pitido encima de una palabra: la voz se calla del todo ese rato."""
        i, j = max(0, int((de - 0.03) * SR)), min(self.n, int((a + 0.03) * SR))
        if j - i < 200:
            return
        k = min(SR // 200, (j - i) // 4)
        borde = np.interp(np.arange(j - i), [0, k, j - i - k, j - i], [0, 1, 1, 0]).astype(np.float32)[:, None]
        self.voz[i:j] *= 1 - borde
        self.voz[i:j] += borde * (0.11 * np.sin(2 * np.pi * 1000 * np.arange(j - i) / SR)).astype(np.float32)[:, None]

    def envolvente(self) -> np.ndarray:
        """0..1 según haya voz: sube en 60 ms y baja en 350 ms."""
        paso = SR // 100
        m = np.abs(self.voz).max(1)
        k = -(-self.n // paso)
        e = np.pad(m, (0, k * paso - self.n)).reshape(k, paso).max(1) > db(-38)
        sale, v = np.zeros(k), 0.0
        for i, hay in enumerate(e):
            v = min(1.0, v + 1 / 6) if hay else max(0.0, v - 1 / 35)
            sale[i] = v
        # se adelanta 80 ms: la música ya ha bajado cuando empieza la palabra
        sale = np.maximum(sale, np.append(sale[8:], np.zeros(min(8, k)))[:k])
        return np.interp(np.arange(self.n) / paso, np.arange(k), sale).astype(np.float32)

    def musica(self, x: np.ndarray, vol_db: float, agacha_db: float, en: float = 0.0, fuera: float = 0.6) -> None:
        if x.ndim == 1:
            x = np.repeat(x[:, None], 2, 1)
        libre = self.n - int(en * SR)
        x = np.tile(x, (-(-libre // len(x)), 1))[:libre].copy()
        x *= db(VOZ_DB + vol_db - nivel(x))
        k = min(int(fuera * SR), len(x))
        x[-k:] *= np.linspace(1, 0, k)[:, None]
        voz = self.envolvente()[-libre:, None]
        if voz.any():  # donde vive la voz (1–4,5 kHz) se aparta un poco más: se entiende todo sin tener que bajar la música entera
            x -= _banda(x, 1100, 4500) * voz * (1 - db(-5))
        x *= 1 - voz * (1 - db(-abs(agacha_db)))
        self._suma(self.mus, x, en)

    def total(self) -> np.ndarray:
        return self.voz + self.resto + self.mus


def trozo(p: Path, de: float, a: float, velocidad: float = 1, limpiar=False, voz: bool = False, vol_db: float = 0, igualar: bool = True) -> np.ndarray:
    """Un trozo de un archivo, listo para mezclar. La voz pasa por la limpieza (`limpiar`: true, suave, fuerte o false)."""
    if voz:
        from . import limpieza
        x = limpieza.voz(p, de, a, limpiar)
    else:
        x = medios.sonido(p, de, a)
    if not len(x):
        return np.zeros((0, 2), np.float32)
    tempo, v = [], velocidad
    while v > 2:
        tempo.append("atempo=2")
        v /= 2
    while v < 0.5:
        tempo.append("atempo=0.5")
        v *= 2
    if abs(v - 1) > 1e-3:
        tempo.append(f"atempo={v:.4f}")
    if tempo:
        x = medios.pasa(x, ",".join(tempo))
    if x.ndim == 1:
        x = np.repeat(x[:, None], 2, 1)
    if voz and igualar:
        x = x * db(float(np.clip(VOZ_DB - nivel(x), -18, 24)))
    return bordes(x * db(vol_db))


def escribe_wav(p: Path, x: np.ndarray) -> None:
    pico = np.abs(x).max() or 1
    if pico > 0.98:
        x = x * (0.98 / pico)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def mide(p: Path) -> dict:
    s = corre(["ffmpeg", "-hide_banner", "-i", p, "-vn", "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    return json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", s)[-1])  # según la versión de ffmpeg, detrás viene más texto o no


def lufs(x: np.ndarray) -> float:
    """Volumen percibido (BS.1770 con la curva aproximada). Para la vista previa: tarda milésimas y se queda a medio decibelio."""
    from .musica import _k
    b, e = SR * 10, []
    for i in range(0, max(1, len(x)), b):
        y = x[i : i + b]
        if len(y) < SR // 5:
            break
        y = np.fft.irfft(np.fft.rfft(y, axis=0) * _k(np.fft.rfftfreq(len(y), 1 / SR))[:, None], len(y), axis=0)
        p = SR // 10
        e.append((y[: len(y) // p * p] ** 2).sum(1).reshape(-1, p).mean(1))
    if not e:
        return -90.0
    e = np.concatenate(e)
    e = np.convolve(e, np.ones(4) / 4, "valid") if len(e) >= 4 else e
    e = e[e > 10 ** ((-70 + 0.691) / 10)]
    if not len(e):
        return -90.0
    e = e[e > e.mean() * 0.1]
    return float(10 * np.log10(e.mean()) - 0.691)


def acaba_ya(x: np.ndarray, final: Path) -> None:
    """Lo mismo que `acaba`, a ojo: es para oír la vista previa sin esperar."""
    from .musica import limita
    n = lufs(x)
    escribe_wav(final, limita(x * db(min(30.0, -14 - n)), 0.88) if n > -60 else x)


def acaba(crudo: Path, final: Path) -> dict:
    """Dos pasadas de loudnorm y un limitador: −14 LUFS y −1 dB de pico, lo que piden las redes."""
    m = mide(crudo)
    if float(m["input_i"]) < -60:  # prácticamente mudo
        ffmpeg("-i", crudo, "-ar", SR, final)
        return m
    ffmpeg("-i", crudo, "-af", f"loudnorm=I=-14:TP=-1.2:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
           f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR},apad=pad_len={SR // 200},alimiter=limit=0.88:attack=5:level=false,atrim=start_sample={SR // 200}", "-ar", SR, final)
    return m


