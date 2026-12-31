"""Lo que está mal escrito dentro de un montaje, todo de una vez: un campo que no existe, un nombre parecido, un número imposible.
Los fallos gordos ya los da `montar.compone`; esto caza los que antes se ignoraban en silencio o no salían hasta renderizar."""
from __future__ import annotations

import json
import re

from . import color, efectos
from .comun import APP, FORMATOS, Fallo, extension

CUANDO = {"en", "dura", "plano", "al_decir", "hasta_decir", "hasta_plano", "adelanta"}
DENTRO = {
    "subtitulos": {"modo", "y", "ancho", "tam", "palabras", "letras", "resaltar", "corrige", "traduce", "manual", "nombres"},
    "narracion": {"voz", "velocidad", "pausa", "archivo", "pronuncia"},
    "portada": {"en", "texto", "sobre", "sub", "detras", "pos", "tam", "alinea", "pieza"},
    "manual": CUANDO | {"texto", "quien", "y"},
    "partes": CUANDO | {"pasa"},
    "sonidos": CUANDO | {"sonido", "archivo", "vol", "de", "a"},
    "voces": CUANDO | {"archivo", "vol", "de", "a", "quien", "limpiar", "subtitulo"},
    "marco": {"tipo", "x", "y", "w", "h", "r", "giro", "panel", "sub", "mira", "acerca", "salta", "fondo", "tono"},
    "entra": {"tipo", "dura", "hacia", "desde", "partes", "sonido", "vol"},
    "abajo": {"clip", "de", "encuadre"},
    "look": {"lut", "fuerza", *color.EXTRAS},
}
OTROS = {"escala": "tam", "tamano": "tam", "tamaño": "tam", "size": "tam", "volumen": "vol", "volume": "vol", "inicio": "en", "duracion": "dura", "duración": "dura", "estilo": "modo", "posicion": "pos", "altura": "y"}  # como los llamaría cualquiera
HACIA = ("izq", "der", "arriba", "abajo", "dentro", "fuera")
PASA = ("suave", "media", "fuerte", "sube", "calla", "fin")


def repasa(m: dict, propias: str = "") -> list[str]:
    """`propias`: el código de las piezas hechas a medida, que no están en el catálogo."""
    from .montar import _parecido, valida
    from .musica import GENEROS
    mal: list[str] = []
    dice = lambda v: json.dumps(v, ensure_ascii=False)
    marcos = re.findall(r"^  (\w+): \(\{", (APP / "editor/capa/marcos.js").read_text("utf-8"), re.M)

    def claves(donde: str, d, que: str) -> None:
        hay = DENTRO[que] | set(getattr(extension(), "DENTRO", {}).get(que, ()))
        if isinstance(d, dict) and (sobra := sorted(k for k in d if k not in hay and k[0] != "_")):
            otro = OTROS.get(sobra[0])
            mal.append(f"{donde}: no conozco {', '.join(sobra)}.{f' ¿Querías «{otro}»?' if otro in hay else _parecido(sobra[0], hay)} Hay: {', '.join(sorted(hay))}")

    def uno(donde: str, v, hay) -> None:
        if isinstance(v, str) and v not in hay:
            mal.append(f"{donde}: no existe «{v}».{_parecido(v, hay)} Hay: {', '.join(hay)}")

    def num(donde: str, v, a: float, b: float) -> None:
        if v is not None and not all(isinstance(x, (int, float)) and not isinstance(x, bool) and a <= x <= b for x in (v if isinstance(v, list) else [v])):
            mal.append(f"{donde}: tiene que ser un número entre {a:g} y {b:g}, y pone {dice(v)}")

    def encuadre(donde: str, e) -> None:
        if not isinstance(e, dict):
            return
        num(f"{donde}, encuadre.zoom", e.get("zoom"), 0.1, 12)
        num(f"{donde}, encuadre.x", e.get("x"), -0.5, 1.5)
        num(f"{donde}, encuadre.y", e.get("y"), -0.5, 1.5)
        num(f"{donde}, encuadre.recorta", e.get("recorta"), 0, 0.6)
        if not isinstance(e.get("relieve"), bool):
            num(f"{donde}, encuadre.relieve", e.get("relieve"), 0, 1)
        uno(f"{donde}, encuadre.modo", e.get("modo"), ("llenar", "encajar"))
        s = e.get("sigue")
        if not (s in (None, False, True, "cara") or str(s).isdigit()):
            mal.append(f"{donde}, encuadre.sigue: es «cara», o el número de la persona contando desde la izquierda; no {dice(s)}")

    def aspecto(donde: str, v) -> None:
        claves(f"{donde}, look", v, "look")
        uno(f"{donde}, look", v if isinstance(v, str) else (v or {}).get("lut") if isinstance(v, dict) else None, color.LOOKS)

    def pieza(donde: str, e) -> None:
        if isinstance(e, dict):
            try:
                valida(e, donde, propias)
            except Fallo as f:
                mal.append(str(f))
            uno(f"{donde}, pos", e.get("pos"), ("arriba", "centro", "medio", "abajo"))
            uno(f"{donde}, alinea", e.get("alinea"), ("izq", "centro", "der"))
            uno(f"{donde}, tono", e.get("tono"), ("acento", "acento2", "papel", "oscuro"))
            if isinstance(e.get("sonido"), str):
                sonido(donde, e["sonido"])

    def sonido(donde: str, v: str) -> None:
        if v not in getattr(extension(), "EFECTOS", {}) and efectos.ALIAS.get(v, v) not in efectos.catalogo():
            mal.append(f"{donde}: no existe el sonido «{v}».{_parecido(v, [*efectos.ALIAS, *efectos.catalogo()])} Búscalo con: vc sonidos")

    for que in ("subtitulos", "narracion", "portada"):
        claves(que, m.get(que), que)
    if isinstance(s := m.get("subtitulos"), dict):
        for i, g in enumerate(s.get("manual") or [], 1):
            claves(f"subtitulos.manual {i}", g, "manual")
            if not (isinstance(g, dict) and g.get("texto")):
                mal.append(f"subtitulos.manual {i}: le falta el «texto»")
    if isinstance(mu := m.get("musica"), (dict, str)):
        uno("musica.genero", mu if isinstance(mu, str) else mu.get("genero"), GENEROS)
        for i, p in enumerate((mu.get("partes") if isinstance(mu, dict) else None) or [], 1):
            claves(f"musica.partes {i}", p, "partes")
            uno(f"musica.partes {i}, pasa", p.get("pasa"), PASA)
    if isinstance(n := m.get("narracion"), dict):
        num("narracion.velocidad", n.get("velocidad"), 0.5, 2)
        num("narracion.pausa", n.get("pausa"), 0, 5)
    for i, s in enumerate(m.get("sonidos") or [], 1):
        claves(f"Sonido {i}", s, "sonidos")
        num(f"Sonido {i}, vol", s.get("vol"), -60, 24)
        if s.get("sonido"):
            sonido(f"Sonido {i}", s["sonido"])
        elif not s.get("archivo"):
            mal.append(f"Sonido {i}: le falta «sonido» (uno del banco) o «archivo»")
    for i, v in enumerate(m.get("voces") or [], 1):
        claves(f"Voz {i}", v, "voces")
    for f in m.get("variantes") or []:
        uno("variantes", f, FORMATOS)
    aspecto("El vídeo", m.get("look"))
    for i, p in enumerate(m.get("planos") or [], 1):
        d = f"Plano {i}"
        encuadre(d, p.get("encuadre"))
        aspecto(d, p.get("look"))
        for que in ("marco", "entra", "abajo"):
            claves(f"{d}, {que}", p.get(que), que)
        marco = p.get("marco")
        uno(f"{d}, marco", marco if isinstance(marco, str) else (marco or {}).get("tipo") if isinstance(marco, (dict, type(None))) else None, marcos)
        if isinstance(p.get("entra"), dict):
            uno(f"{d}, entra.hacia", p["entra"].get("hacia"), HACIA)
        if isinstance(p.get("abajo"), dict):
            encuadre(f"{d}, abajo", p["abajo"].get("encuadre"))
        if not isinstance(p.get("audio"), (bool, type(None))):
            num(f"{d}, audio", p["audio"], -80, 24)
        num(f"{d}, pulsos", p.get("pulsos"), 0.25, 64)
        if not isinstance(p.get("velocidad"), list):
            num(f"{d}, velocidad", p.get("velocidad"), 0.05, 60)
        pieza(f"{d}, escena", p.get("escena"))
        for j, e in enumerate(p.get("piezas") or [], 1):
            pieza(f"{d}, pieza {j}", e)
    for j, e in enumerate(m.get("elementos") or [], 1):
        pieza(f"Pieza {j}", e)
    return mal
