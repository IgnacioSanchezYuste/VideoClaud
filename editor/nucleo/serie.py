"""Un vídeo «como otro mío»: el mismo formato (estilo, letra, música, arranque, cierre y piezas fijas) con otra historia dentro.

    patron(video)   → lo que hereda un montaje nuevo
    explica(video)  → cómo está hecho aquel, plano a plano, para que la IA repita la estructura
"""
from __future__ import annotations

import copy

from .comun import carpeta, codigo_de, lee

FIJAS = {"barra", "marca_agua", "logo", "creditos"}  # las que están puestas todo el rato
TITULOS = {"titular", "gancho", "palabra", "rotulo", "capitulo", "numeral"}
CIERRES = {"suscribete", "cierre"}


def _montaje(video: str) -> dict:
    return lee(carpeta(video) / "montaje.json") or {}


def patron(video: str) -> dict:
    """{base, arranque, cierre, fijas}: las claves del montaje que se repiten y las piezas que no cambian de un vídeo a otro."""
    m = copy.deepcopy(_montaje(video))
    if not m.get("planos"):
        return {}
    base = {k: m[k] for k in ("estilo", "formato", "look", "idioma", "narracion", "efectos") if k in m}
    if isinstance(base.get("narracion"), dict):
        base["narracion"].pop("archivo", None)
    if isinstance(mu := m.get("musica"), dict):
        base["musica"] = {k: v for k, v in mu.items() if k not in ("partes", "en", "de", "semilla", "archivo")}
    elif mu is False:
        base["musica"] = False
    if isinstance(s := m.get("subtitulos"), dict):
        base["subtitulos"] = {k: v for k, v in s.items() if k not in ("resaltar", "traduce", "manual")}
    elif s is False:
        base["subtitulos"] = False
    if isinstance(p := m.get("portada"), dict):
        base["portada"] = {k: v for k, v in p.items() if k not in ("en", "texto", "sub")}
    primero, ultimo = m["planos"][0], m["planos"][-1]
    return {"base": {k: v for k, v in base.items() if v not in ({}, None)},
            "arranque": next((e for e in primero.get("piezas", []) if e.get("tipo") in TITULOS), None),
            "marco": primero.get("marco"), "cierre": next((e for e in reversed(ultimo.get("piezas", [])) if e.get("tipo") in CIERRES), None),
            "fijas": [{k: v for k, v in e.items() if k != "dura" or e.get("en", 0) > 0.5} for e in m.get("elementos", []) if e.get("tipo") in FIJAS]}


def _pieza(e: dict) -> str:
    t = next((e[k] for k in ("texto", "titulo", "titular", "nombre", "pregunta", "numero", "url", "archivo") if isinstance(e.get(k), (str, int, float))), "")
    return f"{e.get('tipo')}" + (f" «{str(t)[:50]}»".replace("\n", " / ") if t != "" else "") + (" detrás de la persona" if e.get("detras") else "")


def explica(video: str) -> str:
    """El esqueleto de un vídeo ya hecho: qué pasa en cada plano y con qué piezas."""
    from . import canal, montar
    c = codigo_de(video)
    m = _montaje(c)
    if not m.get("planos"):
        return ""
    comp = montar.compone(c)
    t = [f"Dura {comp['total']:.0f} s en {len(comp['planos'])} planos. Cópiale el formato, no lo que cuenta: el mismo arranque, el mismo orden de partes, las mismas piezas en los mismos momentos, la misma música y el mismo cierre. "
         "Quien sigue la serie tiene que reconocerla en el primer segundo. Cambia una sola cosa a mejor si la ves.", ""]
    for p, o in zip(comp["planos"], m["planos"]):
        que = f"escena {_pieza(o['escena'])}" if "escena" in o else "foto" if "imagen" in o else "clip"
        enc = o.get("encuadre") or {}
        mas = [f"zoom {enc['zoom']}" if enc.get("zoom") else "", f"marco {o['marco'] if isinstance(o['marco'], str) else o['marco'].get('tipo')}" if o.get("marco") else "", "persona recortada" if o.get("persona") else "", "con otra imagen encima" if o.get("tapa") else "",
               "pantalla partida" if o.get("abajo") else "", f"entra con {p['entra']['tipo']}" if p.get("entra") else "", *map(_pieza, o.get("piezas", []))]
        dice = " ".join(w["t"] for w in comp["ws"] if p["en"] <= w["en"] < p["fin"])
        t.append(f"{p['n']}. [{p['en']:.1f}–{p['fin']:.1f}] {que}; " + "; ".join(x for x in mas if x) + (f" · dice: «{dice[:90]}»" if dice else ""))
    if m.get("elementos"):
        t += ["", "Por encima de varios planos: " + "; ".join(_pieza(e) for e in m["elementos"])]
    return f"## Tiene que ser como {c}, «{canal.ficha(c)['titulo']}»\n" + "\n".join(t)
