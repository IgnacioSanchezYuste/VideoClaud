"""Comprueba que todo lo que nombran los estilos existe (sonidos, música, voz, transiciones, fondos), que el código vale para
Python 3.10, el más viejo con el que se instala, que un plano sin subtítulos no los lleva y que las piezas acaban en los cortes.
Sin salida = todo bien."""
import io
import sys
import token
import tokenize
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import efectos, estilos, montar, musica, toques, voz  # noqa: E402
from nucleo.comun import APP, lee  # noqa: E402


def de_python_nuevo() -> list[str]:
    """Las f-strings con otras comillas iguales dentro, que hasta Python 3.12 no se podían escribir. Solo lo ve un Python nuevo."""
    sale = []
    for p in sorted((APP / "editor").rglob("*.py")) if hasattr(token, "FSTRING_START") else []:
        dentro: list[str] = []
        for t in tokenize.generate_tokens(io.StringIO(p.read_text("utf-8")).readline):
            q = t.string.lstrip("rRbBfFuU")
            q = q[:3] if q[:3] in ('"""', "'''") else q[:1]
            if t.type in (token.STRING, token.FSTRING_START) and (q in dentro or (dentro and "\\" in t.string)):
                sale.append(f"{p.relative_to(APP)}:{t.start[0]}: esa f-string no vale en Python 3.10")
            if t.type == token.FSTRING_START:
                dentro.append(q)
            elif t.type == token.FSTRING_END:
                dentro.pop()
    return sale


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


def callado() -> list[str]:
    """Lo que se narra en un plano con «subtitulos: false» se oye y no se lee, aunque la frase siga en el siguiente."""
    planos = [{"n": 1, "en": 0, "fin": 2, "subtitulos": False}, {"n": 2, "en": 2, "fin": 4}]
    palabras = [{"t": t, "en": 1 + i, "fin": 1.8 + i} for i, t in enumerate(("uno", "dos", "tres", "cuatro"))]
    m = {"_narracion": [{"plano": 0, "dentro": 0, "de": 1, "a": 5, "palabras": palabras}]}
    voces = voz.coloca(m, planos)
    ws = montar.dicho([], voces, [])
    lee_ = " ".join(w["t"] for g in montar.subtitulos(m, planos, ws, voces, [], estilos.resuelve({"id": "atlas"}, {})) for w in g["palabras"])
    return [] if len(ws) == 4 and lee_ == "tres cuatro" else [f"subtítulos: con «false» en el primer plano se lee «{lee_}» y debía leerse «tres cuatro»"]


def cortes() -> list[str]:
    """Una pieza no se va dos décimas antes de un corte (se ve un hueco), y la que sigue hasta otro plano lo sigue haciendo al partir, quitar o mover planos."""
    planos = [{"n": i + 1, "en": x, "fin": y} for i, (x, y) in enumerate([(0, 2), (2, 4), (4, 4.2), (4.2, 4.4), (4.4, 7)])]
    casos = [({"en": 0.5, "dura": 3.3}, 4), ({"en": 0.5, "dura": 3.6}, 4), ({"en": 0.5, "dura": 3.7}, 4.2), ({"en": 0.5, "dura": 3.0}, 3.5), ({"plano": 1, "hasta_plano": 2}, 4), ({"plano": 1, "en": 0.5, "hasta_plano": 5}, 7), ({"plano": 5, "hasta_plano": 1}, 7)]
    mal = [f"situa: {e} acaba en {fin:g} y debía acabar en {bien}" for e, bien, fin in ((e, bien, (lambda r: r["en"] + r["dura"])(montar.situa(e, planos, 7))) for e, bien in casos) if abs(fin - bien) > 1e-3]
    # Los subtítulos, igual: entran y salen con el corte si les cae cerca, sin comerse la última palabra
    for (en, fin, ultima), bien in (((1, 2.1, 1.7), (1, 2)), ((1, 1.85, 1.5), (1, 2)), ((2.15, 3, 2.6), (2, 3)), ((1.93, 3, 2.6), (2, 3)), ((1, 2.2, 1.97), (1, 2.2)), ((1, 2.4, 1.7), (1, 2.4)), ((3, 4.35, 3.6), (3, 4.4))):
        g = {"en": en, "fin": fin, "palabras": [{"en": en}, {"en": ultima}]}
        montar._a_los_cortes([g], [p["en"] for p in planos[1:]])
        if (g["en"], g["fin"]) != bien:
            mal.append(f"subtítulos: de {en} a {fin} queda de {g['en']} a {g['fin']} y debía quedar de {bien[0]} a {bien[1]}")
    parte, quita, lleva = (lambda n, en: (n, en) if n < 2 or (n == 2 and en < 1) else (n + 1, en)), (lambda n, en: None if n == 2 else (n - (n > 2), en)), (lambda n, en: ({1: 2, 2: 3, 3: 1}[n], en))
    for que, f, bien in (("partir", parte, 3), ("quitar", quita, 1), ("mover", lleva, 3)):
        m = {"planos": [{}, {}, {}], "elementos": [{"tipo": "titular", "plano": 1, "hasta_plano": 2}]}
        toques._cuelgan(m, f, lambda en: en)
        if m["elementos"][0]["hasta_plano"] != bien:
            mal.append(f"toques: al {que} un plano, hasta_plano queda en {m['elementos'][0]['hasta_plano']} y debía quedar en {bien}")
    return mal


if __name__ == "__main__":
    f = fallos() + de_python_nuevo() + callado() + cortes()
    print("\n".join(f))
    sys.exit(bool(f))
