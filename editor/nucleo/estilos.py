"""Los estilos: cómo se ve, se mueve y suena un vídeo entero. Cada uno es una carpeta en editor/estilos/ (o en la del canal)."""
from __future__ import annotations

import re
from pathlib import Path

from .comun import APP, Fallo, lee, sitio, url


def carpetas() -> dict[str, Path]:
    """id → carpeta. Los del canal mandan sobre los del programa."""
    salen = {}
    for base in (APP / "editor/estilos", sitio().extension / "estilos" if sitio().extension else None, sitio().raiz / "estilos"):
        if base and base.exists():
            salen |= {d.name: d for d in sorted(base.iterdir()) if (d / "estilo.json").exists()}
    return salen


def lee_estilo(id_: str) -> dict:
    d = carpetas().get(id_)
    if not d:
        raise Fallo(f"No existe el estilo «{id_}». Hay: {', '.join(carpetas())}")
    e = lee(d / "estilo.json")
    if de := e.get("parte_de"):  # un estilo propio puede ser otro con cuatro cambios
        padre = lee_estilo(de)
        e = {**padre, **e, **{k: {**padre.get(k, {}), **e.get(k, {})} for k in ("mov", "subtitulos", "transicion", "efectos", "musica", "ritmo", "fuentes", "vars", "paletas")}, "carpetas": [*padre["carpetas"], d]}
    else:
        e["carpetas"] = [d]
    return e | {"id": id_}


def todos() -> list[dict]:
    return [lee_estilo(k) for k in carpetas()]


def rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        raise Fallo(f"«{c}» no es un color: se escriben como #FF5A36")
    return tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))


def luz(c: str) -> float:
    v = [(x / 255 / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4) for x in rgb(c)]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a: str, b: str) -> float:
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def mezcla(a: str, b: str, k: float) -> str:
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(rgb(a), rgb(b)))


def legible(c: str, fondo: str, minimo: float = 3.0) -> str:
    """El mismo color, aclarado u oscurecido lo justo para que se lea sobre `fondo`."""
    hacia = "#ffffff" if luz(fondo) < 0.35 else "#000000"
    for i in range(0, 20):
        x = mezcla(c, hacia, i / 20)
        if contraste(x, fondo) >= minimo:
            return x
    return hacia


def _vivo(v: dict) -> bool:
    """El fondo del estilo es un color fuerte (naranja, azul eléctrico…), no papel ni negro."""
    return max(rgb(v["fondo"])) - min(rgb(v["fondo"])) > 90


def _en_tono(v: dict, fondo: str, tinta: str, orden: tuple) -> tuple[str, str]:
    """Los dos acentos de la paleta que se leen sobre ese fondo y no se confunden con la letra. Si ninguno llega, el que más se acerque, retocado."""
    vale = [v[k] for k in orden if contraste(v[k], tinta) >= 1.5] or [v[orden[0]]]
    if _vivo(v):  # un fondo de color fuerte también es un acento
        vale.append(v["fondo"])
    uno = next((c for c in vale if contraste(c, fondo) >= 2.9), None) or legible(max(vale, key=lambda c: contraste(c, fondo)), fondo, 3.2)
    return uno, next((c for c in vale if c != uno and contraste(c, fondo) >= 2.2 and contraste(c, uno) >= 1.15), uno)


def resuelve(cfg, marca: dict | None = None) -> dict:
    """De `"estilo": "impacto"` o `{"id": "impacto", "paleta": "acido", "acento": "#…"}` a todo lo que pintan la página y la mezcla."""
    cfg = {"id": cfg} if isinstance(cfg, str) else dict(cfg or {})
    e, marca = lee_estilo(cfg.pop("id", None) or marca_estilo(marca) or next(iter(carpetas()))), marca or {}
    pal = e.get("paletas", {})
    nombre = cfg.pop("paleta", None) or next(iter(pal), None)
    if nombre and nombre not in pal:
        raise Fallo(f"El estilo {e['id']} no tiene la paleta «{nombre}». Hay: {', '.join(pal)}")
    v = {"fondo": "#0b0b0d", "tinta": "#ffffff", "acento": "#ffd21f", "acento2": "#ff4d2e", "papel": "#f3efe6", **pal.get(nombre, {})}
    usa = cfg.pop("color_marca", e.get("color_marca", False))
    if usa and marca.get("color"):
        v["acento"] = marca["color"]
        if marca.get("color2"):
            v["acento2"] = marca["color2"]
    siempre = cfg.pop("siempre", True)
    for k in [k for k in cfg if k in v]:
        rgb(cfg[k])
        v[k] = cfg.pop(k)
    if v["acento"] != pal.get(nombre, {}).get("acento"):
        v["acento"] = legible(v["acento"], v["fondo"], 2.6)
    v["sobre"] = max(("#ffffff", v.get("negro", "#0b0b0d")), key=lambda c: contraste(c, v["acento"]))
    v["sobre2"] = max(("#ffffff", v.get("negro", "#0b0b0d")), key=lambda c: contraste(c, v["acento2"]))
    v["tenue"] = mezcla(v["fondo"], v["tinta"], 0.62)
    v["raya"] = mezcla(v["fondo"], v["tinta"], 0.18)
    v |= {f"c-{k}": v[k] for k in ("fondo", "tinta", "acento", "acento2", "papel", "sobre", "sobre2")} | {"c-negro": v.get("negro", "#0b0b0d")}  # los de verdad: una escena puede cambiar los otros con su tono
    suyos = {**e.get("vars", {}), **cfg.get("vars", {})}
    for k, fondo, tinta, orden in (("papel", v["c-papel"], v["c-negro"], ("acento2", "acento")), ("oscuro", v["c-negro"], v["c-papel"], ("acento", "acento2"))):  # y con cada tono, acentos que se lean
        uno, dos_ = _en_tono(v, fondo, tinta, orden)
        v[f"c-acento-{k}"], v[f"c-acento2-{k}"] = suyos.get(f"c-acento-{k}") or uno, dos_
        v[f"c-sobre-{k}"] = max(("#ffffff", v["c-negro"]), key=lambda c, a=v[f"c-acento-{k}"]: contraste(c, a))
    letras = {**e.get("fuentes", {}), **{k: cfg.pop(k) for k in list(cfg) if k in ("titulo", "texto", "mono", "mano")}}
    variables = {f"--{k}": x for k, x in v.items()} | {f"--{k}": f"'{x}'" for k, x in letras.items()} | {f"--{k}": str(x) for k, x in {**e.get("vars", {}), **cfg.pop("vars", {})}.items()}
    if cfg:
        raise Fallo(f"estilo: no conozco {', '.join(cfg)}")
    return {"id": e["id"], "clase": f"paleta-{nombre or 'unica'} {'claro' if luz(v['tinta']) < luz(v['fondo']) else 'oscuro'}{' vivo' if _vivo(v) else ''}", "vars": variables, "colores": v, "mov": e.get("mov", {}),
            "hojas": [url(d / "estilo.css") for d in e["carpetas"] if (d / "estilo.css").exists()], "modulos": [url(d / "piezas.js") for d in e["carpetas"] if (d / "piezas.js").exists()],
            "archivos": [d / x for d in e["carpetas"] for x in ("estilo.css", "piezas.js", "estilo.json") if (d / x).exists()],
            **{k: e.get(k, {}) for k in ("subtitulos", "transicion", "efectos", "musica", "ritmo", "portada", "fotos")}, "siempre": (siempre if isinstance(siempre, list) else e.get("siempre", [])) if siempre else [], "voz": (marca or {}).get("voz") or e.get("voz"), "look": e.get("look", "natural"), "grano": e.get("grano", 0)}


def marca_estilo(marca: dict | None) -> str | None:
    return (marca or {}).get("estilo") if (marca or {}).get("estilo") in carpetas() else None
