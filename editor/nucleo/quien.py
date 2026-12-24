"""Quién habla en cada momento y cuál de las caras que se ven es la suya. Todo en este ordenador.

    quienes(ruta)      → [[en, fin, voz], …]: las voces se numeran por orden de aparición (1, 2…)
    palabras(ruta)     → lo transcrito, y en `q` la voz de cada palabra
    caras_de(ruta, …)  → {voz: persona}: la que mueve la boca cuando suena esa voz (`vision.personas`, de izquierda a derecha)

Modelos: pyannote segmentation 3.0 (MIT) y 3D-Speaker CAM++ (Apache-2.0), con sherpa-onnx. Se bajan una vez (35 MB).
"""
from __future__ import annotations

import itertools
import os
import tarfile
import threading
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import medios
from .comun import Fallo, corre, di, dos, escribe, huella, huella_archivo, lee, modelos, sitio

VERSION = 3
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
PARTES = "sherpa-onnx-pyannote-segmentation-3-0"
VOCES = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
SR = 16_000
_cerrojo = threading.RLock()


def _modelos() -> tuple[Path, Path]:
    casa = modelos()
    a, b = casa / PARTES / "model.onnx", casa / VOCES
    casa.mkdir(parents=True, exist_ok=True)
    try:
        if not a.exists():
            di(dos("Bajando lo que hace falta para saber quién habla (35 MB, solo la primera vez)…", "Downloading what's needed to tell who is talking (35 MB, only once)…"))
            bulto = casa / "partes.tar.bz2"
            urllib.request.urlretrieve(f"{BASE}speaker-segmentation-models/{PARTES}.tar.bz2", bulto)
            with tarfile.open(bulto) as t:
                t.extractall(casa, filter="data")
            bulto.unlink()
        if not b.exists():
            tmp = b.with_suffix(".baja")
            urllib.request.urlretrieve(f"{BASE}speaker-recongition-models/{VOCES}", tmp)
            tmp.replace(b)
    except OSError as e:
        raise Fallo(dos(f"No se ha podido bajar lo que hace falta para saber quién habla: {e}", f"Couldn't download what's needed to tell who is talking: {e}")) from e
    return a, b


@lru_cache(4)
def _aparato(cuantos: int):
    try:
        import sherpa_onnx as so
    except ImportError as e:
        raise Fallo("Falta sherpa-onnx: pip install -r editor/requisitos.txt") from e
    a, b = _modelos()
    n = os.cpu_count() or 4
    return so.OfflineSpeakerDiarization(so.OfflineSpeakerDiarizationConfig(
        segmentation=so.OfflineSpeakerSegmentationModelConfig(pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(a)), num_threads=n),
        embedding=so.SpeakerEmbeddingExtractorConfig(model=str(b), num_threads=n),
        clustering=so.FastClusteringConfig(num_clusters=cuantos or -1, threshold=0.5), min_duration_on=0.25, min_duration_off=0.4))


@lru_cache(64)
def _turnos(ruta: str, _huella: str, cuantos: int) -> list:
    f = sitio().trabajo / "quien" / f"{huella(_huella)}_{cuantos}_{VERSION}.json"
    if (d := lee(f)) is not None:
        return d
    x = medios.sonido(Path(ruta), sr=SR, canales=1).reshape(-1)
    if len(x) < SR:
        return []
    with _cerrojo:
        r = [[s.start, s.end, s.speaker] for s in _aparato(cuantos).process(x).sort_by_start_time()]
    dura = {}
    for a, b, q in r:
        dura[q] = dura.get(q, 0) + b - a
    # Una «voz» de segundo y medio en todo el clip suele ser una tos o una risa: se la queda el de al lado
    de_paso = {q for q, d in dura.items() if not cuantos and d < min(1.6, 0.06 * sum(dura.values()))}
    if de_paso and len(de_paso) < len(dura):
        for i, s in enumerate(r):
            if s[2] in de_paso:
                s[2] = min((o for o in r if o[2] not in de_paso), key=lambda o: min(abs(o[1] - s[0]), abs(o[0] - s[1])))[2]
    orden: dict = {}
    salen: list = []
    for a, b, q in r:
        n = orden.setdefault(q, len(orden) + 1)
        if salen and salen[-1][2] == n and a - salen[-1][1] < 0.6:
            salen[-1][1] = round(max(b, salen[-1][1]), 2)
        else:
            salen.append([round(a, 2), round(b, 2), n])
    escribe(f, salen)
    return salen


def turnos(ruta: Path, cuantos: int = 0) -> list[list]:
    """`cuantos`: cuántas personas hablan, si se sabe. Acierta más."""
    return _turnos(str(ruta), huella_archivo(ruta), int(cuantos or 0)) if medios.datos(ruta)["audio"] else []


def frases(ws: list[dict]) -> list[list[dict]]:
    """Las palabras (con `q`), por frases: acaban al cambiar la voz, en una pausa o en un punto."""
    salen: list[list[dict]] = []
    for w in ws:
        if salen and w["q"] == salen[-1][-1]["q"] and w["en"] - salen[-1][-1]["fin"] < 0.3 and salen[-1][-1]["t"][-1:] not in ".!?…":
            salen[-1].append(w)
        else:
            salen.append([w])
    return salen


@lru_cache(2)
def _huellas_de_voz():
    import sherpa_onnx as so
    return so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=str(_modelos()[1]), num_threads=os.cpu_count() or 4))


def _escucha_otra_vez(ruta: Path, ws: list[dict]) -> None:
    """Las frases cortas se le escapan a quien reparte los turnos: se compara cómo suena cada una con cómo suena cada persona, y se
    cambian de dueño, de la más clara a la menos, las que se parecen bastante más a otro."""
    fs = [f for f in frases(ws) if f[-1]["fin"] - f[0]["en"] > 0.7]
    voces = {f[0]["q"] for f in fs}
    if len(voces) < 2:
        return
    x, ap, es = medios.sonido(ruta, sr=SR, canales=1).reshape(-1), _huellas_de_voz(), []
    with _cerrojo:
        for f in fs:
            s = ap.create_stream()
            s.accept_waveform(SR, x[int(max(0, f[0]["en"] - 0.05) * SR) : int((min(f[-1]["fin"], f[0]["en"] + 8) + 0.1) * SR)])
            s.input_finished()
            e = np.array(ap.compute(s), np.float32)
            es.append(e / (np.linalg.norm(e) + 1e-9))
    E, d, q = np.array(es), np.array([min(8, f[-1]["fin"] - f[0]["en"]) for f in fs]), np.array([f[0]["q"] for f in fs])
    orden = sorted(voces)
    for _ in range(len(fs)):
        suma = {v: (E[q == v] * d[q == v, None]).sum(0) for v in orden}
        mejor = (0.1, None, None)
        for i in range(len(fs)):
            c = {v: suma[v] - (E[i] * d[i] if q[i] == v else 0) for v in orden if (q == v).sum() > (q[i] == v)}
            s = {v: float(E[i] @ y / (np.linalg.norm(y) + 1e-9)) for v, y in c.items()}
            if q[i] in s and len(s) > 1:
                o = max((v for v in s if v != q[i]), key=s.get)
                if s[o] - s[q[i]] > mejor[0]:
                    mejor = (s[o] - s[q[i]], i, o)
        if mejor[1] is None:
            break
        q[mejor[1]] = mejor[2]
    for f, v in zip(fs, q):
        for w in f:
            w["q"] = int(v)


@lru_cache(32)
def _palabras(ruta: str, _huella: str, cuantos: int) -> list[dict]:
    from .texto import transcribe
    f = sitio().trabajo / "quien" / f"p_{huella(_huella)}_{cuantos}_{VERSION}.json"
    if (d := lee(f)) is not None:
        return d
    r = Path(ruta)
    ts = turnos(r, cuantos)
    if not ts:
        return [dict(w, q=1) for w in transcribe(r)]
    de = lambda t: min(ts, key=lambda x: max(x[0] - t, t - x[1], 0) * 10 + (x[1] - x[0]) * 0.001)[2]  # noqa: E731
    ws = [dict(w, q=de((w["en"] + w["fin"]) / 2)) for w in transcribe(r)]
    i = 0
    while i < len(ws):  # una frase no cambia de voz por una palabra suelta
        j = i
        while j < len(ws) and ws[j]["q"] == ws[i]["q"]:
            j += 1
        if 0 < i and j < len(ws) and ws[i - 1]["q"] == ws[j]["q"] and ws[j - 1]["fin"] - ws[i]["en"] < 0.5 and ws[i]["en"] - ws[i - 1]["fin"] < 0.25 and ws[j]["en"] - ws[j - 1]["fin"] < 0.25:
            for w in ws[i:j]:
                w["q"] = ws[i - 1]["q"]
        i = j
    _escucha_otra_vez(r, ws)
    escribe(f, ws)
    return ws


def palabras(ruta: Path, cuantos: int = 0) -> list[dict]:
    """Lo transcrito, con quién lo dice (`q`)."""
    return [dict(w) for w in _palabras(str(ruta), huella_archivo(ruta), int(cuantos or 0))] if medios.datos(ruta)["audio"] else []


def voz_de(ruta: Path, t: float, cuantos: int = 0) -> int | None:
    ws = _palabras(str(ruta), huella_archivo(ruta), int(cuantos or 0)) if medios.datos(ruta)["audio"] else []
    return min(ws, key=lambda w: max(w["en"] - t, t - w["fin"], 0))["q"] if ws else None


def quienes(ruta: Path, cuantos: int = 0) -> list[list]:
    """Los turnos, ya repasados frase a frase: [[en, fin, voz], …]."""
    salen: list[list] = []
    for f in frases(_palabras(str(ruta), huella_archivo(ruta), int(cuantos or 0))) if medios.datos(ruta)["audio"] else []:
        if salen and salen[-1][2] == f[0]["q"] and f[0]["en"] - salen[-1][1] < 0.8:
            salen[-1][1] = f[-1]["fin"]
        else:
            salen.append([f[0]["en"], f[-1]["fin"], f[0]["q"]])
    return salen


# ---------------------------------------------------------------- qué cara es la de cada voz
def _boca(ruta: Path, de: float, dura: float, gente: list[dict]) -> np.ndarray:
    """Cuánto mueve la boca cada persona en ese rato, quitando lo que mueve la cabeza entera."""
    d = medios.datos(ruta)
    H = 432
    W = round(d["ancho"] * H / d["alto"] / 2) * 2
    crudo = corre(["ffmpeg", "-v", "error", "-ss", f"{de:.3f}", "-t", f"{dura:.3f}", "-i", ruta, "-an", "-vf", f"fps=12.5,scale={W}:{H},format=gray", "-f", "rawvideo", "-"]).stdout
    f = np.frombuffer(crudo, np.uint8)
    f = f[: len(f) // (W * H) * W * H].reshape(-1, H, W).astype(np.float32)
    if len(f) < 4:
        return np.zeros(len(gente))
    salen = []
    for g in gente:
        ps = [q for q in g["pista"] if de - 0.4 <= q[0] <= de + dura + 0.4]
        if not ps:
            salen.append(0.0)
            continue
        x, y, h = np.median([q[1] for q in ps]) * W, np.median([q[2] for q in ps]) * H, np.median([q[3] for q in ps]) * H

        def mueve(y0: float, y1: float, ancho: float) -> float:
            t = f[:, int(max(0, y + h * y0)) : int(max(2, y + h * y1)), int(max(0, x - h * ancho)) : int(max(2, x + h * ancho))]
            if min(t.shape[1:]) < 3:
                return 0.0
            return float(np.abs(np.diff(t, axis=0)).mean() / (t.std() + 6))
        salen.append(max(0.0, mueve(0.08, 0.5, 0.26) - 0.75 * mueve(-0.45, -0.02, 0.32)))
    return np.array(salen)


def caras_de(ruta: Path, turnos_: list[list] | None = None, desfase: float = 0.0) -> dict[int, int]:
    """{voz: número de persona de izquierda a derecha}. `turnos_` puede venir de otro clip grabado a la vez, `desfase` segundos antes."""
    from . import vision
    gente = vision.personas(ruta)
    ts = turnos_ if turnos_ is not None else quienes(ruta)
    voces = sorted({q for _, _, q in ts})
    if not gente or not voces:
        return {}
    f = sitio().trabajo / "quien" / f"c_{huella(huella_archivo(ruta))}_{VERSION}_{len(ts)}_{round(desfase * 100)}.json"
    if (d := lee(f)) is not None:
        return {int(k): v for k, v in d.items()}
    dura = medios.datos(ruta)["dura"]
    nota = np.zeros((len(voces), len(gente)))
    for i, v in enumerate(voces):
        suyos = sorted(([a + desfase, b + desfase] for a, b, q in ts if q == v and a + desfase >= 0 and b + desfase <= dura + 0.2), key=lambda x: x[0] - x[1])[:6]
        ratos = [(a, min(b - a, 4.0)) for a, b in suyos if b - a > 0.5]
        if ratos:
            nota[i] = np.sum([_boca(ruta, a, d, gente) * d for a, d in ratos], 0) / sum(d for _, d in ratos)
    if len(voces) > 1:  # lo que cuenta es quién la mueve más con esta voz que con las otras
        nota = nota - 0.6 * np.array([np.delete(nota, i, 0).mean(0) for i in range(len(voces))])
    n = min(len(voces), len(gente))
    mejor = max(((sum(nota[v, p] for v, p in zip(vs, ps)), vs, ps) for vs in itertools.combinations(range(len(voces)), n) for ps in itertools.permutations(range(len(gente)), n)), key=lambda x: x[0]) if len(voces) <= 6 and len(gente) <= 6 else None
    salen = {voces[v]: gente[p]["n"] for v, p in zip(mejor[1], mejor[2]) if nota[v, p] > 0.002} if mejor else {}
    escribe(f, salen)
    return salen
