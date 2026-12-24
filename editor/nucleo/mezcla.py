"""Todo lo que se oye: voces, narración, efectos, música y ambiente, ya colocado y a volumen de redes."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import efectos, medios, sonido, voz
from .comun import FPS, SR, Fallo, a_medias, acaba, busca, carpeta, extension, huella, huella_archivo, sitio
from .texto import transcribe

VERSION = 5
CLAVES_MUSICA = {"genero", "archivo", "base", "vol", "agacha", "de", "en", "bpm", "tono", "semilla", "partes"}
VOZ_LUFS = -20.0  # a lo que se deja la voz antes del ajuste final; los efectos se dicen respecto a ella


def voces(codigo: str, m: dict, planos: list[dict], total: float) -> list[dict]:
    """Voces en off grabadas y la narración, con su sitio."""
    from .montar import situa
    salen = []
    for v in m.get("voces", []):
        v = situa(v, planos, total)
        ruta = busca(codigo, v["archivo"])
        de = v.get("de", 0.0)
        salen.append(dict(v, ruta=ruta, de=de, a=min(v.get("a", medios.datos(ruta)["dura"]), de + total - v["en"])))
    for f in voz.coloca(m, planos):
        salen.append(dict(f, a=min(f["a"], f["de"] + total - f["en"])))
    return salen


def sonidos(c: dict) -> list[dict]:
    """Los efectos que pide el montaje y los que pone solo el estilo, con su segundo."""
    from .montar import situa
    m, planos, total = c["m"], c["planos"], c["total"]
    salen = [dict(situa(s, planos, total, c["ws"]), n=i) for i, s in enumerate(m.get("sonidos", []))]
    ef = m.get("efectos", getattr(extension(), "EFECTOS_SOLOS", True))
    if ef is False:
        return salen
    sube = 0 if ef is True else float(ef)
    mapa, autos = c["estilo"]["efectos"], []

    def pon(que, regla, en, dura=0.0, veces=1, paso=0.0):
        if not regla:
            return
        nombre, vol, *cuando = regla
        for i in range(veces if cuando == ["paso"] else 1):
            autos.append({"sonido": nombre, "en": round(en + dura + i * paso + (cuando[0] if cuando and cuando != ["paso"] else 0), 3), "vol": vol + sube - (i > 0) * 1.5, "auto": que})

    for p in planos:
        if t := p.get("entra"):
            if t.get("sonido") is not False:
                regla = [t["sonido"], t.get("vol", -7)] if t.get("sonido") else mapa.get(t["tipo"], efectos.TRANSICION.get(t["tipo"]))
                pon(t["tipo"], regla, p["en"], t["nf"] / FPS * 0.45)
    escenas = [dict(p["escena_"], en=p["en"], dura=p["nf"] / FPS) for p in planos if p.get("escena_")]
    for e in [*escenas, *c["elementos"]]:
        if e.get("sonido") is False or e.get("ya_suena"):
            continue
        regla = [e["sonido"], e.get("sonido_vol", -8)] if isinstance(e.get("sonido"), str) else mapa.get(e["tipo"], efectos.PIEZA.get(e["tipo"]))
        n = next((len(e[k]) for k in ("puntos", "mensajes", "fotos", "hitos", "casillas", "imagenes") if isinstance(e.get(k), list)), 1)
        pon(e["tipo"], regla, e["en"] + e.get("retraso", 0), 0.06, n, e.get("paso", 0.5 if e["tipo"] != "bento" else 0.12))
    # Nunca dos a la vez, ni encima de uno puesto a mano: gana el más fuerte
    fijos = [s["en"] for s in salen]
    autos = [s for s in autos if s["en"] < total and all(abs(s["en"] - x) > 0.12 for x in fijos)]
    autos.sort(key=lambda s: -s["vol"])
    puestos: list[dict] = []
    for s in autos:
        if all(abs(s["en"] - x["en"]) > 0.16 for x in puestos):
            puestos.append(s)
    return salen + sorted(puestos, key=lambda s: s["en"])


def musica_de(c: dict) -> dict | None:
    """La música del montaje. Si no se dice nada, la del estilo; con `false`, ninguna."""
    mu = c["m"].get("musica", True)
    if isinstance(mu, str):
        mu = {"genero": mu}
    if mu is True or (isinstance(mu, dict) and not mu.get("archivo") and not mu.get("base")):
        mu = mu if isinstance(mu, dict) else {}
        mu = {**{k: v for k, v in c["estilo"]["musica"].items() if k not in ("base", "archivo") or not mu.get("genero")}, **mu}
    if not mu:
        return None
    if sobra := set(mu) - CLAVES_MUSICA:
        raise Fallo(f"Música: no conozco {', '.join(sorted(sobra))}. Se puede poner: {', '.join(sorted(CLAVES_MUSICA))}")
    if mu.get("partes"):  # suave, fuerte, sube, calla… en un segundo, en un plano o al decir algo
        from .montar import situa
        mu = {**mu, "partes": [{**{k: v for k, v in s.items() if k in ("en", "pasa")}, "dura": p.get("dura", 0.6)} for p in mu["partes"] for s in [situa({"dura": 1, **p}, c["planos"], c["total"], c["ws"])]]}
    return mu


def _tacos(c: dict) -> list[list[float]]:
    """Dónde suenan las palabras que hay que tapar con un pitido (`"pitar": ["…"]`)."""
    from .montar import _plana
    fuera = {_plana(x) for x in c["m"].get("pitar") or []}
    return [[round(w["en"], 3), round(w["fin"], 3)] for w in c["ws"] if _plana(w["t"]) in fuera] if fuera else []


def huella_sonido(c: dict) -> str:
    rutas = [huella_archivo((p.get("oye") or p)["ruta"]) for p in c["planos"] if "ruta" in p] + [huella_archivo(v["ruta"]) for v in c["voces"]]
    mu = musica_de(c)
    if mu and mu.get("archivo"):
        rutas.append(huella_archivo(busca(c["codigo"], mu["archivo"])))
    quita = ("encuadre", "look", "motivo", "escena", "escena_", "fondo", "marco", "persona", "cara", "caras", "dom", "masc", "ruta", "igualar")
    return huella(VERSION, rutas, [{k: v for k, v in p.items() if k not in quita} for p in c["planos"]], [{k: v for k, v in x.items() if k not in ("x", "ruta")} for x in (*c["voces"], *c["dichos"])], c["sonidos"], mu, _momentos(c) if mu else 0, *([t] if (t := _tacos(c)) else []))


def _momentos(c: dict) -> list[list]:
    """[segundo, fuerza] de lo que la música tiene que acompañar: cortes fuertes, títulos y el golpe final."""
    salen = {0.0: 1.0}
    for p in c["planos"][1:]:
        salen[round(p["en"], 3)] = 0.75 if p.get("entra") else 0.35
    for e in c["elementos"]:
        if e["tipo"] in ("titular", "gancho", "sello", "palabra", "dato", "cierre", "capitulo") and e.get("o"):
            salen[round(e["en"], 3)] = max(salen.get(round(e["en"], 3), 0), 0.6)
    for p in (musica_de(c) or {}).get("partes", []):
        salen[round(p["en"], 3)] = 1.3  # lo que se pide a mano manda
    return [[k, v] for k, v in sorted(salen.items())]


def lista(c: dict) -> bool:
    """¿Está ya compuesta la música de este montaje? Con `False`, `sonoriza(..., ya=True)` pone la de antes mientras tanto."""
    mu = musica_de(c)
    return not mu or bool(mu.get("base") or mu.get("archivo")) or _cual(c, mu, c["total"] - mu.get("en", 0))[1].exists() or not _prima(mu).exists()


def _prima(mu: dict) -> Path:
    return sitio().trabajo / "musica" / f"ultima_{huella({k: v for k, v in mu.items() if k not in ('vol', 'agacha', 'partes', 'en')})}.txt"


def _cual(c: dict, mu: dict, dura: float) -> tuple[tuple, Path]:
    from . import musica
    en = mu.get("en", 0)
    habla = sum(v["a"] - v["de"] for v in c["voces"]) + sum(w["fin"] - w["en"] for w in c["ws"] if w["de"][0] == "p")
    quien = (musica.VERSION, {k: v for k, v in mu.items() if k not in ("vol", "agacha")}, dura, [[round(t - en, 3), f] for t, f in _momentos(c) if t >= en], habla > 0.35 * dura)
    return quien, sitio().trabajo / "musica" / f"{huella(*quien)}.npy"


def _musica(c: dict, mu: dict, dura: float, ya: bool = False) -> np.ndarray:
    propias = getattr(extension(), "BASES", None)
    if mu.get("base") and propias:
        return propias(mu["base"], dura)
    if mu.get("archivo"):
        return medios.sonido(busca(c["codigo"], mu["archivo"]), mu.get("de", 0))
    from . import musica
    (quien, f), prima = _cual(c, mu, dura), _prima(mu)
    if f.exists():
        f.touch()
        prima.write_text(f.name, "utf-8")
        return np.load(f).astype(np.float32)
    if ya and prima.exists() and (g := f.with_name(prima.read_text("utf-8"))).exists():
        return np.load(g).astype(np.float32)  # la de la versión anterior: suena igual aunque no caiga justa en los cortes
    x = musica.compon(*quien[1:])
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = a_medias(f)
    np.save(tmp, x.astype(np.float16))
    acaba(tmp, f)
    prima.write_text(f.name, "utf-8")
    for viejo in sorted(f.parent.glob("*.npy"), key=lambda p: -p.stat().st_mtime)[30:]:
        viejo.unlink(missing_ok=True)
    return x


def sonoriza(c: dict, sale: Path, pistas: Path | None = None, previa: bool = False, ya: bool = False) -> Path:
    """La mezcla completa: voces, efectos y música, a volumen de redes. Con `pistas`, cada cosa también en su archivo, al mismo volumen.
    `previa`: el volumen final se calcula aquí mismo, sin las dos pasadas. `ya`: si la música no está compuesta, vale la de la versión anterior."""
    codigo, m, planos, total = c["codigo"], c["m"], c["planos"], c["total"]
    mz = sonido.Mezcla(total)
    for p in planos:
        o = p.get("oye") or p  # con «tapa» se oye un clip y se ve otro
        if "clip" not in o or p.get("audio") is False or p.get("congela"):
            continue
        d = medios.datos(o["ruta"])
        if not d["audio"]:
            continue
        v, antes, cola = o.get("velocidad", 1), p.get("antes", 0), p.get("cola", 0)
        habla = p.get("voz")
        if habla is None:
            habla = any(o["de"] <= w["en"] <= o["a"] for w in transcribe(o["ruta"]))
        x = sonido.trozo(o["ruta"], max(0, o["de"] - antes * v), min(d["dura"], o["a"] + cola * v), v, p.get("limpiar", bool(habla)), habla,
                         p["audio"] if isinstance(p.get("audio"), (int, float)) and p.get("audio") is not True else 0)
        if not habla and len(x) and p.get("audio") is None:
            x *= sonido.db(min(0.0, -30 - sonido.nivel(x)))  # el ambiente, por debajo; con «audio» en dB manda quien monta
        mz.pon(x, p["en"] - min(antes, o["de"] / v), bool(habla))
    for v in c["voces"]:
        mz.pon(sonido.trozo(v["ruta"], v["de"], v["a"], limpiar=v.get("limpiar", not v.get("ia")), voz=True, vol_db=v.get("vol", 0)), v["en"], True)
    for d in c["dichos"]:
        mz.pon(d["x"], d["en"], True)
    for de, a in _tacos(c):
        mz.tapa(de, a)
    for s in c["sonidos"]:
        if "sonido" in s:
            f = efectos.ficha(s["sonido"])
            # Los del banco traen su volumen medido: `vol` es respecto a la voz. Los propios de un repo van tal cual
            g = s.get("vol", -8) + (VOZ_LUFS - f["lufs"] if f["lufs"] is not None else 0)
            mz.pon(f["x"] * sonido.db(g), s["en"] - f["pto"], False)
        else:
            x = sonido.trozo(busca(codigo, s["archivo"]), s.get("de", 0), s.get("a", s.get("de", 0) + s["dura"]))
            mz.pon(x * sonido.db(s.get("vol", -8)), s["en"], False)
    if mu := musica_de(c):
        en = mu.get("en", 0)
        mz.musica(_musica(c, mu, total - en, ya), mu.get("vol", -9), mu.get("agacha", 10), en)
    if previa:
        sonido.acaba_ya(mz.total(), sale)
        return sale
    crudo = sale.with_suffix(".crudo.wav")
    sonido.escribe_wav(crudo, mz.total())
    medida = sonido.acaba(crudo, sale)
    if pistas:
        g = sonido.db(min(30.0, -14 - float(medida["input_i"]))) if float(medida["input_i"]) > -60 else 1
        for nombre, x in (("voz", mz.voz), ("efectos", mz.resto), ("musica", mz.mus)):
            sonido.escribe_wav(pistas / f"{nombre}.wav", np.clip(x * g, -1, 1))
    crudo.unlink()
    return sale
