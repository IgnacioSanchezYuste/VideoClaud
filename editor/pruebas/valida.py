"""Comprueba que todo lo que nombran los estilos existe: sonidos, música, voz, transiciones y fondos. Sin salida = todo bien."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import efectos, estilos, montar, musica, voz  # noqa: E402
from nucleo.comun import APP, lee  # noqa: E402


def fallos() -> list[str]:
    sale, hay = [], {*efectos.catalogo(), *efectos.ALIAS}
    piezas = lee(APP / "editor/capa/piezas/catalogo.json")
    for donde, mapa in (("ALIAS", {k: [v] for k, v in efectos.ALIAS.items()}), ("TRANSICION", efectos.TRANSICION), ("PIEZA", efectos.PIEZA)):
        sale += [f"efectos.{donde}: {k} → «{v[0]}» no existe" for k, v in mapa.items() if v[0] not in hay]
    en = lee(APP / "editor/capa/piezas/ayudas.en.json")  # lo que se lee al pasar por encima de un campo, en inglés
    campos = [t for k, x in piezas.items() if k[0] != "_" for t in x["campos"].values()] + list(piezas["_comunes"].values())
    sale += [f"catálogo: sin traducir al inglés, «{a}» (va en ayudas.en.json)" for a in dict.fromkeys(t.partition(" ")[2] for t in campos) if a and not en.get(a)]
    for d in sorted((APP / "editor/estilos").iterdir()):
        e = lee(d / "estilo.json")
        if not e:
            continue
        sale += [f"{d.name}: sonido «{v[0]}» ({k}) no existe" for k, v in e.get("efectos", {}).items() if v[0] not in hay]
        sale += [f"{d.name}: la pieza «{k}» de efectos no existe" for k in e.get("efectos", {}) if k not in piezas and k not in montar.TRANSICIONES]
        sale += [f"{d.name}: transición «{v}» ({k}) no existe" for k, v in e.get("transicion", {}).items() if v not in montar.TRANSICIONES and v != "corte"]
        if (g := e.get("musica", {}).get("genero")) not in musica.GENEROS:
            sale.append(f"{d.name}: música «{g}» no existe")
        if e.get("voz") not in voz.VOCES:
            sale.append(f"{d.name}: voz «{e.get('voz')}» no existe")
        for p in e.get("paletas", {}) or [None]:
            estilos.resuelve({"id": d.name, **({"paleta": p} if p else {})}, {})
    return sale


if __name__ == "__main__":
    f = fallos()
    print("\n".join(f))
    sys.exit(bool(f))
