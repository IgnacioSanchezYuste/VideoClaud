"""Del vídeo a un carrusel: láminas sueltas con el mismo estilo, para Instagram, LinkedIn (también en PDF) o TikTok.

Una lámina se escribe como un plano del montaje (`clip`, `imagen` o `escena`, con sus `piezas`), y sale quieta.
Las de un vídeo se guardan en `carrusel.json`: {"formato": "4:5", "laminas": [...], "texto": "lo que se escribe al publicarlo"}.
"""
from __future__ import annotations

import copy
import shutil
from pathlib import Path

import numpy as np

from . import canal, estilos, habla, medios, montar
from .comun import FORMATOS, FPS, Fallo, busca, carpeta, codigo_de, corre, di, dos, escribe, extension, lee, nombra, sitio

CUENTAN = {"cita", "fecha", "numeral", "dato", "barras", "linea", "lista", "pasos", "comparativa", "cronologia", "proporcion", "anillo", "tabla", "documento", "periodico", "nota", "tablon", "expediente", "mapa", "chat", "resena", "encuesta",
           "producto3d", "vitrina", "bento", "detalle", "precio", "antes_despues", "variantes", "especificaciones"}  # las piezas que se entienden solas en una foto
LETRA = {"titular", "gancho", "palabra", "texto", "capitulo"}  # lo escrito encima de un plano: también sirve, si no hay nada mejor
IMAGEN = {"foto", "fotos", "producto3d", "vitrina", "recorte", "mapa"}  # escenas que son una imagen: un título encima se lee bien
DE_PASO = {"fondo", "confeti", "cuenta_atras", "marquesina", "suscribete", "cierre", "creditos", "logo", "barra", "marca_agua", "estallido"}  # escenas que en una lámina no dicen nada
DEL_VIDEO = ("en", "dura", "al_decir", "hasta_decir", "hasta_plano", "adelanta", "sonido", "sin_subtitulos", "o")
DE_VIDEO = {"camara_casera", "bandas", "hud"}  # lo que un estilo lleva todo el rato y en una foto quieta no pinta nada: el «REC», el reloj que corre, las bandas de cine
TOPE, TOPE_FOTOS, DURA = 9, 20, 2.8  # láminas: las que se leen y, si son fotos, las que deja Instagram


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


def _nitido(codigo: str, p: dict, o: dict) -> float:
    """El momento más nítido de un plano, mirando el clip."""
    ruta, v = busca(codigo, o["clip"]), p.get("velocidad", 1) if isinstance(p.get("velocidad", 1), (int, float)) and p.get("velocidad", 1) > 0 else 1
    d, medio = medios.datos(ruta), (p["en"] + p["fin"]) / 2
    H = max(2, round(160 * d["alto"] / d["ancho"] / 2) * 2)
    x = corre(["ffmpeg", "-v", "error", "-ss", f"{p.get('de', 0) or 0:.3f}", "-t", f"{(p['fin'] - p['en']) * v:.3f}", "-i", ruta, "-an", "-vf", f"fps=4,scale=160:{H},format=gray", "-f", "rawvideo", "-"]).stdout
    x = np.frombuffer(x[: len(x) // (160 * H) * 160 * H], np.uint8).reshape(-1, H, 160).astype(np.float32)[1:]
    if not len(x):
        return medio
    n = np.abs(4 * x[:, 1:-1, 1:-1] - x[:, :-2, 1:-1] - x[:, 2:, 1:-1] - x[:, 1:-1, :-2] - x[:, 1:-1, 2:]).mean((1, 2))
    return min(p["fin"] - 0.1, p["en"] + (int(n.argmax()) + 1) / 4 / v)


def automatico(video: str) -> list[dict]:
    """Las láminas que salen solas del montaje: la portada, lo que cuenta algo por sí mismo y lo que se pide al final."""
    from . import entrega
    codigo = codigo_de(video)
    c = montar.compone(codigo)
    m, en = c["m"], canal.ficha(codigo)["encargo"]
    ingles = (m.get("idioma") or "es").startswith("en")
    planos, crudos, por = c["planos"], m["planos"], m.get("portada") or {}
    en_t = lambda t: next((i for i, p in enumerate(planos) if p["en"] <= t < p["fin"]), len(planos) - 1)  # noqa: E731
    es = lambda i: crudos[i]["escena"].get("tipo") if "escena" in crudos[i] else None  # noqa: E731  # el tipo de escena, o nada si es una toma
    limpia = lambda e: copy.deepcopy({k: v for k, v in e.items() if k not in DEL_VIDEO and (k != "pos" or isinstance(v, str))})  # noqa: E731  # un sitio en px era para el otro formato
    llano = lambda t: "".join(x for x in (t or "").casefold() if x.isalnum())  # noqa: E731
    try:
        buenos = [x["t"] for x in entrega.mejores(codigo, 4 * len(planos))]  # los momentos para verlos parados: nítidos y con los ojos abiertos
    except Fallo:  # todavía no se ha hecho el vídeo
        buenos = []
    cuando: dict[int, float] = {}
    for t in buenos:
        cuando.setdefault(en_t(t), t)

    def vista(i: int, t: float | None = None) -> dict:
        """Lo que se ve en el plano `i`, como lámina. Sin `t`, en su mejor momento."""
        if es(i):
            return {"escena": limpia(crudos[i]["escena"])}
        if t is None:
            if i not in cuando:
                cuando[i] = _nitido(codigo, planos[i], crudos[i]) if "clip" in crudos[i] else (planos[i]["en"] + planos[i]["fin"]) / 2
            t = cuando[i]
        return _foto_de(codigo, {**crudos[i], "en": planos[i]["en"]}, t)

    def escrito(i: int, cuales: set) -> list[dict]:
        """Las piezas de un plano que se ven a la vez, en el momento en que hay más."""
        xs = [e for e in c["elementos"] if e.get("o") and e["o"][0] == i and e["tipo"] in cuales]
        juntas = max(([y for y in xs if y["en"] <= e["en"] + e["dura"] / 2 < y["en"] + y["dura"]] for e in xs), key=len, default=[])
        return [limpia(crudos[i]["piezas"][e["o"][1]]) for e in juntas if llano(e.get("texto")) not in (llano(titulo["texto"]), "") or e["tipo"] in CUENTAN]  # lo de la portada no se repite

    def con_letra(e: dict, donde: str = "arriba") -> dict | None:
        """La escena, apartada para dejarle sitio a un texto; nada, si no se puede apartar. Las de un canal las aparta su extensión."""
        if e.get("tipo") == "producto3d":
            return {k: v for k, v in e.items() if k not in ("zoom", "alto")} | {"deja": donde}
        return extension().con_letra(e) if donde == "arriba" and hasattr(extension(), "con_letra") else None

    def con(i: int, piezas: list[dict], t: float | None = None) -> dict:
        """El plano con sus piezas. Un producto en 3D se aparta de ellas: en otro formato no caen donde caían."""
        x = vista(i, t)
        if es(i) and (donde := next((q["pos"] for q in piezas if q.get("pos") in ("arriba", "abajo")), None)):
            x["escena"] = con_letra(x["escena"], donde) or x["escena"]
        return x | ({"piezas": piezas} if piezas else {})

    def titulada(i: int, q: dict, t: float | None = None) -> dict:
        """El plano con un título grande. Si sale una persona, va por detrás de su cabeza."""
        return con(i, [{**q, **({"pos": "arriba"} if se_aparta(i) else {"detras": True} if entrega._por_detras(q, planos[i]) else {})}], t)

    se_aparta = lambda i: bool(es(i) and con_letra(crudos[i]["escena"]))  # noqa: E731
    imagen = lambda i: es(i) in (None, *IMAGEN) or se_aparta(i)  # noqa: E731  # le cabe un título

    # La portada
    abre = next((e for e in crudos[0].get("piezas", []) if e.get("tipo") in ("titular", "gancho") and e.get("texto")), {})
    i0 = en_t(por["en"]) if por.get("en") is not None else next((en_t(t) for t in buenos if imagen(en_t(t))), next((i for i in range(len(planos)) if imagen(i)), 0))
    pasa = {"tipo": "rotulo", "texto": "Swipe →" if ingles else "Desliza →", "pos": "abajo", "alinea": "der"}
    titulo = {"tipo": "titular", "texto": entrega.titulo_portada(codigo, m) or abre.get("texto") or habla._dos_lineas(en.get("gancho") or canal.ficha(codigo)["titulo"]),
              **{k: v for k, v in limpia(por).items() if k in ("sobre", "sub", "detras", "pos", "tam", "alinea")}}
    primera = titulada(i0, titulo, por.get("en")) if imagen(i0) else vista(i0) | {"piezas": []}  # una ficha o un documento ya se leen solos
    primera["piezas"].append(pasa)

    # La última, con lo que se pide. Si el vídeo acaba en un cartel, ese; y nunca la misma imagen que la portada
    i9, pide = len(planos) - 1, en.get("cta") or canal.perfil()["cta"] or ("Save it for later" if ingles else "Guárdalo para luego")
    pide = {"tipo": "titular", "texto": habla._dos_lineas(pide)}
    ultima = vista(i9) if es(i9) == "cierre" else titulada(i9, pide) if imagen(i9) and i9 != i0 else {"escena": pide}

    # Y en medio, lo que se entiende solo: datos, listas, citas…
    medio, ya = [], {i0} | ({i9} if es(i9) == "cierre" or imagen(i9) else set())  # lo que se ve en la portada y en la última no se repite
    for i, (p, o) in enumerate(zip(planos, crudos)):
        suyas = escrito(i, CUENTAN)
        if es(i) and (suyas or i not in ya and es(i) in CUENTAN and (es(i) != "producto3d" or o["escena"].get("puntos"))):
            medio.append((p["en"], con(i, suyas)))
        elif not es(i):
            medio += [(p["en"] + (e.get("en") or 0), vista(i, p["fin"] - 0.1) | {"piezas": [limpia(e)]}) for e in o.get("piezas", []) if e.get("tipo") in CUENTAN]
    for e in m.get("elementos", []):
        if e.get("tipo") in CUENTAN:
            t = montar.situa(e, planos, c["total"], c["ws"])["en"]
            medio.append((t, vista(en_t(t), t + 0.5) | {"piezas": [limpia(e)]}))
    if len(medio) < 4:  # con lo que se dice: las frases enteras más fuertes, sobre la cara de quien las dice
        subs = m["subtitulos"] if isinstance(m.get("subtitulos"), dict) else {}
        fuertes = {montar._plana(x) for x in subs.get("resaltar", [])}
        ws = habla.traducido(c["ws"], subs["traduce"])[0] if subs.get("traduce") else c["ws"]
        fr: list[dict] = []
        for f in habla.frases(ws):  # las cortas que van seguidas en el mismo plano, juntas
            if fr and en_t(fr[-1]["en"]) == en_t(f["en"]) and f["en"] - fr[-1]["fin"] < 1 and len((fr[-1]["t"] + " " + f["t"]).split()) <= 14:
                fr[-1] = {**fr[-1], "t": f"{fr[-1]['t']} {f['t']}", "fin": f["fin"]}
            else:
                fr.append(dict(f))
        fr = [f for f in fr if 3 <= len(f["t"].split()) <= 16 and f["en"] > 1.5 and f["t"].rstrip()[-1:] in ".!?…"]  # enteras
        nota = lambda f: sum(montar._plana(x) in fuertes for x in f["t"].split()) + 0.6 * any(ch.isdigit() for ch in f["t"]) + 0.3 * f["t"].endswith(("?", "!"))  # noqa: E731
        for f in sorted(fr, key=nota, reverse=True)[: 5 - len(medio)]:
            t = min((x for x in buenos if f["en"] < x < f["fin"]), default=(f["en"] + f["fin"]) / 2, key=buenos.index)
            i = en_t(t)
            q = {"tipo": "cita", "texto": f["t"], **{"autor": e["nombre"] for e in escrito(i, {"nombre"}) if e.get("nombre")}}
            x = vista(i, t)
            if es(i) is None:  # la imagen arriba y la frase debajo, sobre el fondo del estilo: encima de la imagen se leería a medias
                x |= {"piezas": [q]} if x.get("marco") else {"marco": "arriba", "piezas": [{**q, "pos": "abajo"}]}
            medio.append((t, x if es(i) is None else con(i, [{**q, "pos": "arriba"}]) if se_aparta(i) else {"escena": q}))  # y encima de otra escena no se leería
    cabe = TOPE - 2
    if len(medio) < 4:  # y si no llega, lo que se lee y se ve en los demás planos: con un vídeo de fotos sale un carrusel de fotos
        ya |= {en_t(t) for t, _ in medio}
        que = lambda x: x.get("imagen", x.get("clip"))  # noqa: E731
        puestas, libres = [x for x in (primera, ultima) if que(x)], []
        for i, (p, o) in enumerate(zip(planos, crudos)):
            suyas = escrito(i, CUENTAN | LETRA)
            habla_alguien = "clip" in o and any(w["en"] < p["fin"] - 0.2 and w["fin"] > p["en"] + 0.2 for w in c["ws"])
            if i in ya and not (suyas and i not in (i0, i9)) or es(i) in DE_PASO or habla_alguien and not suyas:
                continue  # la cara de alguien que habla, sin lo que dice, no cuenta nada
            x = con(i, suyas)
            if suyas or es(i) or not any(que(x) == que(y) and abs(x.get("de", 0) - y.get("de", 0)) < 4 for y in puestas):  # ni dos veces lo mismo
                puestas += [x] if que(x) else []
                libres.append((p["en"], x))
        cabe = TOPE_FOTOS - 2 if any("imagen" in x for _, x in libres) else cabe
        n = min(cabe - len(medio), len(libres))
        medio += [libres[round(k * (len(libres) - 1) / max(1, n - 1))] for k in range(n)]
    return [primera, *(x for _, x in sorted(medio, key=lambda x: x[0])[:cabe]), ultima]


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
    est = m.get("estilo") or estilos.marca_estilo(canal.marca())
    est = {**(est if isinstance(est, dict) else {"id": est}), "siempre": [e for e in estilos.resuelve(est, canal.marca())["siempre"] if e["tipo"] not in DE_VIDEO]}
    nuevo = {**{k: m[k] for k in ("idioma", "look") if k in m}, "estilo": est, "id": codigo, **montaje(d["laminas"], d["formato"]), "_obra": "carrusel", "persona_fina": True}  # son fotos: el recorte, el bueno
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
