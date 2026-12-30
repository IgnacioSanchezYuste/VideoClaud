"""Transcribir en local, con el segundo exacto de cada palabra. No sale nada de esta máquina.

Modelo: Parakeet TDT 0.6b v3 (NVIDIA, CC-BY-4.0) con sherpa-onnx. Entiende 25 idiomas, entre ellos español e inglés. Se baja una vez (≈ 490 MB).
"""
from __future__ import annotations

import os
import re
import tarfile
import threading
import urllib.request
from pathlib import Path

import numpy as np

from .comun import APP, Fallo, di, escribe, huella_archivo, lee, modelos, sitio
from .medios import datos, sonido

NOMBRE = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NOMBRE}.tar.bz2"
SR = 16_000
_rec, _cerrojo = None, threading.RLock()


def modelo() -> Path:
    casa = modelos()
    d = casa / NOMBRE
    if not (d / "tokens.txt").exists():
        casa.mkdir(parents=True, exist_ok=True)
        di("Bajando el modelo de voz (490 MB, solo la primera vez)…")
        bulto = casa / "modelo.tar.bz2"
        try:
            urllib.request.urlretrieve(URL, bulto)
        except OSError as e:
            raise Fallo(f"No se ha podido bajar el modelo de voz: {e}") from e
        with tarfile.open(bulto) as t:
            t.extractall(casa, filter="data")
        bulto.unlink()
    return d


def _reconocedor():
    global _rec
    if _rec is None:
        try:
            import sherpa_onnx
        except ImportError as e:
            raise Fallo("Falta sherpa-onnx: pip install -r editor/requisitos.txt") from e
        d = str(modelo())
        _rec = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=d + "/encoder.int8.onnx", decoder=d + "/decoder.int8.onnx", joiner=d + "/joiner.int8.onnx",
            tokens=d + "/tokens.txt", num_threads=os.cpu_count() or 4, model_type="nemo_transducer")
    return _rec


def _trozos(x: np.ndarray, tope: float = 24.0):
    """Corta por los silencios para no pasar de `tope` segundos por trozo."""
    paso = SR // 20
    n = len(x) // paso
    if n * paso <= tope * SR:
        yield 0, x
        return
    e = np.sqrt((x[: n * paso].reshape(n, paso) ** 2).mean(1))
    i = 0
    while i < n:
        j = min(n, i + int(tope * 20))
        if j < n:
            medio = i + int(tope * 10)
            j = medio + int(np.argmin(np.convolve(e[medio:j], np.ones(5), "same")))
        yield i * paso, x[i * paso : j * paso if j < n else len(x)]
        i = j


def _palabras(x: np.ndarray) -> list[dict]:
    rec, salen = _reconocedor(), []
    for inicio, trozo in _trozos(x):
        s = rec.create_stream()
        s.accept_waveform(SR, trozo)
        rec.decode_stream(s)
        r, t0 = s.result, inicio / SR
        dur = list(getattr(r, "durations", []) or [])
        for k, (tok, t) in enumerate(zip(r.tokens, r.timestamps)):
            fin = t + (dur[k] if k < len(dur) and dur[k] > 0 else 0.08)
            # A veces la cifra viene pegada a la palabra de antes («En1519», «días.212»)
            pegada = tok[:1].isdigit() and salen and re.fullmatch(r"[^\W\d_]*[a-zà-ÿ][.,;:!?…]?", salen[-1]["t"])
            if tok.startswith((" ", "▁")) or not salen or salen[-1].get("_t") != inicio or pegada:
                if not tok.strip(" ▁"):
                    continue
                salen.append({"t": tok.strip(" ▁"), "en": t0 + t, "fin": t0 + fin, "_t": inicio})
            else:
                salen[-1]["t"] += tok
                if any(c.isalnum() for c in tok):
                    salen[-1]["fin"] = t0 + fin
    # La marca de tiempo es del token: la palabra dura hasta la siguiente si van seguidas
    for a, b in zip(salen, salen[1:]):
        if b["en"] - a["fin"] < 0.25:
            a["fin"] = b["en"]
    return [{"t": p["t"], "en": round(p["en"], 3), "fin": round(max(p["fin"], p["en"] + 0.08), 3)} for p in salen]


def _ajusta(ws: list[dict], x: np.ndarray) -> list[dict]:
    """Junto a los silencios, el modelo marca hasta 0,3 s antes o después: se lleva la marca a donde empieza y acaba el sonido."""
    n = SR // 50
    e = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-5
    db = 20 * np.log10(np.convolve(e, np.ones(3) / 3, "same"))
    bajo, alto = np.percentile(db, 8), np.percentile(db, 92)
    if not ws or alto - bajo < 12:  # con mucho ruido no se distingue: se deja como está
        return ws
    suena = db > min(max(bajo + 0.35 * (alto - bajo), alto - 32), alto - 14)
    for i, w in enumerate(ws):
        if i == 0 or w["en"] - ws[i - 1]["fin"] > 0.2:
            a, b = int(w["en"] * 50), int(min(w["en"] + 0.45, ws[i + 1]["en"] if i + 1 < len(ws) else 1e9) * 50)
            if (hay := np.flatnonzero(suena[a:b])).size:
                w["en"] = round((a + int(hay[0])) / 50, 3)
        if i + 1 == len(ws) or ws[i + 1]["en"] - w["fin"] > 0.2:
            a = int(max(w["en"] + 0.04, w["fin"] - 0.2) * 50)
            b = int((min(w["fin"] + 0.5, ws[i + 1]["en"]) if i + 1 < len(ws) else w["fin"] + 0.5) * 50)
            if (hay := np.flatnonzero(suena[a:b])).size:
                hueco = np.flatnonzero(np.diff(hay) > 6)  # si calla 120 ms, ahí acaba
                w["fin"] = round((a + int(hay[hueco[0] if hueco.size else -1]) + 1) / 50, 3)
        w["fin"] = max(w["fin"], round(w["en"] + 0.06, 3))
    return ws


def diccionario() -> dict[str, str]:
    return {k.lower(): v for d in (APP / "editor/diccionario.json", sitio().raiz / "diccionario.json") for k, v in lee(d, {}).items()}


def transcribe(p: Path) -> list[dict]:
    """Palabras de un clip, corregidas con el diccionario.json del canal. Se guarda y no se repite si el clip no cambia."""
    guardado = sitio().trabajo / "transcripciones" / f"{p.parent.name}_{p.stem}.json"
    d = lee(guardado, {})
    if d.get("huella") != huella_archivo(p):
        x = sonido(p, sr=SR, canales=1)[:, 0] if datos(p)["audio"] else np.zeros(0, np.float32)
        hay = len(x) > SR // 4 and float(np.sqrt((x**2).mean())) > 1e-4
        with _cerrojo:  # el Estudio transcribe desde varios hilos
            d = {"huella": huella_archivo(p), "palabras": _ajusta(_palabras(x), x) if hay else []}
        escribe(guardado, d)
    dic = diccionario()
    for w in d["palabras"]:
        limpia = w["t"].strip(".,;:!?¡¿«»\"").lower()
        if limpia in dic:
            i = w["t"].lower().find(limpia)
            w["t"] = w["t"][:i] + dic[limpia] + w["t"][i + len(limpia):]
    return d["palabras"]


def frases(palabras: list[dict], hueco: float = 0.45) -> list[dict]:
    """Junta palabras en frases y parte por los silencios."""
    salen: list[dict] = []
    for w in palabras:
        if salen and w["en"] - salen[-1]["fin"] < hueco:
            salen[-1]["fin"] = w["fin"]
            salen[-1]["t"] += " " + w["t"]
        else:
            salen.append({"en": w["en"], "fin": w["fin"], "t": w["t"]})
    return salen
