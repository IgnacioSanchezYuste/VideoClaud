"""De un vídeo largo a varios cortos: el índice de todo lo que se dice y los trozos que más prometen. Elegir, elige la IA (o tú)."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from . import canal, charla, habla, juntos, medios
from .comun import Fallo, calla, carpeta, clips, codigo_de, escribe, nombra, sitio
from .texto import hereda, transcribe

# Lo que suele abrir un buen corto: una pregunta, una cifra, una contradicción, un secreto, un error, una historia
GANCHOS = [(r"\?|^¿", 1.2, "pregunta"), (r"\b\d[\d.,]*\s*(%|€|\$|euros|d[oó]lares|millones|mil|a[nñ]os|veces|kilos|horas)", 1.0, "cifra"),
           (r"\b(nadie|nunca|jam[aá]s|siempre|todo el mundo|nobody|never|always|everyone)\b", 0.8, "absoluto"), (r"\b(error|errores|mentira|falso|fallo|cuidado|peor|mistake|lie|wrong|worst|avoid)\b", 1.0, "error"),
           (r"\b(secreto|truco|clave|lo que no|la verdad|secret|trick|the truth|key)\b", 1.0, "secreto"), (r"\b(una vez|cuando ten[ií]a|recuerdo|me pas[oó]|aquel d[ií]a|once|i remember|when i was|one day)\b", 0.9, "historia"),
           (r"\b(por qu[eé]|la raz[oó]n|c[oó]mo|the reason|how to|why)\b", 0.6, "explica"), (r"\b(gratis|dinero|ganar|perder|free|money|lose|win)\b", 0.6, "dinero"), (r"\b(mejor|primero|[uú]nico|best|first|only)\b", 0.4, "superlativo")]
# Empezar por aquí deja al que mira sin saber de qué se habla
COLGADAS = re.compile(r"^(y|pero|entonces|as[ií] que|porque|que|eso|esto|[eé]l|ella|ellos|adem[aá]s|tambi[eé]n|o sea|and|but|so|because|that|this|it|he|she|they|also|then)\b", re.I)


def _energia(ruta: Path) -> np.ndarray:
    """Nivel de la voz cada medio segundo, respecto a lo normal en ese vídeo."""
    x = medios.sonido(ruta, sr=8000, canales=1)[:, 0]
    e = np.sqrt((x[: len(x) // 4000 * 4000].reshape(-1, 4000) ** 2).mean(1)) + 1e-5
    d = 20 * np.log10(e)
    return d - np.percentile(d, 60)


def candidatos(ruta: Path, dura: tuple[float, float] = (18, 60), cuantos: int = 14) -> list[dict]:
    """Los trozos que mejor aguantan solos: empiezan y acaban en una frase entera, enganchan y se entienden."""
    ws = transcribe(ruta)
    fr = habla.frases(ws)
    if not fr:
        raise Fallo(f"En {ruta.name} no habla nadie: los cortos de un vídeo largo se eligen por lo que se dice")
    e, rep = _energia(ruta), {k for x in habla.tropiezos(ws) if x["que"] == "repetida" for k in range(x["i"], x["j"])}
    vida = lambda a, b: float(np.mean(e[int(a * 2) : int(b * 2) + 1])) if int(a * 2) < len(e) else 0.0
    total, notas = (ws[-1]["fin"] - ws[0]["en"]), []
    por_segundo = len(ws) / max(1, total)
    for i, f in enumerate(fr):
        if f["i"] in rep or len(f["t"].split()) < 3:
            continue
        abre, motivos = 0.0, []
        for patron, v, que in GANCHOS:
            if re.search(patron, f["t"], re.I):
                abre += v
                motivos.append(que)
        abre = min(abre, 2.6) - (1.2 if COLGADAS.match(f["t"]) else 0.9 if f["t"][:1].islower() else 0) - max(0, len(f["t"].split()) - 18) * 0.05
        for j in range(i, len(fr)):
            d = fr[j]["fin"] - f["en"]
            if d > dura[1]:
                break
            if d < dura[0]:
                continue
            dentro = fr[i : j + 1]
            hueco = fr[j + 1]["en"] - fr[j]["fin"] if j + 1 < len(fr) else 2.0
            densidad = sum(x["j"] - x["i"] for x in dentro) / d / por_segundo
            mas = sum(0.25 for x in dentro[1:] for p, _, _ in GANCHOS[:6] if re.search(p, x["t"], re.I))
            nota = 1.6 * abre + min(2.0, mas) + 0.8 * densidad + 0.12 * vida(f["en"], fr[j]["fin"]) + min(0.8, hueco * 0.6) + 0.3 * vida(f["en"], f["fin"]) / 3 - abs(d - 34) / 60 - (0 if re.search(r"[.!?…]$", fr[j]["t"]) else 0.6)
            notas.append((nota, f["en"], fr[j]["fin"], f["t"], fr[j]["t"], motivos))
    notas.sort(key=lambda x: -x[0])
    salen = []
    for n, a, b, t, fin, motivos in notas:
        if all(min(b, x["a"]) - max(a, x["de"]) < 0.35 * min(b - a, x["a"] - x["de"]) for x in salen):
            salen.append({"de": round(a, 2), "a": round(b, 2), "dura": round(b - a, 1), "nota": round(n, 2), "empieza": t, "acaba": fin, "por": motivos})
            if len(salen) >= cuantos:
                break
    return salen


def indice(video: str, ruta: Path) -> Path:
    """Todo lo que se dice, por minutos, con los mejores trozos arriba. Es lo que lee la IA para elegir."""
    ws = transcribe(ruta)
    s = sitio().obra(codigo_de(video)) / f"largo_{ruta.stem}.md"
    t = [f"# {ruta.name} · {medios.datos(ruta)['dura'] / 60:.1f} min", "", "## Trozos que prometen", "", "El orden es una pista, no una decisión: léelos y elige los que cuentan algo entero y sorprenden.", ""]
    for i, c in enumerate(candidatos(ruta), 1):
        t += [f"{i}. **[{c['de']:.1f}–{c['a']:.1f}]** {c['dura']:.0f} s · {', '.join(c['por']) or 'habla seguido'}", f"   - Empieza: {c['empieza']}", f"   - Acaba: {c['acaba']}"]
    t += ["", "## Todo lo que se dice", ""]
    minuto = -1
    e = _energia(ruta)
    for f in habla.frases(ws):
        if int(f["en"] // 60) != minuto:
            minuto = int(f["en"] // 60)
            t += ["", f"### Minuto {minuto}", ""]
        v = float(np.mean(e[int(f["en"] * 2) : int(f["fin"] * 2) + 1])) if int(f["en"] * 2) < len(e) else 0
        t.append(f"- [{f['en']:.1f}–{f['fin']:.1f}] {habla.con_dudas(ws[f['i'] : f['j']])}{' (sube la voz)' if v > 4 else ''}")
    s.write_text("\n".join(t) + "\n", "utf-8")
    return s


def _copia(ruta: Path, de: float, a: float, sale: Path) -> float | None:
    """Un rato de un clip largo en su propio archivo, sin volver a comprimir. Devuelve en qué segundo del original empieza (en un
    fotograma completo, un poco antes de `de`), o None si ese clip no se deja."""
    d = medios.datos(ruta)
    pide = max(0.0, de - 1.5)
    if d["video"] and pide:
        q = calla(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time,flags:format=start_time", "-of", "csv=p=0", "-read_intervals", f"{max(0, pide - 15):.2f}%{pide + 0.1:.2f}", ruta]).stdout.decode("utf-8", "replace").split()
        cero = next((float(x) for x in reversed(q) if re.fullmatch(r"-?[\d.]+", x)), 0.0)
        ks = [float(m[1]) - cero for x in q if (m := re.match(r"(-?[\d.]+),K", x))]
        pide = max((k for k in ks if k <= pide + 0.02), default=None)
        if pide is None:
            return None
    largo = min(d["dura"], a + 1.2) - pide
    r = calla(["ffmpeg", "-v", "error", "-y", "-ss", f"{pide + (0.002 if pide else 0):.4f}", "-i", ruta, "-t", f"{largo:.3f}", "-map", "0:v:0?", "-map", "0:a:0?", "-c", "copy", "-avoid_negative_ts", "make_zero", sale])
    try:
        bien = r.returncode == 0 and medios.datos(sale)["dura"] > (a - de) * 0.95
    except (Fallo, OSError):
        bien = False
    if not bien:
        sale.unlink(missing_ok=True)
        return None
    if not pide:
        return 0.0
    # El sonido se copia desde un poco antes que la imagen, y todo se corre ese poco
    q = calla(["ffprobe", "-v", "error", "-select_streams", "v:0" if d["video"] else "a:0", "-show_entries", "stream=start_time", "-of", "csv=p=0", sale]).stdout.decode("utf-8", "replace").strip().strip(",")
    desde = round(pide - (float(q) if re.fullmatch(r"[\d.]+", q) else 0), 4)
    antes = max(0.0, medios.datos(sale)["dura"] - largo)  # los MKV empiezan a veces varios segundos antes de lo que se les pide
    desde = _cuadra(ruta, sale, desde, 3 + antes) if d["audio"] else desde if antes < 1 else None
    if desde is None:
        sale.unlink(missing_ok=True)
    return desde


def _cuadra(ruta: Path, sale: Path, desde: float, antes: float) -> float | None:
    """En qué segundo del original empieza de verdad la copia, oyendo las dos: hay formatos que no cortan justo donde dicen. None si no casan."""
    dura = min(8.0, medios.datos(sale)["dura"] - 1)
    b = medios.sonido(sale, 0.5, 0.5 + dura, sr=8000, canales=1)[:, 0]
    en = max(0.0, desde + 0.5 - antes)
    a = medios.sonido(ruta, en, desde + 0.5 + dura + 3, sr=8000, canales=1)[:, 0]
    b = b - b.mean() if len(b) else b
    if len(b) < 8000 or len(a) < len(b) or float(b.std()) < 1e-4:
        return desde  # sin nada que oír, se queda con lo que dice el archivo
    n = 1 << (len(a) + len(b)).bit_length()
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)[: len(a) - len(b) + 1]
    e = np.concatenate([[0.0], np.cumsum(a.astype(np.float64) ** 2)])
    c = c / (np.sqrt(np.maximum(e[len(b):] - e[: len(e) - len(b)], 1e-9)) * float(np.sqrt((b.astype(np.float64) ** 2).sum())))
    k = int(c.argmax())
    return round(en + k / 8000 - 0.5, 4) if c[k] > 0.8 else None


def saca(video: str, trozos: list[dict], estilo: str | None = None) -> list[str]:
    """Crea un vídeo corto por cada trozo {de, a, titulo?, gancho?, clip?}: limpio, con estilo y listo para que la IA lo remate."""
    codigo = codigo_de(video)
    hay_ = [c for c in clips(codigo) if not medios.es_foto(c)]
    hay = [c for c in hay_ if medios.datos(c)["audio"] and medios.datos(c)["video"]]
    if not hay:
        raise Fallo(f"{codigo} no tiene ningún vídeo largo")
    f, salen = canal.ficha(codigo), []
    for k, t in enumerate(trozos, 1):
        ruta = next((c for c in hay if c.name == t.get("clip")), max(hay, key=lambda c: medios.datos(c)["dura"]))
        ws = [w for w in charla.oye(codigo, ruta) if t["de"] - 0.05 <= (w["en"] + w["fin"]) / 2 <= t["a"] + 0.05]
        if not ws:
            raise Fallo(f"Entre {t['de']} y {t['a']} s no se dice nada")
        titulo = t.get("titulo") or habla.titular_de(ws) or " ".join(w["t"] for w in ws[:7]).rstrip(",.") + "…"  # con puntos suspensivos es un nombre, no un título: no sale en el vídeo
        encargo = {**{a: b for a, b in f["encargo"].items() if a not in ("cuantos", "duracion", "propuesta")}, "duracion": round(t["a"] - t["de"]), **({"gancho": t["gancho"]} if t.get("gancho") else {})}
        n = canal.nuevo(titulo, "clips", encargo, sale_de={"video": codigo, "clip": ruta.name, "de": t["de"], "a": t["a"]})
        # Cada corto se lleva solo su rato, de la cámara y de todo lo que grababa a la vez: así se analiza en segundos y no en minutos
        suya, desde = carpeta(n) / "clips" / ruta.name, _copia(ruta, t["de"], t["a"], carpeta(n) / "clips" / ruta.name)
        if desde is None:
            canal.pon(n, clips_de=f.get("clips_de") or codigo)
            suya, desde = ruta, 0.0
        else:
            hereda(ruta, suya, desde)
            for x in (charla._grupo(codigo, ruta) or {"clips": []})["clips"]:
                o = next(c for c in hay_ if c.name == x["nombre"])
                de, a_ = juntos.pasa(ruta, o, t["de"]), juntos.pasa(ruta, o, t["a"])
                if o != ruta and de is not None and de >= 0 and a_ <= x["dura"]:
                    en = _copia(o, de, a_, carpeta(n) / "clips" / o.name)
                    if en is not None and medios.datos(o)["audio"]:
                        hereda(o, carpeta(n) / "clips" / o.name, en)
        m = habla.montaje_de(n, suya, [dict(w, en=round(w["en"] - desde, 3), fin=round(w["fin"] - desde, 3)) for w in ws], estilo)
        escribe(carpeta(n) / "montaje.json", m)
        salen.append(n)
    return salen
