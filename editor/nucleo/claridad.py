"""Lo que hace que un vídeo no se entienda o maree, medido sobre la línea de tiempo: cámara inquieta, imágenes ampliadas de más, caras
cortadas, planos que no da tiempo a ver, demasiados trucos y demasiado que leer. Lo que se cuenta lo juzga `espectador`."""
from __future__ import annotations

from pathlib import Path

from . import medios
from .comun import FORMATOS

FIJAS = {"marca_agua", "barra", "fondo", "marca", "logo"}  # están todo el rato y no hay que leerlas
LETRA = 17  # letras por segundo que lee cualquiera sin esforzarse


def _toma(p: dict) -> bool:
    return p.get("clase") == "toma" and bool(p.get("ruta"))


def _zoom(p: dict) -> list[float]:
    e = p.get("encuadre") or {}
    z = [q[1] for q in e["puntos"]] if e.get("puntos") else e.get("zoom", 1)
    return z if isinstance(z, list) else [z]


def _mueve(p: dict) -> bool:
    """Si en ese plano la cámara se nota: una foto que se acerca un pelo no cuenta."""
    e, z = p.get("encuadre") or {}, _zoom(p)
    return e.get("movimiento") in ("golpe", "latido", "temblor") or bool(e.get("golpes") or e.get("giro")) or e.get("mano", 0) >= 1 or max(z) / min(z) > 1.07


def trucos(l: dict) -> list[tuple[str, str]]:
    """Los efectos distintos que salen, por su nombre (es, en). Cada uno que se añade hay que entenderlo."""
    sale: dict = {}
    pon = lambda k, es, en: sale.setdefault(k, (es, en))  # noqa: E731
    for p in l["planos"]:
        if t := (p.get("entra") or {}).get("tipo"):
            pon(f"entra {t}", f"transición «{t}»", f"“{t}” transition")
        e, per, marco = p.get("encuadre") or {}, p.get("persona") or {}, p.get("marco")
        if e.get("movimiento") in ("golpe", "latido", "temblor") or e.get("golpes"):
            pon("golpe", "golpes de cámara", "camera hits")
        if e.get("giro"):
            pon("giro", "imagen girada", "tilted picture")
        if per:
            f = per.get("fondo") if isinstance(per, dict) else per
            pon(f"persona {f}", f"fondo «{f or 'silueta'}»", f"“{f or 'outline'}” background")
        if marco and (n := marco.get("tipo", "lleno") if isinstance(marco, dict) else marco) != "lleno":
            pon(f"marco {n}", f"marco «{n}»", f"“{n}” frame")
        if p.get("look"):
            n = p["look"] if isinstance(p["look"], str) else p["look"].get("lut") or "suelto"
            pon(f"look {n}", f"color «{n}»", f"“{n}” colour")
        for k, es, en in (("rampa_", "cambio de velocidad", "speed ramp"), ("reves", "marcha atrás", "reverse"), ("congela", "imagen congelada", "freeze frame"), ("abajo", "pantalla partida", "split screen")):
            if p.get(k):
                pon(k, es, en)
    for e in l["elementos"]:
        if e.get("o") is None or e["tipo"] in FIJAS:
            continue
        if e.get("detras"):
            pon("detras", "texto detrás de la persona", "text behind the person")
        elif e["tipo"] in ("confeti", "estallido", "producto3d"):
            pon(e["tipo"], f"pieza «{e['tipo']}»", f"“{e['tipo']}” graphic")
    return list(sale.values())


LETRA_MIN = 29  # px de un vídeo de 1080: menos, en la mano, no se lee


def _letras(e: dict) -> int:
    def cuenta(v) -> int:
        return len(v.replace("*", "")) if isinstance(v, str) else sum(map(cuenta, v.values() if isinstance(v, dict) else v)) if isinstance(v, (dict, list)) else 0
    return sum(cuenta(e[k]) for k in ("sobre", "texto", "sub", "titulo", "puntos", "dice", "nombre", "cargo", "mensajes", "a", "b", "pie", "unidad", "despues") if k in e)


def _franja(p: dict, F: dict) -> float | None:
    """Qué parte de la pantalla ocupa un clip encajado, sin contar el fondo borroso. Nada, si la llena."""
    enc = p.get("encuadre") or {}
    if enc.get("modo") != "encajar" or p.get("marco") not in (None, "lleno") or p.get("abajo") or "clip" not in p or not Path(p["ruta"]).exists():
        return None
    d, u, r = medios.datos(Path(p["ruta"])), p.get("util") or (0, 0, 1, 1), enc.get("recorta") or 0
    k = d["ancho"] * (u[2] - u[0]) / (d["alto"] * (u[3] - u[1])) / (F["ancho"] / F["alto"])
    return min(1.0, 1 / (k * (1 - r)) if k > 1 else k / (1 - r))


def mira(l: dict, quizas, no) -> None:
    """`quizas` y `no` apuntan un aviso o un fallo: (es, en, segundo, peso)."""
    planos, total, F = l["planos"], l["total"], FORMATOS[l.get("formato", "9:16")]
    tomas, dicho = [p for p in planos if _toma(p)], l.get("dicho", [])
    habla = sum(w["fin"] - w["en"] for w in dicho) > total * 0.35

    # ---- la cámara
    inquietos = [p for p in tomas if _mueve(p)]
    if len(inquietos) >= 3 and len(inquietos) > len(tomas) * 0.4:
        apunta = no if len(inquietos) >= 5 and len(inquietos) > len(tomas) * 0.6 else quizas
        apunta(f"la cámara se mueve en {len(inquietos)} de {len(tomas)} planos: marea y ya no significa nada. Déjala quieta y guarda el acercamiento para una sola frase",
               f"the camera moves in {len(inquietos)} of {len(tomas)} shots: it's dizzying and stops meaning anything. Keep it still and save the push-in for one single line", inquietos[0]["en"], peso=2)
    saltos = [b for a, b in zip(planos, planos[1:]) if _toma(a) and _toma(b) and a["ruta"] == b["ruta"] and not a.get("partida") and not b.get("partida") and not 0.8 < _zoom(b)[0] / _zoom(a)[-1] < 1.25]
    if len(saltos) > max(2, total / 12):
        quizas(f"el tamaño de la imagen pega {len(saltos)} saltos grandes entre planos de la misma toma: con dos encuadres parecidos (1 y 1.12) se sigue mucho mejor",
               f"the picture size jumps a lot {len(saltos)} times between shots of the same take: two similar framings (1 and 1.12) are much easier to follow", saltos[0]["en"], peso=2)
    if pedian := [p for p in tomas if p.get("pedia")]:
        a, b = pedian[0]["pedia"]
        cuales = ", ".join(str(p["n"]) for p in pedian[:8])
        apunta = no if len(pedian) >= 4 and len(pedian) > len(tomas) * 0.4 else quizas
        apunta(f"{'los planos ' + cuales + ' piden' if len(pedian) > 1 else 'el plano ' + cuales + ' pide'} más zoom del que aguanta el clip (×{a:g}; a partir de ×{b:g} se ve borroso) y se {'han' if len(pedian) > 1 else 'ha'} quedado más abierto{'s' if len(pedian) > 1 else ''}. "
               "Mira si aun así se ve lo importante; si no, enséñalo entero con `\"modo\": \"encajar\"` o en una tarjeta",
               f"{'shots ' + cuales + ' ask' if len(pedian) > 1 else 'shot ' + cuales + ' asks'} for more zoom than the clip can take (×{a:g}; past ×{b:g} it looks blurry), so {'they were' if len(pedian) > 1 else 'it was'} kept wider. "
               "Check that what matters is still visible; if not, show the whole frame with `\"modo\": \"encajar\"` or on a card", pedian[0]["en"], peso=2)
    chicos = [(p, k) for p in tomas if (k := _franja(p, F)) and k < 0.42]
    if sum(p["fin"] - p["en"] for p, _ in chicos) > max(2, total * 0.08):
        cuales = ", ".join(str(p["n"]) for p, _ in chicos[:8])
        apunta = no if sum(p["fin"] - p["en"] for p, _ in chicos) > total * 0.35 else quizas
        apunta(f"{'en los planos' if len(chicos) > 1 else 'en el plano'} {cuales} el clip se queda en una franja pequeña entre dos borrones (ocupa el {chicos[0][1]:.0%} de la pantalla): quita `modo` y elige qué parte se ve con `sigue` o `x`; "
               "si hace falta verlo casi entero, `{\"modo\": \"encajar\", \"recorta\": 0.35}` lo agranda perdiendo un poco de los lados",
               f"in {'shots' if len(chicos) > 1 else 'shot'} {cuales} the clip is a small strip between two blurs (it fills {chicos[0][1]:.0%} of the screen): drop `modo` and choose which part shows with `sigue` or `x`; "
               "if you need to see almost all of it, `{\"modo\": \"encajar\", \"recorta\": 0.35}` makes it bigger by losing a little of the sides", chicos[0][0]["en"], peso=2)
    flojos: dict = {}
    for p in tomas:
        lleno = not p.get("marco") or p["marco"] == "lleno"
        if lleno and (p.get("encuadre") or {}).get("modo") != "encajar" and Path(p["ruta"]).exists():
            d, u = medios.datos(Path(p["ruta"])), p.get("util") or (0, 0, 1, 1)
            if max(F["ancho"] / (d["ancho"] * (u[2] - u[0])), F["alto"] / (d["alto"] * (u[3] - u[1]))) > 2.45:
                flojos.setdefault(Path(p["ruta"]).name, (d, p["en"]))
    for n, (d, t) in list(flojos.items())[:3]:
        quizas(f"«{n}» es pequeño ({d['ancho']}×{d['alto']}) y a pantalla completa se ve borroso: ponlo en una tarjeta (`\"marco\": \"tarjeta\"`) o encajado", f"“{n}” is small ({d['ancho']}×{d['alto']}) and looks blurry full screen: put it on a card (`\"marco\": \"tarjeta\"`) or fit it", t, peso=2)
    for p in [p for p in tomas if p.get("corta", 0) > 0.5 and p["fin"] - p["en"] > 0.5][:4]:
        quizas(f"en el plano {p['n']} el borde corta una cara: céntrala con `\"sigue\"` o deja fuera a esa persona", f"in shot {p['n']} the edge cuts through a face: centre it with `\"sigue\"` or leave that person out", p["en"], peso=2)

    # ---- los planos
    visto = [p for p in planos if p["fin"] - p["en"] < 0.7]
    if habla and len(visto) >= 3 and len(visto) > len(planos) * 0.25:
        quizas(f"{len(visto)} planos duran menos de 0,7 s mientras alguien habla: no da tiempo a ver qué son", f"{len(visto)} shots last under 0.7 s while someone is talking: there's no time to see what they are", visto[0]["en"], peso=2)
    if dicho and dicho[0]["en"] < 1.5 and not planos[0].get("narra") and any(p.get("caras") for p in planos):
        cara = next((p["en"] for p in planos if p.get("caras")), 0)
        if cara > 1.6:
            quizas(f"se oye a alguien y no se ve ninguna cara hasta {cara:.1f} s: enseña primero quién habla", f"someone is talking but no face shows until {cara:.1f} s: show who's talking first", 0, peso=2)

    # ---- los trucos
    t = trucos(l)
    if len(t) > 3 + total / 15:
        apunta = no if len(t) > 2 * (3 + total / 15) else quizas
        apunta(f"{len(t)} trucos distintos en {total:.0f} s ({', '.join(x[0] for x in t[:9])}{'…' if len(t) > 9 else ''}): no se sabe a qué mirar. Quédate con uno o dos que signifiquen algo",
               f"{len(t)} different tricks in {total:.0f} s ({', '.join(x[1] for x in t[:9])}{'…' if len(t) > 9 else ''}): nobody knows where to look. Keep one or two that mean something", peso=2)

    # ---- lo que hay que leer a la vez
    leen = [(e, n) for e in l["elementos"] if e.get("o") is not None and e.get("capa", 0) >= 0 and e["tipo"] not in FIJAS and (n := _letras(e)) > 2]
    malos = []
    for e, n in leen:
        a, b = e["en"], e["en"] + e["dura"]
        subs = sum(sum(len(w["t"]) + 1 for w in g["palabras"]) * max(0, min(b, g["fin"]) - max(a, g["en"])) / max(0.05, g["fin"] - g["en"]) for g in l["subtitulos"])
        otras = sum(k * max(0, min(b, o["en"] + o["dura"]) - max(a, o["en"])) / o["dura"] for o, k in leen if o is not e and o["dura"] > 0)
        if subs + otras and (n + otras + subs * 0.6) / LETRA > e["dura"] * 1.35 + 0.3:
            malos.append(e)
    for e in malos[:3]:
        quizas(f"mientras sale «{_rotulo(e)}» hay demasiado que leer a la vez: quita los subtítulos en ese plano (`\"subtitulos\": false`), acorta el texto o déjalo más rato",
               f"there's too much to read at once while “{_rotulo(e)}” is on: drop the subtitles in that shot (`\"subtitulos\": false`), shorten the text or leave it longer", e["en"], peso=2)
    for p in planos:
        juntos = [e for e, _ in leen if min(p["fin"], e["en"] + e["dura"]) - max(p["en"], e["en"]) > 0.6]
        for k in juntos:
            a_la_vez = [e for e in juntos if e["en"] <= k["en"] + 0.3 < e["en"] + e["dura"]]
            if len(a_la_vez) >= 3:
                quizas(f"en el plano {p['n']} hay {len(a_la_vez)} textos a la vez: deja uno", f"shot {p['n']} has {len(a_la_vez)} texts at once: keep one", k["en"], peso=2)
                break
    for px, t in sorted((px, t) for px, t in l.get("letra", {}).values() if px < LETRA_MIN)[:3]:
        quizas(f"«{t}» sale tan pequeño ({px:.0f} px) que en un móvil no se lee: sube su `escala`, dale más sitio o quita texto", f"“{t}” is so small ({px:.0f} px) that it can't be read on a phone: raise its `escala`, give it more room or cut text", peso=2)


def _rotulo(e: dict) -> str:
    x = next((e[k] for k in ("texto", "titulo", "dice", "nombre", "valor", "sobre") if isinstance(e.get(k), (str, int, float)) and e.get(k) != ""), e["tipo"])
    return " ".join(str(x).replace("*", "").split())[:40]
