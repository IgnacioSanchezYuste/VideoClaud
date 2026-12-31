"""La narración. La lee una voz de IA que habla en esta máquina, o tú de una vez: el vídeo se ajusta a lo que dura cada frase.

En el montaje, el guion se reparte entre los planos con «narra»: si un trozo no acaba en punto, la frase sigue en el plano siguiente
y el corte cae justo entre las dos palabras.

Voz: Supertonic (código MIT, modelo OpenRAIL-M) con sherpa-onnx. Habla español, inglés, portugués, francés y coreano. Se baja una vez (84 MB).
"""
from __future__ import annotations

import difflib
import re
import threading
import unicodedata
import wave
from pathlib import Path

import numpy as np

from . import medios, texto
from .comun import FPS, Fallo, a_medias, acaba, baja_paquete, busca, dos, escribe, huella, huella_archivo, lee, modelos, plana, sitio

VERSION = 3
NOMBRE = "sherpa-onnx-supertonic-tts-int8-2026-03-06"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/{NOMBRE}.tar.bz2"
# id: (número en el modelo, cómo suena en español, en inglés, velocidad para que vaya a ritmo de redes)
VOCES = {
    "leo": (5, "Hombre, cercano y expresivo", "Man, warm and lively", 1.25), "bruno": (6, "Hombre, grave y sereno", "Man, deep and calm", 1.25), "hugo": (7, "Hombre, ágil", "Man, brisk", 1.15), "dani": (8, "Hombre joven", "Young man", 1.25), "max": (9, "Hombre, muy grave y pausado", "Man, very deep and slow", 1.3),
    "nora": (2, "Mujer, cálida y expresiva", "Woman, warm and lively", 1.27), "clara": (0, "Mujer, clara y tranquila", "Woman, clear and calm", 1.22), "vera": (3, "Mujer, ágil", "Woman, brisk", 1.12), "alma": (4, "Mujer, grave", "Woman, low voice", 1.27), "luna": (1, "Mujer joven, aguda", "Young woman, bright", 1.2),
}
POR_IDIOMA = {"es": "leo", "en": "nora", "pt": "nora", "fr": "nora", "ko": "nora"}
_tts, _cerrojo = None, threading.RLock()


# ---------------------------------------------------------------- escribirlo como se dice
UNI = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve".split()
DEC = "_ _ _ treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()
CEN = "_ ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos".split()
ONE = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TEN = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORD_ES = "_ primero segundo tercero cuarto quinto sexto séptimo octavo noveno décimo".split()
ORD_EN = {1: "first", 2: "second", 3: "third", 5: "fifth", 8: "eighth", 9: "ninth", 12: "twelfth"}


def numero_es(n: int, femenino: bool = False, corto: bool = False) -> str:
    """`corto`: delante de un nombre (un barco, veintiún barcos)."""
    if n < 0:
        return "menos " + numero_es(-n, femenino, corto)
    if n < 30:
        t = UNI[n]
        if n in (1, 21):
            t = {1: "una" if femenino else "un" if corto else "uno", 21: "veintiuna" if femenino else "veintiún" if corto else "veintiuno"}[n]
        return t
    if n < 100:
        return DEC[n // 10] + (f" y {numero_es(n % 10, femenino, corto)}" if n % 10 else "")
    if n == 100:
        return "cien"
    if n < 1000:
        c = CEN[n // 100]
        return (c[:-2] + "as" if femenino and n >= 200 else c) + (f" {numero_es(n % 100, femenino, corto)}" if n % 100 else "")
    if n < 1_000_000:
        m = n // 1000
        return ("mil" if m == 1 else numero_es(m, femenino, True) + " mil") + (f" {numero_es(n % 1000, femenino, corto)}" if n % 1000 else "")
    if n < 10**12:
        m = n // 1_000_000
        return ("un millón" if m == 1 else numero_es(m, False, True) + " millones") + (f" {numero_es(n % 1_000_000, femenino, corto)}" if n % 1_000_000 else "")
    return " ".join(UNI[int(c)] for c in str(n))


def numero_en(n: int, anyo: bool = False) -> str:
    if n < 0:
        return "minus " + numero_en(-n)
    if anyo and 1100 <= n < 2100 and not 2000 <= n < 2010:
        r = n % 100
        return numero_en(n // 100) + (" hundred" if r == 0 else f" oh {ONE[r]}" if r < 10 else " " + numero_en(r))
    if n < 20:
        return ONE[n]
    if n < 100:
        return TEN[n // 10] + (f"-{ONE[n % 10]}" if n % 10 else "")
    if n < 1000:
        return ONE[n // 100] + " hundred" + (f" and {numero_en(n % 100)}" if n % 100 else "")
    for v, t in ((10**9, "billion"), (10**6, "million"), (1000, "thousand")):
        if n >= v:
            if n >= 10**12:
                break
            return f"{numero_en(n // v)} {t}" + (f" {numero_en(n % v)}" if n % v else "")
    return " ".join(ONE[int(c)] for c in str(n))


def _romano(t: str) -> int:
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    n = [v[c] for c in t]
    return sum(-a if a < b else a for a, b in zip(n, [*n[1:], 0]))


UNIDADES = {"km/h": ("kilómetros por hora", "kilometers per hour"), "m/s": ("metros por segundo", "meters per second"), "km²": ("kilómetros cuadrados", "square kilometers"), "m²": ("metros cuadrados", "square meters"), "km": ("kilómetros", "kilometers"), "cm": ("centímetros", "centimeters"), "mm": ("milímetros", "millimeters"),
            "kg": ("kilos", "kilos"), "gr": ("gramos", "grams"), "ml": ("mililitros", "milliliters"), "kwh": ("kilovatios hora", "kilowatt hours"), "kw": ("kilovatios", "kilowatts"), "cv": ("caballos", "horsepower"), "gb": ("gigas", "gigabytes"), "mb": ("megas", "megabytes"), "tb": ("teras", "terabytes"), "°c": ("grados", "degrees"), "ºc": ("grados", "degrees"),
            "%": ("por ciento", "percent"), "€": ("euros", "euros"), "$": ("dólares", "dollars"), "£": ("libras", "pounds"), "°": ("grados", "degrees"), "h": ("horas", "hours"), "min": ("minutos", "minutes"), "s": ("segundos", "seconds"), "m": ("metros", "meters"), "g": ("gramos", "grams"), "l": ("litros", "liters")}
UNO = {"euros": "euro", "dólares": "dólar", "libras": "libra", "kilómetros": "kilómetro", "metros": "metro", "horas": "hora", "minutos": "minuto", "segundos": "segundo", "grados": "grado", "kilos": "kilo", "gramos": "gramo", "litros": "litro", "gigas": "giga", "dollars": "dollar", "pounds": "pound", "kilometers": "kilometer", "meters": "meter", "hours": "hour",
       "minutes": "minute", "seconds": "second", "degrees": "degree", "gigabytes": "gigabyte"}
FEMENINAS = {"horas", "libras", "personas", "veces", "mujeres", "millas", "toneladas", "calles", "partes", "noches", "tardes", "imágenes", "canciones", "opciones", "razones", "formas", "cosas", "semanas"}
NUM = r"\d{1,3}(?:[.,\u202f ]\d{3})+(?!\d)|\d+"


def dilo(t: str, idioma: str = "es") -> str:
    """El texto como se pronuncia: cifras, unidades, siglos y símbolos en letras."""
    es, k = idioma == "es", 0 if idioma == "es" else 1
    t = re.sub(r"[*_#`]", "", t)
    t = "".join(c for c in t if unicodedata.category(c) not in ("So", "Cs", "Co", "Cn") or c in "°€$£").replace("\ufe0f", "")
    t = re.sub(r"[«»“”\"]", "", t).replace("—", ", ").replace("–", "-")
    t = re.sub(r"\s*\(([^)]*)\)", r", \1,", t)
    if idioma not in ("es", "en"):
        return re.sub(r"\s+", " ", t).strip()
    for a, b in ((r"\bn[º°]\s*", "número "), (r"\baprox\.", "aproximadamente"), (r"\bp\. ?ej\.", "por ejemplo"), (r"\betc\.", "etcétera."), (r"\bEE\. ?UU\.?", "Estados Unidos"), (r"\bSr\.", "señor"), (r"\bSra\.", "señora"), (r"\bDr\.", "doctor"), (r"\ba\. ?C\.", "antes de Cristo"), (r"\bd\. ?C\.", "después de Cristo")) if es else \
            ((r"\bapprox\.", "approximately"), (r"\be\.g\.", "for example"), (r"\betc\.", "et cetera."), (r"\bvs\.?\b", "versus"), (r"\bMr\.", "Mister"), (r"\bDr\.", "Doctor"), (r"\bNo\. ?(?=\d)", "number ")):
        t = re.sub(a, b, t)
    t = re.sub(r"\s&\s", " y " if es else " and ", t)
    # Siglos, reyes y guerras
    def romano(m):
        n = _romano(m[2])
        if re.fullmatch(r"(?i)siglos?|capítulo|tomo|parte|chapter|part|war", m[1].split()[-1]):
            return f"{m[1]} {numero_es(n) if es else numero_en(n)}"
        return f"{m[1]} " + ((ORD_ES[n] if n <= 10 else numero_es(n)) if es else "the " + _ordinal_en(n))
    t = re.sub(r"\b((?:[Ss]iglos?|[Cc]apítulo|[Tt]omo|[Pp]arte|[Cc]hapter|[Pp]art|War|[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+))\s+([IVXL]{1,6})\b(?![a-záéíóú'])", lambda m: romano(m) if m[2] != "I" or len(m[1]) > 3 else m[0], t)
    # 18:30 · 1.º · $20 · 3,5 km · 1519
    t = re.sub(r"\b(\d{1,2}):(\d{2})\b", lambda m: (numero_es(int(m[1]), True) + ("" if m[2] == "00" else f" y {numero_es(int(m[2]))}")) if es else (numero_en(int(m[1])) + (" o'clock" if m[2] == "00" else f" {numero_en(int(m[2]))}")), t)
    if es:
        t = re.sub(r"\b(\d{1,2})\.?([ºª])", lambda m: (ORD_ES[int(m[1])][:-1] + ("a" if m[2] == "ª" else "o")) if 0 < int(m[1]) <= 10 else numero_es(int(m[1])), t)
    else:
        t = re.sub(r"\b(\d{1,3})(?:st|nd|rd|th)\b", lambda m: _ordinal_en(int(m[1])), t)
    t = re.sub(rf"([€$£])\s?({NUM})((?:[.,]\d+)?)(\s(?:millones|million|billion|mil millones))?", lambda m: f"{m[2]}{m[3]}{m[4] or ''} {'de ' if m[4] and es else ''}{UNIDADES[m[1]][k]}", t)

    def cifra(m):
        entero, dec, uni, luego = m[1], m[2], m[3], m[4] or ""
        n = int(re.sub(r"\D", "", entero))
        u = UNIDADES[uni.lower()][k] if uni else ""
        if u and n == 1 and not dec:
            u = UNO.get(u.split()[0], u.split()[0]) + u[len(u.split()[0]):]
        nombre = (u or luego).strip().lower()
        if es:
            fem = nombre in FEMENINAS or nombre.endswith(("as", "ciones", "dades")) or nombre in ("hora", "libra", "vez", "persona")
            s = numero_es(n, fem and not dec, bool(nombre) and nombre[:1].isalpha() and not dec and nombre not in ("por ciento", "de", "y", "a", "al", "en", "que", "del", "o"))
            if dec:
                s += " coma " + (" ".join(["cero"] * (len(dec) - 1 - len(dec[1:].lstrip("0")))) + " " + numero_es(int(dec[1:]))).strip()
        else:
            s = numero_en(n, not uni and not dec and len(entero) == 4 and entero.isdigit())
            if dec:
                s += " point " + " ".join(ONE[int(c)] for c in dec[1:])
        return f"{s} {u}{' ' if u and luego else ''}{luego if not u else m[4] or ''}".rstrip() if (u or luego) else s

    unid = "|".join(re.escape(x) for x in sorted(UNIDADES, key=len, reverse=True))
    t = re.sub(rf"(?<![\w.,])({NUM})([.,]\d+)?(?:\s?({unid})(?![\w/]))?(?:(\s[a-záéíóúñü]+))?", lambda m: re.sub(r"\s+", " ", cifra(m)), t, flags=re.IGNORECASE)
    t = t.replace("%", " por ciento" if es else " percent").replace("+", " más " if es else " plus ").replace("=", " igual a " if es else " equals ").replace("/", " ")
    return re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s+", " ", t)).strip()


def _ordinal_en(n: int) -> str:
    if n in ORD_EN:
        return ORD_EN[n]
    if n < 20:
        return ONE[n].rstrip("e") + "th" if n != 9 else "ninth"
    if n % 10 == 0 and n < 100:
        return TEN[n // 10][:-1] + "ieth"
    return (f"{TEN[n // 10]}-{_ordinal_en(n % 10)}" if n < 100 else numero_en(n) + "th")


# ---------------------------------------------------------------- la voz de IA
def modelo() -> Path:
    return baja_paquete(URL, modelos() / NOMBRE, "voice.bin", dos("Bajando la voz de IA (84 MB, solo la primera vez)…", "Downloading the AI voice (84 MB, only once)…"))


def _motor():
    global _tts
    if _tts is None:
        try:
            import sherpa_onnx as so
        except ImportError as e:
            raise Fallo("Falta sherpa-onnx: pip install -r editor/requisitos.txt") from e
        p = str(modelo())
        _tts = so.OfflineTts(so.OfflineTtsConfig(max_num_sentences=1, model=so.OfflineTtsModelConfig(num_threads=3, provider="cpu", supertonic=so.OfflineTtsSupertonicModelConfig(
            duration_predictor=p + "/duration_predictor.int8.onnx", text_encoder=p + "/text_encoder.int8.onnx", vector_estimator=p + "/vector_estimator.int8.onnx", vocoder=p + "/vocoder.int8.onnx",
            tts_json=p + "/tts.json", unicode_indexer=p + "/unicode_indexer.bin", voice_style=p + "/voice.bin"))))
    return _tts


def _genera(t: str, voz: str, idioma: str, velocidad: float) -> tuple[np.ndarray, int]:
    import sherpa_onnx as so
    g = so.GenerationConfig()
    g.sid, g.speed, g.num_steps, g.extra = VOCES[voz][0], VOCES[voz][3] * velocidad, 10, {"lang": idioma}
    a = _motor().generate(t, g)
    x, sr = np.array(a.samples, np.float32), a.sample_rate
    n = sr // 100  # fuera el silencio de los bordes
    e = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    hay = np.flatnonzero(e > max(e.max() * 0.02, 1e-4))
    return (x[max(0, hay[0] - 2) * n : (hay[-1] + 6) * n], sr) if hay.size else (x, sr)


def _oido(x: np.ndarray, sr: int) -> list[dict]:
    y = np.interp(np.arange(int(len(x) * 16000 / sr)) * sr / 16000, np.arange(len(x)), x).astype(np.float32)
    with texto._cerrojo:
        return texto._ajusta(texto._palabras(y), y)


def _llano(t: str) -> list[str]:
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", t)


def _parecido(dicho: str, oido: str, idioma: str) -> float:
    a, b = "".join(_llano(dilo(dicho, idioma))), "".join(_llano(dilo(oido, idioma)))
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def _frases(t: str) -> list[str]:
    return [f.strip() for f in re.findall(r".+?(?:[.!?…]+(?=\s|$)|\n|$)", t, re.S) if re.search(r"\w", f)]


def suena(t: str, tabla: dict | None) -> tuple[str, list[str]]:
    """El texto como hay que decirlo y cómo suena cada palabra: {"One": "uan"}, {"BMW": "be eme uve doble"}, {"New York": "niu york"}."""
    ps = parte(t)
    dice, letras = list(ps), list(ps)
    llanas, libres = [plana(p) for p in ps], [True] * len(ps)
    for k, v in sorted((tabla or {}).items(), key=lambda x: -len(x[0].split())):
        ks, vs = [x for x in map(plana, k.split()) if x], str(v).split()
        n = len(ks)
        if not n or not vs:
            continue
        junto = " ".join(vs)
        suyas = vs if len(vs) == n else [junto[round(j * len(junto) / n) : round((j + 1) * len(junto) / n)] for j in range(n)]
        for i in range(len(ps) - n + 1):
            if all(libres[i : i + n]) and llanas[i : i + n] == ks:
                antes, despues = re.match(r"\W*", ps[i])[0], re.search(r"\W*$", ps[i + n - 1])[0]
                for j in range(n):
                    letras[i + j], libres[i + j], dice[i + j] = suyas[j], False, ""
                dice[i] = antes + junto + despues
    return " ".join(x for x in dice if x), letras


def habla(t: str, voz: str = "leo", idioma: str = "es", velocidad: float = 1.0, pausa: float = 0.28, pronuncia: dict | None = None) -> dict:
    """{ruta, dura, palabras: [{t, en, fin}…]} con las palabras tal y como están escritas. Si algo suena mal, lo repite."""
    if voz not in VOCES:
        raise Fallo(f"No existe la voz «{voz}». Hay: {', '.join(VOCES)}")
    t = re.sub(r"\s+", " ", t).strip()
    dice, letras = suena(t, pronuncia)
    cambia = any(a != b for a, b in zip(parte(t), letras))
    dice = dice if cambia else t
    ruta = sitio().trabajo / "voz" / f"{voz}_{huella(VERSION, t, idioma, velocidad, pausa, *([dice] if cambia else []))}.wav"
    if (d := lee(ruta.with_suffix(".json"))) and ruta.exists():
        return dict(d, ruta=ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with _cerrojo:
        trozos, sr = [], 44100
        for f in _frases(dice):
            mejor = None
            for intento in range(3):
                x, sr = _genera(dilo(f, idioma), voz, idioma, velocidad * (1 - 0.03 * intento))
                r = _parecido(f, " ".join(w["t"] for w in _oido(x, sr)), idioma)
                if mejor is None or r > mejor[0]:
                    mejor = (r, x)
                if r > 0.95:
                    break
            trozos += [mejor[1], np.zeros(int(sr * (pausa + (0.1 if f.endswith(("?", "…", "...")) else 0))), np.float32)]
        x = np.concatenate(trozos[:-1])
    x *= 0.7 / max(np.abs(x).max(), 1e-6)
    m = a_medias(ruta)
    with wave.open(str(m), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    acaba(m, ruta)
    d = {"dura": round(len(x) / sr, 3), "palabras": cuadra(t, _oido(x, sr), len(x) / sr, idioma, letras), "texto": t}
    escribe(ruta.with_suffix(".json"), d)
    return dict(d, ruta=ruta)


def parte(guion: str) -> list[str]:
    """Las palabras de un texto como se van a decir: el signo suelto va con la de antes."""
    return re.findall(r"\S*\w\S*(?:\s[^\w\s]+(?=\s|$))?", guion)


def cuadra(guion: str, oido: list[dict], dura: float, idioma: str = "es", letras: list[str] | None = None) -> list[dict]:
    """Las palabras del guion, tal y como están escritas, con el segundo en que se oyen. `letras`: cómo suena cada una, si no es como se escribe."""
    pals = parte(guion)
    A, dueño = [], []
    for i, w in enumerate(pals):
        for s in _llano(dilo(letras[i] if letras else w, idioma)) or [""]:
            A.append(s), dueño.append(i)
    # Las cifras sueltas se dicen distinto según lo que llevan al lado: se comparan letra a letra, no palabra a palabra
    la = [(c, k) for k, s in enumerate(A) for c in s]
    lb, tb = [], []
    for w in oido:
        s = "".join(_llano(dilo(w["t"], idioma)))
        for j, c in enumerate(s):
            lb.append(c), tb.append(w["en"] + (w["fin"] - w["en"]) * j / len(s))
    sm = difflib.SequenceMatcher(None, [c for c, _ in la], lb, autojunk=False)
    pos, seg = [0.0], [oido[0]["en"] if oido else 0.0]
    for a, b, n in sm.get_matching_blocks():
        if n >= 3 or n and n == len(la):
            for k in (0, n - 1):
                if a + k > pos[-1]:
                    pos.append(a + k), seg.append(max(seg[-1], tb[b + k]))
    fin = oido[-1]["fin"] if oido else dura
    if len(la) > pos[-1]:
        pos.append(len(la)), seg.append(max(seg[-1], min(fin, dura)))
    primero: dict[int, int] = {}
    ultimo: dict[int, int] = {}
    for j, (_, k) in enumerate(la):
        primero.setdefault(dueño[k], j)
        ultimo[dueño[k]] = j + 1
    bordes = sorted(w["en"] for w in oido)
    salen = []
    for i, w in enumerate(pals):
        if i not in primero:
            continue
        en, f = (float(np.interp(z, pos, seg)) for z in (primero[i], ultimo[i]))
        if bordes:  # si hay una palabra que empieza ahí mismo, ese es el sitio
            c = min(bordes, key=lambda b: abs(b - en))
            en = c if abs(c - en) < 0.12 else en
        salen.append({"t": w, "en": round(en, 3), "fin": round(max(f, en + 0.06), 3), **({"suena": letras[i]} if letras and letras[i] != w else {})})
    for a, b in zip(salen, salen[1:]):
        b["en"] = max(b["en"], round(a["en"] + 0.04, 3))
        a["fin"] = round(min(a["fin"], b["en"]) if b["en"] - a["fin"] < 0.2 else a["fin"], 3)
        a["fin"] = max(a["fin"], round(a["en"] + 0.04, 3))
    return salen


# ---------------------------------------------------------------- tu voz leyendo el guion
def _tomas(frases: list[str], ruta: Path, idioma: str) -> list[dict]:
    """Dónde se dice cada frase en la grabación. Si la has repetido, se queda con la última que salió bien."""
    ws = texto.transcribe(ruta)
    if not ws:
        raise Fallo(f"No se oye a nadie en {ruta.name}")
    dichas = ["".join(_llano(dilo(w["t"], idioma))) for w in ws]
    cand = []
    for f in frases:
        b = "".join(_llano(dilo(f, idioma)))
        c, largo = [], len(f.split())
        for i in range(len(ws)):
            for n in {max(1, round(largo * q)) for q in (0.8, 0.9, 1, 1.1, 1.25)}:
                if i + n <= len(ws):
                    sm = difflib.SequenceMatcher(None, b, "".join(dichas[i : i + n]), autojunk=False)
                    if sm.real_quick_ratio() > 0.55 and sm.quick_ratio() > 0.6 and (r := sm.ratio()) > 0.6:
                        c.append((r, i, i + n))
        c.sort(reverse=True)
        cand.append(c[:40])
    # El camino con más aciertos que respeta el orden; a igualdad, la toma más tardía
    n = len(ws)
    mejor: list[tuple[float, int, list]] = [(0.0, 0, [])]
    for c in cand:
        sig = [(p - 0.4, fin, cam + [None]) for p, fin, cam in mejor]
        for r, i, j in c:
            ant = max((m for m in mejor if m[1] <= i), key=lambda m: m[0], default=None)
            if ant:
                sig.append((ant[0] + r + 0.06 * i / n, j, ant[2] + [(i, j)]))
        por_fin: dict[int, tuple] = {}
        for s in sig:
            if s[1] not in por_fin or s[0] > por_fin[s[1]][0]:
                por_fin[s[1]] = s
        mejor = sorted(por_fin.values(), key=lambda s: -s[0])[:60]
    camino = max(mejor, key=lambda s: s[0])[2]
    faltan = [f for f, x in zip(frases, camino) if x is None]
    if faltan:
        raise Fallo(f"En {ruta.name} no encuentro: " + " · ".join(f"«{f[:70]}»" for f in faltan[:4]) + ". Grábalo o quítalo del guion")
    salen = []
    for i, j in camino:
        de = max(ws[i]["en"] - 0.08, ws[i - 1]["fin"] if i else 0)
        a = min(ws[j - 1]["fin"] + 0.12, ws[j]["en"] if j < n else 1e9)
        salen.append({"de": round(de, 3), "a": round(a, 3), "ws": [dict(w, en=w["en"] - de, fin=w["fin"] - de) for w in ws[i:j]]})
    return salen


# ---------------------------------------------------------------- en el montaje
def prepara(codigo: str, m: dict, por_defecto: str | None = None) -> dict:
    """El montaje con cada plano de «narra» durando lo que tarda en decirse, y `_narracion` con los trozos de voz y su plano."""
    planos = m.get("planos") or []
    if not any(p.get("narra") for p in planos):
        return m
    cfg, idioma = m.get("narracion") or {}, m.get("idioma", "es")
    if isinstance(cfg, str):
        cfg = {"voz": cfg}
    pausa, vel = cfg.get("pausa", 0.28), cfg.get("velocidad", 1.0)
    pronuncia = {**lee(sitio().raiz / "pronuncia.json", {}), **(cfg.get("pronuncia") or {})}
    grabada = busca(codigo, cfg["archivo"]) if cfg.get("archivo") else None
    base = cfg.get("voz") or por_defecto or POR_IDIOMA.get(idioma, "leo")
    planos = [dict(p) for p in planos]
    grupos: list[dict] = []  # planos seguidos que dicen una misma frase
    for i, p in enumerate(planos):
        if not p.get("narra"):
            continue
        n = p["narra"] if isinstance(p["narra"], dict) else {"texto": p["narra"]}
        v, t = n.get("voz", base), re.sub(r"\s+", " ", n["texto"]).strip()
        g = grupos[-1] if grupos else None
        if g and g["voz"] == v and g["ix"][-1] == i - 1 and not re.search(r"[.!?…:]['»”\")]*$", g["textos"][-1]) and not planos[i - 1].get("respira") and not p.get("espera"):
            g["ix"].append(i), g["textos"].append(t)
        else:
            grupos.append({"voz": v, "ix": [i], "textos": [t]})
    if grabada:
        tomas = _tomas([" ".join(g["textos"]) for g in grupos], grabada, idioma)
    trozos = []
    for k, g in enumerate(grupos):
        entero = " ".join(g["textos"])
        if grabada:
            t = tomas[k]
            v = {"ruta": grabada, "de": t["de"], "dura": t["a"] - t["de"], "palabras": cuadra(entero, t["ws"], t["a"] - t["de"], idioma)}
        else:
            v = {"de": 0.0, **habla(entero, g["voz"], idioma, vel, pausa, pronuncia)}
        # el corte, donde empieza la primera palabra de cada trozo
        cortes, j = [], 0
        for t in g["textos"]:
            cortes.append(v["palabras"][j]["en"] if j else 0.0)
            j = min(j + len(parte(t)), len(v["palabras"]) - 1)
        seguido = k + 1 < len(grupos) and grupos[k + 1]["ix"][0] == g["ix"][-1] + 1
        p1, pz = planos[g["ix"][0]], planos[g["ix"][-1]]
        espera = p1.get("espera", 0.0)
        final = v["dura"] + (pausa if seguido or g["ix"][-1] + 1 < len(planos) else 0.35) + pz.get("respira", 0.0)
        f = [round((espera + c) * FPS) if n else 0 for n, c in enumerate(cortes)] + [round((espera + final) * FPS)]
        for n, i in enumerate(g["ix"]):
            p, d = planos[i], max(2, f[n + 1] - f[n]) / FPS
            if n == len(g["ix"]) - 1:
                d = max(d, p.get("dura", 0))
            if "clip" in p and "a" in p and not p.get("congela") and not isinstance(p.get("velocidad"), list):  # el trozo elegido se acelera o se frena para caber
                q = (p["a"] - p.get("de", 0.0)) / d
                if not 0.3 <= q <= 4:
                    raise Fallo(f"Plano {i + 1}: la frase dura {d:.1f} s y el trozo de {p['clip']} {p['a'] - p.get('de', 0):.1f} s. Quita «a» para que se ajuste solo, o elige otro trozo")
                p["velocidad"] = round(q, 4)
            else:
                p["dura"] = d
        trozos.append({"plano": g["ix"][0], "dentro": espera, "ruta": v["ruta"], "de": v["de"], "a": v["de"] + v["dura"], "palabras": [dict(w, en=w["en"] + v["de"], fin=w["fin"] + v["de"]) for w in v["palabras"]], "quien": "narrador", "ia": not grabada, "subtitulo": cfg.get("subtitulos", True)})
    return {**m, "planos": planos, "_narracion": trozos}


def coloca(m: dict, planos: list[dict]) -> list[dict]:
    """Los trozos de narración con su segundo en el vídeo. Lo que se dice en un plano con «subtitulos: false» va `mudo`: se oye y no se lee."""
    salen, callan = [], [(p["en"], p["fin"]) for p in planos if p.get("subtitulos") is False]
    for t in m.get("_narracion", []):
        en = planos[t["plano"]]["en"] + t["dentro"]
        ws = [w | {"mudo": True} if any(a <= en - t["de"] + (w["en"] + w["fin"]) / 2 < b for a, b in callan) else w for w in t["palabras"]]
        salen.append({k: v for k, v in t.items() if k not in ("plano", "dentro")} | {"en": en, "palabras": ws})
    return salen
