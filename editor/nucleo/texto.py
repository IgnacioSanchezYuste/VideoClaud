"""Transcribir en local, con el segundo exacto de cada palabra. No sale nada de esta máquina.

Modelo: Parakeet Ultra (Moondream, sobre Parakeet TDT 0.6b v3 de NVIDIA; CC-BY-4.0) con sherpa-onnx. Entiende 25 idiomas, entre ellos español e inglés. Se baja una vez (≈ 490 MB).
"""
from __future__ import annotations

import os
import re
import shutil
import threading
from collections import Counter
from pathlib import Path

import numpy as np

from .comun import APP, Fallo, baja_paquete, dos, escribe, huella, huella_archivo, lee, modelos, sitio, solo_uno
from .medios import datos, sonido

NOMBRE, ANTES = "sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NOMBRE}.tar.bz2"
METODO = 3  # al cambiar cómo se transcribe se sube, y lo guardado se rehace solo
SR = 16_000
DUDOSA = 0.6  # por debajo, no es seguro que se haya oído bien
_rec, _cerrojo = None, threading.RLock()

# Las palabras más corrientes de cada idioma. Las que están en más de uno se quitan: con las demás se nota si un trozo ha salido en un idioma que no es
PROPIAS = {k: set(v.split()) for k, v in {
    "es": "de la que el en y a los se del las un por con no una su para es al lo como más o pero sus le ha me si sin sobre este ya entre cuando todo esta ser son dos también fue había era muy años hasta desde está mi porque qué solo han yo hay vez puede todos así nos ni ese eso esto aquí ahora entonces cómo sí tiene tienen vamos bueno usted ustedes nosotros te tu da hace he les mes va voy ti cosa cosas algo",
    "en": "the of and to a in is that for it as was with be by on not he i this are or his from at which but have an had they you were their one all we can her has there been if more when will would who so no do me my your our its it's i'm don't what where here because very now then these those could should how about up out just like know think want us",
    "fr": "de la le et les des en un du une que est pour qui dans a par plus pas au sur ne se ce il sont avec son ils ou elle c'est je vous nous mais très cette quand alors ici maintenant parce aussi fait on tout si comme y me te tu lui leur mes",
    "pt": "de a o que e do da em um para é com não uma os no se na por mais as dos como mas foi ao ele das tem à seu sua ou ser quando muito há nos já está eu também só pelo pela até isso ela entre era depois sem mesmo aos ter seus quem nas me esse eles você vocês então aqui agora porque faz nós te",
    "it": "di e il la che è un a per in una mi sono ho non ma lo ha le si ti i con cosa se io come da ci no questo qui hai sei del bene tu sì me più al mio c'è perché solo te era gli tutto della così mia ne questa fare quando ora fatto essere so mai chi o alla tutti molto anche detto quello va niente grazie lui voglio abbiamo stato nel suo dove posso oh prima allora siamo poi adesso noi lei",
    "de": "der die und in den von zu das mit sich des auf für ist im dem nicht ein eine als auch es an werden aus er hat dass sie nach wird bei einer um am sind noch wie einem über einen so zum war haben nur oder aber vor zur bis mehr durch man sein wurde sei ich wir ihr sehr wenn dann hier jetzt weil",
}.items()}
_veces = Counter(w for v in PROPIAS.values() for w in v)
PROPIAS = {k: {w for w in v if _veces[w] == 1} for k, v in PROPIAS.items()}


def modelo() -> Path:
    d = baja_paquete(URL, modelos() / NOMBRE, "tokens.txt", dos("Bajando el modelo de voz (490 MB, solo la primera vez)…", "Downloading the speech model (490 MB, only once)…"))
    shutil.rmtree(modelos() / ANTES, ignore_errors=True)  # el que se usaba antes: 650 MB que ya no sirven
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


def _trozos(x: np.ndarray, tope: float = 50.0):
    """Corta por los silencios para no pasar de `tope` segundos por trozo. Cuanto más largo, menos se confunde de idioma y más memoria pide (50 s, 1,5 GB)."""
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


def _oye(x: np.ndarray, inicio: int = 0) -> list[dict]:
    """Un trozo de sonido → sus palabras, contando desde `inicio` (en muestras). `seguro`: de 0 a 1, lo claro que se ha oído."""
    rec, salen, t0 = _reconocedor(), [], inicio / SR
    s = rec.create_stream()
    s.accept_waveform(SR, x)
    rec.decode_stream(s)
    r = s.result
    dur, claro = list(getattr(r, "durations", []) or []), list(getattr(r, "ys_log_probs", []) or [])
    for k, (tok, t) in enumerate(zip(r.tokens, r.timestamps)):
        fin = t + (dur[k] if k < len(dur) and dur[k] > 0 else 0.08)
        letras = any(c.isalnum() for c in tok)
        c = float(np.exp(claro[k])) if letras and k < len(claro) else 1.0  # de una coma da igual lo seguro que esté
        # A veces la cifra viene pegada a la palabra de antes («En1519», «días.212»)
        pegada = tok[:1].isdigit() and salen and re.fullmatch(r"[^\W\d_]*[a-zà-ÿ][.,;:!?…]?", salen[-1]["t"])
        if tok.startswith((" ", "▁")) or not salen or pegada:
            if not tok.strip(" ▁"):
                continue
            salen.append({"t": tok.strip(" ▁"), "en": t0 + t, "fin": t0 + fin, "seguro": c})
        else:
            salen[-1]["t"] += tok
            salen[-1]["seguro"] = min(salen[-1]["seguro"], c)
            if letras:
                salen[-1]["fin"] = t0 + fin
    return salen


def _idiomas(ws: list[dict]) -> Counter:
    ts = [w["t"].lower().strip(".,;:!?¡¿«»\"…()") for w in ws]
    return Counter({k: sum(t in v for t in ts) for k, v in PROPIAS.items()})


def _nota(ws: list[dict], suyo: str | None) -> float:
    """Lo bien que ha salido un trozo, de −1 a 1: lo claro que se ha oído menos lo que haya salido en un idioma que no es el del clip."""
    c = _idiomas(ws)
    otros = sum(c.values()) - c[suyo] if suyo else 0
    return (float(np.mean([w["seguro"] for w in ws])) if ws else 0.0) - (otros / sum(c.values()) if otros > 1 else 0.0)


def _entre(ws: list[dict], a: int, b: int) -> list[dict]:
    return [w for w in ws if a <= (w["en"] + w["fin"]) / 2 * SR < b]


def _otra_vez(x: np.ndarray, a: int, b: int, ws: list[dict], suyo: str | None) -> list[dict]:
    """El trozo a–b (en muestras) no ha salido claro. Con ruido o acento, el modelo a veces se pierde o cambia de idioma a mitad: se le vuelve a poner
    cortado de otras formas y de cada parte vale lo que salga más claro. Si de verdad se dijo en otro idioma, sale igual todas las veces y así se queda."""
    otras = [ws]
    if len(x) > (b - a) * 1.2:  # con un poco de lo de antes y de lo de después
        for s in (15, 28):
            d = max(0, a - s * SR)
            otras.append(_oye(x[d : b + (2 if a else s) * SR], d))
    partes = [[a + i for i, _ in _trozos(x[a:b], max(tope, 4))] + [b] for tope in (min(14.0, (b - a) / SR * 0.6), 6.0)]
    otras += [[w for c, d in zip(cs, cs[1:]) for w in _oye(x[c:d], c)] for cs in partes]
    salen = []
    for c, d in zip(partes[0], partes[0][1:]):
        dentro = [_entre(o, c, d) for o in otras]
        justo = float(np.median([len(o) for o in dentro])) * 0.7
        salen += max((o for o in dentro if len(o) >= justo), key=lambda o: round(_nota(o, suyo), 2))
    return salen


def _palabras(x: np.ndarray, idioma: str | None = None) -> list[dict]:
    """`idioma`: el que se habla casi siempre en el canal; decide si un clip ha salido medio en uno y medio en otro."""
    partes = [[i, len(t), _oye(t, i)] for i, t in _trozos(x)]
    todas = _idiomas([w for p in partes for w in p[2]])
    suyo, n = todas.most_common(1)[0]
    suyo = idioma if todas.get(idioma, 0) > 0.15 * sum(todas.values()) else suyo if n > 7 and n > 0.6 * sum(todas.values()) else None
    for p in partes:
        if len(p[2]) > 5 and _nota(p[2], suyo) < 0.9:
            p[2] = _otra_vez(x, p[0], p[0] + p[1], p[2], suyo)
    salen = [w for p in partes for w in p[2]]
    # La marca de tiempo es del token: la palabra dura hasta la siguiente si van seguidas
    for a, b in zip(salen, salen[1:]):
        if b["en"] - a["fin"] < 0.25:
            a["fin"] = b["en"]
    return [{"t": p["t"], "en": round(p["en"], 3), "fin": round(max(p["fin"], p["en"] + 0.08), 3), **({"duda": round(p["seguro"], 2)} if p["seguro"] < DUDOSA else {})} for p in salen]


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


def _del_canal() -> str | None:
    from . import canal
    try:
        return canal.perfil().get("idioma")
    except Fallo:
        return None


def _transcribe(p: Path) -> dict:
    x = sonido(p, sr=SR, canales=1)[:, 0] if datos(p)["audio"] else np.zeros(0, np.float32)
    hay = len(x) > SR // 4 and float(np.sqrt((x**2).mean())) > 1e-4
    with _cerrojo:  # el Estudio transcribe desde varios hilos
        return {"palabras": _ajusta(_palabras(x, _del_canal()), x) if hay else []}


def guardado(p: Path) -> Path:
    """Donde queda lo que se dice en un clip. Lleva su huella: dos vídeos pueden tener cada uno su IMG_0001."""
    return sitio().trabajo / "transcripciones" / f"{p.stem}_{huella(METODO, huella_archivo(p))}.json"


def hereda(largo: Path, trozo: Path, desde: float) -> None:
    """`trozo` es un rato de `largo` que empieza en `desde`: lo que se dice ya se sabe y no hace falta volver a escucharlo."""
    transcribe(largo)
    dura = datos(trozo)["dura"]
    ws = [dict(w, en=round(w["en"] - desde, 3), fin=round(min(w["fin"] - desde, dura), 3)) for w in lee(guardado(largo), {}).get("palabras", []) if w["en"] >= desde - 0.02 and w["fin"] <= desde + dura + 0.05]
    escribe(guardado(trozo), {"palabras": ws})


def transcribe(p: Path) -> list[dict]:
    """Palabras de un clip, corregidas con el diccionario.json del canal. Se guarda y no se repite si el clip no cambia."""
    s = guardado(p)
    d = lee(s)
    if not d:
        with solo_uno(s):  # la app lo escucha en cuanto llega, y la IA puede pedirlo mientras tanto
            d = lee(s)
            if not d:
                d = _transcribe(p)
                escribe(s, d)
    dic = diccionario()
    for w in d["palabras"]:
        limpia = w["t"].strip(".,;:!?¡¿«»\"").lower()
        if limpia in dic:
            i = w["t"].lower().find(limpia)
            w["t"] = w["t"][:i] + dic[limpia] + w["t"][i + len(limpia):]
            w.pop("duda", None)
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
