"""Montar una conversación: se ve a quien habla, de vez en cuando a quien escucha, y a los dos cuando se cruzan.

Vale con una cámara (se recorta a cada uno) o con varias grabadas a la vez (se elige la que mejor lo ve), y con micro aparte.

    mira(video)            → qué hay: cámaras, micro, voces y qué cara es la de cada voz. None si no hay nada que juntar
    oye(video, clip)       → lo que se dice en un clip, oído por el mejor micro y con el tiempo del clip
    planos(que, ts, tope)  → los planos, a partir de los tramos que se quedan ([{de, a}] en segundos de la cámara base)
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import juntos, medios, quien, vision
from .comun import FORMATOS, busca, clips, codigo_de, escribe, huella, huella_archivo, lee, sitio
from .texto import transcribe

CERCA = 1.12  # si se ve dos veces seguidas a la misma persona, la segunda, un poco más cerca


def _grupo(video: str, clip: Path) -> dict | None:
    return next((g for g in juntos.grupos(video) if any(x["nombre"] == clip.name for x in g["clips"])), None)


def oye(video: str, clip: Path) -> list[dict]:
    """Las palabras de un clip. Si había un micro mejor grabando a la vez, se escuchan en él y se pasan al tiempo del clip."""
    g = _grupo(video, clip)
    if not g or g["micro"] == clip.name:
        return transcribe(clip)
    m = busca(video, g["micro"])
    ws = []
    for w in transcribe(m):
        en, fin = juntos.pasa(m, clip, w["en"]), juntos.pasa(m, clip, w["fin"])
        if en is not None and en > -0.02 and fin < medios.datos(clip)["dura"]:
            ws.append(dict(w, en=round(max(0.0, en), 3), fin=round(fin, 3)))
    return ws or transcribe(clip)


def mira(video: str, clip: Path | None = None) -> dict | None:
    """{base, micro, camaras: [{ruta, d, gente, voz}], voces: {n: segundos}, turnos} o None si no es una conversación con caras."""
    codigo = codigo_de(video)
    con = [c for c in medios.buenos(codigo) if not medios.es_foto(c) and medios.datos(c)["video"] and medios.datos(c)["audio"]]
    if not con:
        return None
    base = clip or max(con, key=lambda c: medios.datos(c)["dura"])
    g = _grupo(codigo, base)
    if g and not clip:
        base = busca(codigo, g["base"])
    camaras = [{"ruta": base, "d": 0.0}] + [{"ruta": busca(codigo, x["nombre"]), "d": juntos.encaja(base, busca(codigo, x["nombre"]))["d"]} for x in (g or {"clips": []})["clips"] if x["video"] and x["nombre"] != base.name]
    for c in camaras:
        c["gente"] = vision.personas(c["ruta"])
    if sum(len(c["gente"]) for c in camaras) < 2:
        return None
    micro = busca(codigo, g["micro"]) if g else base
    pasa = lambda t: t if micro == base else juntos.pasa(micro, base, t)  # noqa: E731
    ts = [[pasa(a), pasa(b), q] for a, b, q in quien.quienes(micro)]
    dura: dict[int, float] = {}
    for a, b, q in ts:
        dura[q] = dura.get(q, 0) + b - a
    total = sum(dura.values()) or 1
    if sum(d > max(1.0, 0.08 * total) for d in dura.values()) < 2:
        return None
    for c in camaras:
        c["voz"] = quien.caras_de(c["ruta"], ts, c["d"])
    if len({(i, p) for i, c in enumerate(camaras) for p in c["voz"].values()}) < 2:
        return None
    return {"base": base, "micro": micro, "camaras": camaras, "voces": {k: round(v, 1) for k, v in dura.items()}, "turnos": ts}


def _donde(que: dict, voz: int) -> tuple[dict, dict] | None:
    """La cámara que mejor ve a quien pone esa voz: la que lo saca más grande, y mejor si sale solo."""
    ve = [(c, p) for c in que["camaras"] for n, k in c["voz"].items() if n == voz for p in c["gente"] if p["n"] == k]
    return max(ve, key=lambda x: x[1]["alto"] * medios.datos(x[0]["ruta"])["alto"] * (1.25 if len(x[0]["gente"]) == 1 else 1), default=None)


def _repasa(que: dict, ws: list[dict]) -> None:
    """El sonido se equivoca con las frases cortas: si quien mueve la boca es claramente otro, la frase es suya."""
    voces = [v for v in que["voces"] if _donde(que, v)]
    if len(voces) < 2:
        return
    f = sitio().trabajo / "quien" / f"r_{huella(quien.VERSION, [huella_archivo(c['ruta']) for c in que['camaras']], [c['voz'] for c in que['camaras']])}.json"
    sabe = lee(f, {})
    fs = [x for x in quien.frases(ws) if x[-1]["fin"] - x[0]["en"] > 0.45]
    faltan = [x for x in fs if f"{x[0]['en']:.2f}-{x[-1]['fin']:.2f}" not in sabe]

    def boca(x: list[dict]) -> list[float]:
        salen = []
        for v in voces:
            c, p = _donde(que, v)
            de = x[0]["en"] + c["d"]
            salen.append(round(float(quien._boca(c["ruta"], max(0, de), min(3.0, x[-1]["fin"] - x[0]["en"]), [p])[0]), 4) if de > -0.1 else 0.0)
        return salen
    with ThreadPoolExecutor(3) as ex:
        for x, r in zip(faltan, ex.map(boca, faltan)):
            sabe[f"{x[0]['en']:.2f}-{x[-1]['fin']:.2f}"] = r
    if faltan:
        escribe(f, sabe)
    for x in fs:
        r = dict(zip(voces, sabe[f"{x[0]['en']:.2f}-{x[-1]['fin']:.2f}"]))
        mejor = max(r, key=r.get)
        if mejor != x[0]["q"] and r[mejor] > 0.05 and r.get(x[0]["q"], 0) < 0.35 * r[mejor]:
            for w in x:
                w["q"] = mejor


def _zoom(cam: dict, p: dict, W: int, H: int, quiere: float, x: float = 1.0) -> float:
    """El zoom con el que la cara mide `quiere` del alto de la pantalla, sin estirar el clip más de la cuenta. Con `x`, un poco más cerca."""
    d = medios.datos(cam["ruta"])
    z = quiere / (p["alto"] * d["alto"] * max(W / d["ancho"], H / d["alto"]) / H)
    return round(min(max(1.0, z), max(1.0, medios.tope(cam["ruta"], W, H) / CERCA)) * x, 2)


def _mitad(cam: dict, p: dict, W: int, H: int) -> dict:
    """Una mitad de la pantalla partida: tan cerca que no asome el de al lado."""
    d, z = medios.datos(cam["ruta"]), _zoom(cam, p, W, H // 2, 0.3)
    otros = [abs(o["x"] - p["x"]) * d["ancho"] - o["alto"] * d["alto"] * 0.55 for o in cam["gente"] if o["n"] != p["n"]]
    if otros and min(otros) > 0:
        esc = max(W / d["ancho"], H / 2 / d["alto"])
        z = max(z, min(W / 2 / esc / min(otros), 3.2 / esc))
    return {"sigue": p["n"], "zoom": round(min(z, medios.tope(cam["ruta"], W, H // 2)), 2), "altura_cara": 0.42}


def _parte(ws: list[dict], a: float, b: float, donde: float) -> float | None:
    """El hueco entre dos palabras más cercano a `donde`, lejos de los bordes."""
    xs = [(max(p["fin"], q["en"] - 0.05), 0.0 if p["t"][-1:] in ".,;:!?…" else 0.35) for p, q in zip(ws, ws[1:]) if p["fin"] - a > 0.8 and b - q["en"] > 0.8]
    return round(min(xs, key=lambda x: abs(x[0] - donde) + x[1])[0], 3) if xs else None


def resumen(video: str, hazlo: bool = True) -> dict:
    """Lo que se grabó a la vez, quién sale y quién habla, para enseñarlo. Se guarda.

    {grupos, gente: {clip: [x de cada cara, de izquierda a derecha]}, voces: [{n, segundos, clip, persona, en, dice}]}"""
    codigo = codigo_de(video)
    f, marca = sitio().obra(codigo) / "juntos.json", huella(quien.VERSION, 4, [huella_archivo(c) for c in clips(codigo)])
    d = lee(f, {})
    if d.get("marca") == marca or not hazlo:
        return d if d.get("marca") == marca else {}
    con = [c for c in medios.buenos(codigo) if not medios.es_foto(c) and medios.datos(c)["video"] and medios.datos(c)["audio"]]
    gente = {c.name: [round(p["x"], 2) for p in vision.personas(c)] for c in medios.buenos(codigo) if not medios.es_foto(c) and medios.datos(c)["video"] and vision.a_la_vez(c)}
    d = {"marca": marca, "grupos": juntos.grupos(codigo), "gente": {k: v for k, v in gente.items() if len(v) > 1}, "voces": []}
    q = mira(codigo) if con and max(medios.datos(c)["dura"] for c in con) < 900 else None
    if q:
        fs = quien.frases(palabras(q))
        for v in sorted(q["voces"]):
            ve, suyas = _donde(q, v), [f for f in fs if f[0]["q"] == v]
            larga = max(suyas, key=lambda x: min(12, len(x)), default=[])
            en = (larga[0]["en"] + larga[-1]["fin"]) / 2 + (ve[0]["d"] if ve else 0) if larga else 0
            cara = min(vision.pista(ve[0]["ruta"], ve[1]["n"]), key=lambda c: abs(c[0] - en), default=None) if ve else None  # dónde está justo entonces
            d["voces"].append({"n": v, "segundos": q["voces"][v], "clip": ve[0]["ruta"].name if cara else None, "persona": ve[1]["n"] if cara else None,
                               **(dict(zip(("en", "x", "y", "alto"), (round(float(k), 3) for k in cara[:4]))) if cara else {}), "dice": " ".join(w["t"] for w in larga)[:90]})
    escribe(f, d)
    return d


def palabras(que: dict) -> list[dict]:
    """Lo que se dice en la conversación, con su voz (`q`) y en el tiempo de la cámara base."""
    base, micro = que["base"], que["micro"]
    ws = quien.palabras(micro)
    return ws if micro == base else [dict(w, en=round(juntos.pasa(micro, base, w["en"]), 3), fin=round(juntos.pasa(micro, base, w["fin"]), 3)) for w in ws]


def planos(que: dict, ts: list[dict], tope: float = 4.0, formato: str = "9:16") -> list[dict]:
    """Los planos de la conversación. `ts`: los tramos de la cámara base que se quedan."""
    W, H = FORMATOS[formato]["ancho"], FORMATOS[formato]["alto"]
    base = que["base"]
    dentro = [w for w in palabras(que) if any(t["de"] - 0.05 <= (w["en"] + w["fin"]) / 2 <= t["a"] + 0.05 for t in ts)]
    _repasa(que, dentro)
    # Cada tramo, partido donde cambia la voz
    piezas: list[dict] = []
    for t in ts:
        suyas = [w for w in dentro if t["de"] - 0.05 <= (w["en"] + w["fin"]) / 2 <= t["a"] + 0.05]
        if not suyas:
            continue
        g = [[suyas[0]]]
        for w in suyas[1:]:
            g[-1].append(w) if w["q"] == g[-1][-1]["q"] else g.append([w])
        # Un «sí» suelto en medio de lo que dice otro no merece un corte
        i = 1
        while i < len(g) - 1:
            if g[i][-1]["fin"] - g[i][0]["en"] < 0.6 and g[i - 1][0]["q"] == g[i + 1][0]["q"]:
                g[i - 1] += g.pop(i) + g.pop(i)
            else:
                i += 1
        de = t["de"]
        for i, x in enumerate(g):
            # Al cambiar de voz, primero se oye y un pelo después se ve
            a = round(g[i + 1][0]["en"] + min(0.09, (g[i + 1][0]["fin"] - g[i + 1][0]["en"]) / 2 - 0.02), 3) if i + 1 < len(g) else t["a"]
            if a - de > 0.2:
                piezas.append({"de": de, "a": a, "q": x[0]["q"], "ws": x})
                de = a
    if not piezas:
        return []
    voces = sorted(que["voces"], key=lambda v: -que["voces"][v])
    ven = {v: _donde(que, v) for v in voces}
    con = [v for v in voces if ven[v]]
    dos = sorted(con[:2], key=lambda v: (ven[v][1]["x"] + (0 if len(que["camaras"]) == 1 else [c is ven[v][0] for c in que["camaras"]].index(True))))

    def monta(v: int | None, k: int, partido: bool = False) -> dict:
        """El plano que enseña a `v`; con `partido`, a los dos."""
        if partido and len(dos) == 2:
            (ca, pa), (cb, pb) = ven[dos[0]], ven[dos[1]]
            q = {"encuadre": _mitad(ca, pa, W, H), "abajo": {"clip": cb["ruta"].name, "encuadre": _mitad(cb, pb, W, H)}}
        else:
            ca, pa = ven[v] if ven.get(v) else ven[con[0]]
            # Cada persona, siempre con el mismo encuadre. Si se la ve dos veces seguidas, la segunda un poco más cerca
            z = _zoom(ca, pa, W, H, 0.2 if H > W else 0.3, CERCA if seguidas % 2 else 1.0)
            q = {"encuadre": {"sigue": pa["n"] if len(ca["gente"]) > 1 else "cara", "zoom": z}}
        return q if ca["ruta"] == base else {"tapa": {"clip": ca["ruta"].name, **q}}

    puede = len(dos) == 2 and H > W
    corto = [p["a"] - p["de"] < 1.7 for p in piezas]
    # Se cruzan: tres seguidos muy cortos de voces distintas. Ahí, la pantalla partida
    cruce = [False] * len(piezas)
    for i in range(len(piezas) - 2):
        if puede and all(corto[i : i + 3]) and piezas[i]["q"] != piezas[i + 1]["q"] != piezas[i + 2]["q"]:
            cruce[i : i + 3] = [True] * 3
    salen, k, sin_ver, antes, seguidas, vista_ = [], 0, 0.0, None, 0, None
    for i, p in enumerate(piezas):
        d, q = p["a"] - p["de"], p["q"]
        otro = next((v for v in con if v != q), None)

        def pon(de: float, a: float, ve: int | None, partido: bool = False) -> None:
            nonlocal k, seguidas, vista_
            seguidas, vista_ = seguidas + 1 if ve == vista_ and not partido else 0, None if partido else ve
            salen.append({"clip": base.name, "de": round(de, 3), "a": round(a, 3), "quien": q, **monta(ve, k, partido)})
            k += 1
        sin_ver += d
        if cruce[i]:
            pon(p["de"], p["a"], q, True)
            sin_ver = 0
        elif d > 3.6 and otro and i and (x := _parte(p["ws"], p["de"], p["a"], p["de"] + d * 0.52)):
            y = _parte(p["ws"], x, p["a"], x + 1.4) if p["a"] - x > 2.6 else None  # a media frase, la cara de quien escucha
            pon(p["de"], x, q)
            pon(x, y or p["a"], otro, not y and puede)
            if y:
                pon(y, p["a"], q)
            sin_ver = 0
        elif d > tope and (x := _parte(p["ws"], p["de"], p["a"], p["de"] + d / 2)):
            pon(p["de"], x, q)
            pon(x, p["a"], q)
        else:
            pon(p["de"], p["a"], q if ven.get(q) else otro, puede and sin_ver > 9 and q != antes)
            sin_ver = 0 if sin_ver > 9 and q != antes else sin_ver
        antes = q
    return salen
