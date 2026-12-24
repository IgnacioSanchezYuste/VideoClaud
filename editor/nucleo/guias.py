"""Las guías del oficio: lo que lee la IA antes de cada encargo. Un canal puede añadir las suyas en `conocimiento/guias/`."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .comun import APP, Fallo, lee, sitio

DE = APP / "editor/guias"
# En el orden en el que sirven
TEMAS = "editar montaje jugadas estructuras ganchos sonido guion direcciones sin-grabar cortos propia carrusel textos traducir ideas nicho referencia numeros".split()


def formas() -> dict:
    """Las formas de contar un vídeo: {id: {nombre, lema, icono, grupos, estilos, dura, pasos, ojo}}."""
    return {**lee(APP / "editor/estructuras.json"), **lee(sitio().raiz / "conocimiento/estructuras.json", {})}


def forma(id_: str, dura: float | None = None) -> str:
    """Una forma, con los segundos de cada parte si se sabe cuánto va a durar."""
    fs = formas()
    if id_ not in fs:
        raise Fallo(f"No existe la forma «{id_}». Hay: {', '.join(fs)}")
    x, de = fs[id_], 0
    t = [f"**{x['nombre']['es']}** (`{id_}`): {x['lema']['es']}."]
    for i, p in enumerate(x["pasos"], 1):
        rato = f"{de * dura / 100:.0f}–{p['hasta'] * dura / 100:.0f} s" if dura else f"{de}–{p['hasta']} %"
        t.append(f"{i}. **{p['es']}** ({rato}). {p['que']}")
        de = p["hasta"]
    return "\n".join([*t, f"Ojo: {x['ojo']}"])


def _estructuras(id_: str | None) -> str:
    if id_:
        return forma(id_)
    fs = formas()
    return "\n".join(["# Formas de contar un vídeo\n\nSon esqueletos, no plantillas: los porcentajes orientan y se rompen cuando la historia lo pide. Elige por lo que hay que contar, no por el tema. "
                      "Los pasos de cada una: `vc guia estructuras historia`.\n",
                      *[f"- `{k}` · {x['nombre']['es']}. {x['lema']['es']}. {x['dura'][0]}–{x['dura'][1]} s · le van {', '.join(x['estilos'])}" for k, x in fs.items()],
                      "\n## Lo que tienen todas\n- El final se decide antes que el principio.\n- Cada parte abre algo que cierra la siguiente: «pero», «así que», nunca «y además».\n- A mitad hay un cambio que se nota con los ojos cerrados y otro que se nota sin sonido.\n"
                      "- La parte más importante es la que menos cosas tiene encima."])


def _archivos() -> dict:
    salen = {f.stem: [f] for f in DE.glob("*.md")}
    for f in sorted((sitio().raiz / "conocimiento/guias").glob("*.md")):
        salen.setdefault(f.stem, []).append(f)
    return salen


def ejemplos(md: str) -> list[dict]:
    """[{clase, linea, texto, escenas}] de una guía: los bloques de código que se pueden montar tal cual."""
    salen, escenas = [], {}
    for x in re.finditer(r"^```(\S+)(?: ([^\n]*))?\n(.*?)^```", md, re.S | re.M):
        n = md[: x.start()].count("\n") + 2
        if x[1] == "js":
            escenas[Path(x[2]).name] = x[3]
        elif x[1] == "json":
            try:
                salen.append({"clase": x[2] or "", "linea": n, "json": json.loads(x[3]), "escenas": dict(escenas)})
            except ValueError as e:
                salen.append({"clase": "mal", "linea": n, "json": str(e), "escenas": {}})
    return salen


def lista() -> str:
    hay = {**_archivos(), "estructuras": []}
    t = ["Guías (`vc guia editar`):"]
    for k in [*[x for x in TEMAS if x in hay], *sorted(set(hay) - set(TEMAS))]:
        if k == "estructuras":
            t.append(f"  {k:12} Veinte formas de contar un vídeo, paso a paso")
            continue
        x = hay[k][0].read_text("utf-8")
        t.append(f"  {k:12} {re.sub(r'^# ', '', x.splitlines()[0])}")
    return "\n".join([*t, "Y la de cada estilo: `vc estilos impacto`."])


def guia(tema: str | None, detalle: str | None = None) -> str:
    if not tema:
        return lista()
    tema = tema.lower().removesuffix(".md")
    if tema == "estructuras":
        return _estructuras(detalle)
    hay = _archivos()
    if tema not in hay:
        raise Fallo(f"No hay ninguna guía «{tema}».\n{lista()}")
    base, *suyas = [f.read_text("utf-8").strip() for f in hay[tema]]
    return "\n\n".join([base, *[f"## En este canal, además (y manda sobre lo anterior)\n\n{x}" for x in suyas]])
