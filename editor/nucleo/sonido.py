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


class Mezcla:
    def __init__(self, dura: float):
        self.n = int(round(dura * SR))
        self.voz, self.resto = (np.zeros((self.n, 2), np.float32) for _ in range(2))

    def pon(self, x: np.ndarray, en: float, voz: bool) -> None:
        if x.ndim == 1:
            x = np.repeat(x[:, None], 2, 1)
        i = int(round(en * SR))
        if i < 0:
            x, i = x[-i:], 0
        x = x[: max(0, self.n - i)]
        (self.voz if voz else self.resto)[i : i + len(x)] += x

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
        x *= (1 - self.envolvente()[-libre:, None] * (1 - db(-abs(agacha_db))))
        self.pon(x, en, False)

    def total(self) -> np.ndarray:
        return self.voz + self.resto


LIMPIA = "highpass=f=80,afftdn=nr=12:nf=-40:tn=1,deesser=i=0.25"


def trozo(p: Path, de: float, a: float, velocidad: float = 1, limpiar: bool = False, voz: bool = False, vol_db: float = 0, igualar: bool = True) -> np.ndarray:
    filtros = [LIMPIA] if limpiar else []
    v = velocidad
    while v > 2:
        filtros.append("atempo=2")
        v /= 2
    while v < 0.5:
        filtros.append("atempo=0.5")
        v *= 2
    if abs(v - 1) > 1e-3:
        filtros.append(f"atempo={v:.4f}")
    x = medios.sonido(p, de, a, filtros=",".join(filtros))
    if not len(x):
        return x
    if voz and igualar:
        x *= db(float(np.clip(VOZ_DB - nivel(x), -18, 24)))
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


def acaba(crudo: Path, final: Path) -> dict:
    """Dos pasadas de loudnorm y un limitador: −14 LUFS y −1 dB de pico, lo que piden las redes."""
    m = mide(crudo)
    if float(m["input_i"]) < -60:  # prácticamente mudo
        ffmpeg("-i", crudo, "-ar", SR, final)
        return m
    ffmpeg("-i", crudo, "-af", f"loudnorm=I=-14:TP=-1.2:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
           f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,alimiter=limit=0.88:level=false", "-ar", SR, final)
    return m


