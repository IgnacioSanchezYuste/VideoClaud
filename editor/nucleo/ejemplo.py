"""Un vídeo ya montado, para ver cómo está hecho un estilo y tocarlo sin miedo: la muestra de su galería, con sus clips."""
from __future__ import annotations

import json
import re
import shutil

from . import canal, estilos
from .comun import APP, Fallo, carpeta, carpetas, dos, escribe, lee, sitio
from .guias import ejemplos

BANCO = APP / "editor/banco/muestras"


def en_ingles(m: dict) -> dict:
    """El mismo montaje con los textos en inglés. Lo que no esté en la lista se queda como está."""
    d = lee(BANCO / "en.json", {})

    def pasa(x):
        return {k: pasa(v) for k, v in x.items()} if isinstance(x, dict) else [pasa(v) for v in x] if isinstance(x, list) else d.get(x, x) if isinstance(x, str) else x
    m = pasa(m)
    if isinstance(m.get("subtitulos"), dict):
        m["subtitulos"].pop("traduce", None)
    return m | {"idioma": "en"}


def montaje(estilo: str, idioma: str = "es") -> tuple[dict, dict]:
    """El montaje de la muestra de un estilo y sus animaciones a medida: es el primero que enseña su guía."""
    f = APP / "editor/estilos" / estilo / "guia.md"
    e = next((x for x in ejemplos(f.read_text("utf-8")) if x["clase"] == "montaje"), None) if f.exists() else None
    if not e:
        raise Fallo(dos(f"El estilo «{estilo}» no tiene un vídeo de ejemplo", f"The style “{estilo}” has no example video"))
    return (e["json"] if idioma == "es" else en_ingles(e["json"])), e["escenas"]


def crea(estilo: str) -> str:
    """Lo abre como un vídeo más del canal. Si ya estaba, devuelve el que hay."""
    titulo = dos(f"Ejemplo: {estilos.lee_estilo(estilo)['nombre']['es']}", f"Example: {estilos.lee_estilo(estilo)['nombre']['en']}")
    for x in carpetas():
        f = canal.ficha(x.name)
        if f["titulo"] == titulo and f.get("estado") != "descartado" and (x / "montaje.json").exists():
            return f["id"]
    m, escenas = montaje(estilo, dos("es", "en"))
    c = canal.nuevo(titulo, "clips", {"estilo": estilo, "formato": m.get("formato", "9:16"), "cuenta": dos("Un vídeo de muestra, para ver cómo está hecho y tocarlo", "A sample video, to see how it's made and play with it")})
    d, usa = carpeta(c), json.dumps(m)
    (d / "clips").mkdir(exist_ok=True)
    for f in BANCO.iterdir():
        if f.suffix != ".json" and re.search(rf'"{re.escape(f.name)}"', usa):
            shutil.copy(f, d / "clips" / f.name)
    for n, js in escenas.items():
        (d / "escenas").mkdir(exist_ok=True)
        (d / "escenas" / n).write_text(js, "utf-8")
    escribe(d / "montaje.json", {**m, "id": c, "titulo": titulo})
    if (f := APP / "editor/estilos" / estilo / "muestra.jpg").exists():
        sitio().obra(c).mkdir(parents=True, exist_ok=True)
        shutil.copy(f, sitio().obra(c) / "asoma.jpg")
    return c


__all__ = ["crea", "en_ingles", "montaje"]
