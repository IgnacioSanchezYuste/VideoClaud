"""Del vídeo a un carrusel: láminas sueltas con el mismo estilo, para Instagram, LinkedIn (también en PDF) o TikTok.

Una lámina se escribe como un plano del montaje (`clip`, `imagen` o `escena`, con sus `piezas`), y sale quieta.
Las de un vídeo se guardan en `carrusel.json`: {"formato": "4:5", "laminas": [...], "texto": "lo que se escribe al publicarlo"}.
"""
from __future__ import annotations

import copy
import shutil
from pathlib import Path

from . import canal, habla, medios, montar
from .comun import FORMATOS, FPS, Fallo, busca, carpeta, codigo_de, di, dos, escribe, lee, nombra, sitio

CUENTAN = {"cita", "fecha", "numeral", "dato", "barras", "linea", "lista", "pasos", "comparativa", "cronologia", "proporcion", "anillo", "tabla", "documento", "periodico", "nota", "tablon", "expediente", "mapa", "chat", "resena", "encuesta",
           "producto3d", "vitrina", "bento", "detalle", "precio", "antes_despues", "variantes", "especificaciones"}  # las piezas que se entienden solas en una foto
DEL_VIDEO = ("en", "dura", "al_decir", "hasta_decir", "adelanta", "sonido", "sin_subtitulos", "o")
TOPE, DURA = 9, 2.8


def _foto_de(codigo: str, p: dict, t: float) -> dict:
    """Lo que se ve en el segundo `t` del vídeo, como lámina: el mismo clip parado ahí."""
    q = {k: copy.deepcopy(p[k]) for k in ("encuadre", "look", "marco", "fondo", "persona", "igualar") if p.get(k)}
    if isinstance(q.get("encuadre"), dict):
        z = q["encuadre"].get("zoom")
        q["encuadre"] = {k: v for k, v in q["encuadre"].items() if k not in ("movimiento", "golpes", "puntos", "mano")} | ({"zoom": max(1.0, z[-1] if isinstance(z, list) else z) if z else 1.0})
    if "imagen" in p:
        return {"imagen": p["imagen"], **q}
    ruta = busca(codigo, p["clip"])
    v = p.get("velocidad", 1) if isinstance(p.get("velocidad", 1), (int, float)) else 1
    return {"clip": p["clip"], "de": round(min(max(0.0, medios.datos(ruta)["dura"] - 0.1), p.get("de", 0) + max(0.0, t - p["en"]) * v), 2), **q}


def automatico(video: str) -> list[dict]:
    """Las láminas que salen solas del montaje: la portada, lo que cuenta algo por sí mismo y lo que se pide al final."""
    codigo = codigo_de(video)
    c = montar.compone(codigo)
    m, en = c["m"], canal.ficha(codigo)["encargo"]
    ingles = (m.get("idioma") or "es").startswith("en")
    planos, crudos = c["planos"], m["planos"]
    en_t = lambda t: next((i for i, p in enumerate(planos) if p["en"] <= t < p["fin"]), len(planos) - 1)  # noqa: E731
    vista = lambda i, t: {"escena": copy.deepcopy(crudos[i]["escena"])} if "escena" in crudos[i] else _foto_de(codigo, {**crudos[i], "en": planos[i]["en"]}, t)  # noqa: E731
    por = m.get("portada") or {}
    t0 = por.get("en") if por.get("en") is not None else min(1.0, planos[0]["fin"] / 2)
    abre = next((e for e in crudos[0].get("piezas", []) if e.get("tipo") in ("titular", "gancho") and e.get("texto")), None)
    texto = por.get("texto") or (abre or {}).get("texto") or habla._dos_lineas(en.get("gancho") or canal.ficha(codigo)["titulo"])
    salen = [vista(en_t(t0), t0) | {"piezas": [{"tipo": "titular", "texto": texto, **{k: v for k, v in por.items() if k in ("sobre", "sub", "detras", "pos", "tam", "alinea")}, **({"detras": True} if (abre or {}).get("detras") else {})},
                                               {"tipo": "rotulo", "texto": "Swipe →" if ingles else "Desliza →", "pos": "abajo", "alinea": "der"}]}]
    medio, ya = [], {en_t(t0), len(planos) - 1}  # lo que se ve en la portada y en la última no se repite en medio
    for i, (p, o) in enumerate(zip(planos, crudos)):
        if "escena" in o and o["escena"].get("tipo") in CUENTAN and i not in ya and (o["escena"]["tipo"] != "producto3d" or o["escena"].get("puntos")):
            medio.append((p["en"], {"escena": copy.deepcopy(o["escena"])}))
        medio += [(p["en"] + e.get("en", 0), vista(i, p["fin"] - 0.1) | {"piezas": [{k: v for k, v in e.items() if k not in DEL_VIDEO}]}) for e in o.get("piezas", []) if e.get("tipo") in CUENTAN and "escena" not in o]
    for e in m.get("elementos", []):
        if e.get("tipo") in CUENTAN:
            t = montar.situa(e, planos, c["total"], c["ws"])["en"]
            medio.append((t, vista(en_t(t), t + 0.5) | {"piezas": [{k: v for k, v in e.items() if k not in DEL_VIDEO}]}))
    if len(medio) < 4:  # con lo que se dice: las frases enteras más fuertes, sobre la cara de quien las dice
        fuertes = {montar._plana(x) for x in ((m.get("subtitulos") or {}).get("resaltar", []) if isinstance(m.get("subtitulos"), dict) else [])}
        fr = [f for f in habla.frases(c["ws"]) if 4 <= len(f["t"].split()) <= 16 and f["en"] > 1.5 and f["t"].rstrip()[-1:] in ".!?…"]  # enteras
        nota = lambda f: sum(montar._plana(x) in fuertes for x in f["t"].split()) + 0.6 * any(ch.isdigit() for ch in f["t"]) + 0.3 * f["t"].endswith(("?", "!"))  # noqa: E731
        for f in sorted(fr, key=nota, reverse=True)[: 5 - len(medio)]:
            t = (f["en"] + f["fin"]) / 2
            medio.append((t, vista(en_t(t), t) | {"piezas": [{"tipo": "cita", "texto": f["t"]}]}))
    salen += [x for _, x in sorted(medio, key=lambda x: x[0])[: TOPE - 2]]
    pide = en.get("cta") or canal.perfil()["cta"] or ("Save it for later" if ingles else "Guárdalo para luego")
    t = c["total"] - 0.4
    salen.append(vista(en_t(t), t) | {"piezas": [{"tipo": "titular", "texto": habla._dos_lineas(pide)}]})
    return salen


def montaje(laminas: list[dict], formato: str) -> dict:
    """Las láminas como un montaje: cada una, un plano quieto que dura lo justo para que todo acabe de entrar."""
    planos = []
    for x in copy.deepcopy(laminas):
        for e in (*x.get("piezas", []), *([x["escena"]] if "escena" in x else [])):
            e |= {"queda": True, "sonido": False}
            if e is not x.get("escena"):
                e.pop("en", None), e.pop("dura", None)
        planos.append({k: v for k, v in x.items() if k not in ("a", "entra", "narra", "dura")} | {"dura": DURA} | ({"congela": True, "audio": False} if "clip" in x else {}))
    return {"formato": formato, "planos": planos, "subtitulos": False, "musica": False}


def haz(video: str, laminas: list[dict] | None = None, formato: str | None = None, avance=lambda x, que: None) -> list[Path]:
    """Saca las láminas a publicar/<vídeo>/carrusel/01.jpg… y un PDF con todas."""
    from PIL import Image
    codigo = codigo_de(video)
    f = carpeta(codigo) / "carrusel.json"
    d = lee(f, {})
    if laminas is not None or not d.get("laminas"):
        d["laminas"] = laminas if laminas is not None else automatico(codigo)
    d["formato"] = formato or d.get("formato") or "4:5"
    if d["formato"] not in FORMATOS:
        raise Fallo(f"No existe el formato «{d['formato']}». Hay: {', '.join(FORMATOS)}")
    if not 2 <= len(d["laminas"]) <= 20:
        raise Fallo(dos("Un carrusel lleva entre 2 y 20 láminas", "A carousel has between 2 and 20 slides"))
    m = lee(carpeta(codigo) / "montaje.json", {})
    avance(0.1, dos("Dibujo las láminas", "Drawing the slides"))
    nuevo = {**{k: m[k] for k in ("estilo", "idioma", "look") if k in m}, "id": codigo, **montaje(d["laminas"], d["formato"]), "_obra": "carrusel"}
    F = FORMATOS[d["formato"]]
    fotos = montar.foto(codigo, [(k + 1) * DURA - 2.5 / FPS for k in range(len(nuevo["planos"]))], F["ancho"], nuevo)
    sale = sitio().publicar / carpeta(codigo).name / "carrusel"
    shutil.rmtree(sale, ignore_errors=True)
    sale.mkdir(parents=True)
    salen = []
    for k, x in enumerate(fotos, 1):
        salen.append(sale / f"{k:02d}.jpg")
        shutil.copy(x, salen[-1])
    ims = [Image.open(x).convert("RGB") for x in salen]
    ims[0].save(sale / f"{codigo}.pdf", save_all=True, append_images=ims[1:], resolution=144, quality=92)
    if d.get("texto"):
        (sale / "texto.txt").write_text(d["texto"].strip() + "\n", "utf-8")
    escribe(f, d)
    avance(1, dos("Carrusel hecho", "Carousel ready"))
    di(f"{len(salen)} láminas en {nombra(sale)}")
    return salen


__all__ = ["automatico", "haz", "montaje"]
