"""El control de calidad: lo que miraría un editor con oficio antes de entregar. Mide de verdad, sobre el vídeo ya hecho."""
from __future__ import annotations

import difflib
import re
from pathlib import Path

import numpy as np

from . import canal, claridad, espectador, estilos, habla, medios, montar, sonido
from .comun import FORMATOS, Fallo, abrevia, carpeta, codigo_de, corre, di, dos, escribe, lee, nombra, sello, sitio
from .montar import PARTEN, dudosas
from .vistas import hoja_revision

RAPIDAS = {"rotulo", "marca_agua", "barra", "fondo", "flecha", "foco", "icono", "pegatina", "logo", "marca", "confeti", "estallido"}


def textos(m: dict, linea: dict) -> str:
    """Todo lo que se lee o se dice, para buscar lo que no puede salir."""
    t = []

    def saca(x, clave=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("motivo", "notas", "clip", "imagen", "archivo", "tipo"):
                    saca(v, k)
        elif isinstance(x, list):
            for v in x:
                saca(v, clave)
        elif isinstance(x, str) and clave in ("texto", "dice", "puntos", "cta", "sobre", "sub", "titulo", "pie", "t", "detalle", "narra", "mensajes", "nombre"):
            t.append(x)
    saca(m)
    p = linea.get("publicacion") or {}
    saca({"texto": [str(v) for v in p.values()]})
    return "\n".join([*t, " ".join(w["t"] for w in linea.get("dicho", []))])


def curva(l: dict) -> list[float]:
    """Cuánto hay que mirar en cada medio segundo: cortes, transiciones, piezas y palabras. Ni parado mucho rato ni siempre arriba."""
    n = max(1, int(np.ceil(l["total"] * 2)))
    y = np.zeros(n)
    pon = lambda t, v: y.__setitem__(min(n - 1, max(0, int(t * 2))), y[min(n - 1, max(0, int(t * 2)))] + v)
    for p in l["planos"]:
        pon(p["en"], 1.4 if p.get("entra") else 1.0)
        for g in (p.get("encuadre") or {}).get("golpes", []):
            pon(p["en"] + g, 0.7)
    for e in l["elementos"]:
        if e.get("capa", 0) >= 0 and e.get("o") is not None:
            pon(e["en"], 0.5 if e["tipo"] in RAPIDAS else 1.0)
            if isinstance(e.get("puntos"), list):
                for k in range(1, len(e["puntos"])):
                    pon(e["en"] + k * e.get("paso", 0.8), 0.5)
    for w in l.get("dicho", []):
        pon(w["en"], 0.09)
    # Lo que pasa engancha un rato y se va gastando
    v, sale = 0.0, []
    for k in y:
        v = v * 0.66 + k
        sale.append(round(float(min(1, v / 2.4)), 3))
    return sale


def _al_oido(t: str) -> str:
    """Más como suena que como se escribe, para no dar por mal entendida una palabra que solo cambia de letras."""
    return re.sub(r"(.)\1+", r"\1", t.replace("qu", "c").replace("h", "").translate(str.maketrans("vzkqyw", "bscciu")))


ORDEN = {"first": "one", "second": "two", "third": "three", "fifth": "five", "eighth": "eight", "ninth": "nine", "twelfth": "twelve", "primero": "uno", "primer": "uno", "primera": "uno"}


def _sin_orden(t: str) -> str:
    """«March first» y «March 1» son lo mismo: el orden, como el número."""
    return ORDEN.get(t) or re.sub(r"(?<=[a-z]{2})th$", "", re.sub(r"(?<=[a-z]{2})ieth$", "y", t))


def _oido(v: Path, l: dict, idioma: str = "es") -> tuple[float | None, list[dict]]:
    """Cuánto de lo que se dice se entiende en la mezcla final, con música y efectos (de 0 a 1), y las palabras que no: {t, dicho, oido}."""
    from . import texto, voz
    limpio = lambda s: s.strip(".,;:!?¡¿…«»\"' ")

    def suelta(ws: list[dict]) -> list[tuple[str, dict]]:  # las cifras, en letras: «212» y «doscientos doce» son lo mismo
        return [(_sin_orden(p), w) for w in ws for p in map(habla.llana, voz.dilo(w.get("suena", w["t"]), idioma).split()) if p]

    dichas = l.get("dicho", [])
    raras = any(w.get("raro") for w in dichas)  # las que no son de ningún idioma no cuentan
    a = suelta([w for w in dichas if not w.get("raro")])
    if len(a) < 6:
        return None, []
    x, dic = medios.sonido(v, sr=texto.SR, canales=1)[:, 0], texto.diccionario()
    with texto._cerrojo:
        oye = texto._palabras(x, idioma)  # con su idioma: si no, de un acento marcado puede oír inglés
    b = suelta([dict(w, t=dic.get(limpio(w["t"]).lower(), w["t"])) for w in oye])
    igual, mal = 0, []
    for que, i, j, m, n in difflib.SequenceMatcher(None, [p for p, _ in a], [p for p, _ in b], autojunk=False).get_opcodes():
        s, o = "".join(p for p, _ in a[i:j]), "".join(p for p, _ in b[m:n])
        if que == "equal":
            igual += len(s)
            continue
        igual += sum(k.size for k in difflib.SequenceMatcher(None, s, o, autojunk=False).get_matching_blocks())
        s, o = _al_oido(s), _al_oido(o)
        if len(s) > 3 and difflib.SequenceMatcher(None, s, o, autojunk=False).ratio() < 0.6:
            junta = lambda ps: limpio(" ".join(w["t"] for w in {id(w): w for _, w in ps}.values()))
            mal.append({"t": round(a[i][1]["en"], 2), "dicho": junta(a[i:j]), "oido": junta(b[m:n])})
    A, B = (sum(len(p) for p, _ in y) for y in (a, b))
    return (igual / A if raras else 2 * igual / max(1, A + B)), mal


def revisa(video: str, rapido: bool = False, fuera: bool | None = None, avance=lambda x, que: None) -> dict:
    """{ok, mal: [{t, que}], ojo: [{t, que}], curva, hojas, lufs, pico, dura, nota, fuera}. `mal` no se entrega; `ojo` hay que mirarlo.
    `fuera`: que lo mire además alguien que no sabe nada del vídeo. Sin decirlo, cuando edita una IA."""
    codigo = codigo_de(video)
    obra = sitio().obra(codigo)
    v, m = obra / f"{codigo}{'_rapido' if rapido else ''}.mp4", lee(carpeta(codigo) / "montaje.json")
    if not v.exists() and not rapido:  # si solo está el rápido, se revisa ese
        rapido, v = True, obra / f"{codigo}_rapido.mp4"
    if not v.exists() or not (obra / "linea.json").exists():
        raise Fallo(dos(f"Primero hay que hacer el vídeo: vc montar {codigo}", f"Render the video first: vc montar {codigo}"))
    if not montar.fresco(codigo, rapido):  # revisar uno viejo solo confunde
        di(dos("Algo ha cambiado desde la última vez: primero hago el vídeo.", "Something has changed since last time: rendering the video first."))
        montar.monta(codigo, rapido, avance=avance)
    l = lee(obra / "linea.json")
    l["publicacion"] = lee(carpeta(codigo) / "publicacion.json", {})
    d, mal, ojo = medios.datos(v), [], []
    total, planos, est = l["total"], l["planos"], estilos.resuelve(m.get("estilo"), lee(sitio().raiz / "marca.json", {}))
    F, ritmo = FORMATOS[l.get("formato", "9:16")], est["ritmo"] or {}
    limpio = lambda s: re.sub(r"\s+", " ", s.replace("*", ""))
    # En los dos idiomas: el de la app se puede cambiar después
    no = lambda es, en, t=None, **k: mal.append({"que": limpio(dos(es, en)), "es": limpio(es), "en": limpio(en), "t": t, **k})
    quizas = lambda es, en, t=None, **k: ojo.append({"que": limpio(dos(es, en)), "es": limpio(es), "en": limpio(en), "t": t, **k})

    # ---- El archivo
    if abs(d["dura"] - total) > 0.12:
        no(f"dura {d['dura']} s y debería durar {total:.2f}", f"it lasts {d['dura']} s and should last {total:.2f}")
    if not rapido and (d["ancho"], d["alto"], round(d["fps"])) != (F["ancho"], F["alto"], 30):
        no(f"formato {d['ancho']}×{d['alto']} a {d['fps']} fps", f"format {d['ancho']}×{d['alto']} at {d['fps']} fps")
    pide = (canal.ficha(codigo)["encargo"].get("duracion") if (carpeta(codigo) / "video.json").exists() else None) or m.get("objetivo_s")
    if pide and total > float(pide) * 1.25:
        quizas(f"dura {total:.0f} s y se pidieron unos {pide:g} s: ¿qué sobra?", f"it lasts {total:.0f} s and about {pide:g} s were asked for: what can go?")

    # ---- El sonido
    n = sonido.mide(v)
    lufs, pico = float(n["input_i"]), float(n["input_tp"])
    if lufs < -50:
        quizas("no tiene sonido", "it has no sound")
    elif not -16 <= lufs <= -12.5:
        solo_efectos = not l.get("dicho") and m.get("musica") is False  # cuatro golpes sueltos nunca llegan
        (quizas if solo_efectos else no)(f"volumen {lufs:.1f} LUFS (tiene que rondar −14)", f"loudness {lufs:.1f} LUFS (should be around −14)")
    if pico > -0.5:
        no(f"pico de {pico:.1f} dB: puede saturar", f"peak at {pico:.1f} dB: it may clip")
    entiende, confuso = (None, []) if rapido else _oido(v, l, m.get("idioma") or canal.perfil().get("idioma", "es"))
    if entiende is not None and entiende < 0.82:
        no(f"solo se entiende el {entiende * 100:.0f} % de lo que se dice: baja la música o limpia la voz", f"only {entiende * 100:.0f}% of the speech is clear: lower the music or clean the voice")
    for x in sorted(confuso, key=lambda x: -len(x["dicho"]))[:4]:
        quizas(f"«{x['dicho']}» no se entiende" + (f": suena a «{x['oido']}»" if x["oido"] else ""), f"“{x['dicho']}” isn't clear" + (f": it sounds like “{x['oido']}”" if x["oido"] else ""), x["t"])

    # ---- La imagen
    s = corre(["ffmpeg", "-hide_banner", "-i", v, "-vf", "scale=270:-2,blackdetect=d=0.15:pix_th=0.03:pic_th=0.995,freezedetect=n=-62dB:d=1.6", "-an", "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", s):
        no(f"pantalla en negro de {float(a):.2f} a {float(b):.2f} s", f"black screen from {float(a):.2f} to {float(b):.2f} s", float(a))
    for a in re.findall(r"freeze_start: ([\d.]+)", s):
        quizas(f"la imagen se queda parada desde {float(a):.1f} s", f"the picture freezes from {float(a):.1f} s", float(a))
    luces = np.frombuffer(corre(["ffmpeg", "-v", "error", "-t", "0.5", "-i", v, "-vf", "fps=6,scale=36:64,format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8)
    if luces.size and luces[:2304].mean() < 14:
        quizas("la primera imagen es casi negra: es la que se ve al pasar con el dedo", "the first frame is nearly black: it's what people see while scrolling", 0)

    # ---- El principio y el final
    salen = [e for e in l["elementos"] if e.get("capa", 0) >= 0 and e.get("o") is not None]
    escena0 = planos[0].get("clase") == "escena"
    if not escena0 and not any(e["en"] <= 0.35 and any(isinstance(e.get(k), str) for k in ("texto", "dice", "hasta", "titulo", "numero")) for e in salen) and not any(g["en"] <= 0.5 for g in l["subtitulos"]):
        no("en el primer segundo no hay texto: quien mira sin sonido no sabe de qué va", "there is no text in the first second: people watching muted can't tell what it's about", 0)
    tope = ritmo.get("plano_max", 3.5)
    if planos[0]["fin"] > max(3.0, tope * 1.1) and not any(0.3 < e["en"] < 2.5 for e in salen):
        quizas(f"el primer plano dura {planos[0]['fin']:.1f} s sin que pase nada más: ¿ya se sabe de qué va? Si no, empieza por la frase que lo dice", f"the first shot lasts {planos[0]['fin']:.1f} s with nothing else happening: is it clear by then what this is about? If not, start with the line that says it", 0)
    if l.get("dicho") and total - l["dicho"][-1]["fin"] < 0.12:
        quizas("acaba encima de la última palabra: deja un respiro", "it ends on top of the last word: leave some air", total - 0.5)

    # ---- Que se entienda y no maree
    claridad.mira(l, quizas, no)

    # ---- El ritmo
    cambios = sorted({0.0, total, *(p["en"] for p in planos), *(e["en"] for e in salen), *(p["en"] + g for p in planos for g in (p.get("encuadre") or {}).get("golpes", []))})
    limite = max(5.5, ritmo.get("algo_cada", 3) * 2.4)
    for a, b in zip(cambios, cambios[1:]):
        if b - a > limite:
            quizas(f"de {a:.1f} a {b:.1f} s la pantalla no cambia: si lo que se dice no lo sostiene solo, acórtalo o enseña eso de lo que se habla. No lo tapes con un zoom", f"the screen doesn't change from {a:.1f} to {b:.1f} s: if the words can't carry it, shorten them or show what they're about. Don't hide it with a zoom", a)
    ws = l.get("dicho", [])
    for a, b in zip(ws, ws[1:]):
        dibujo = any(p.get("clase") == "escena" and p["en"] <= a["fin"] + 0.2 and p["fin"] > a["fin"] + 1 for p in planos)  # una escena dibujada sigue contando
        if b["en"] - a["fin"] > (2.4 if dibujo else 1.3) and not any(a["fin"] - 0.2 < e["en"] < b["en"] for e in [*salen, *(g for g in l["subtitulos"] if b["en"] - g["en"] > 0.4)]):
            quizas(f"hueco de {b['en'] - a['fin']:.1f} s sin que nadie hable ni salga nada", f"{b['en'] - a['fin']:.1f} s gap with no speech and nothing on screen", a["fin"])
    encuadre = lambda p: p.get("encuadre") or {}
    for a, b in zip(planos, planos[1:]):
        if a.get("ruta") and a.get("ruta") == b.get("ruta") and a.get("clase") == b.get("clase") == "toma" and not b.get("entra") and not a.get("tapa"):
            salta = b.get("de", 0) - a.get("a", 0)
            za, zb = (x[i] if isinstance(x, list) else x for x, i in ((encuadre(a).get("zoom", 1), -1), (encuadre(b).get("zoom", 1), 0)))
            if 0.05 < abs(salta) < 6 and abs(za - zb) < 0.07 and a.get("marco") == b.get("marco") and (a.get("caras") or b.get("caras")) and not (encuadre(a).get("sigue") and encuadre(b).get("sigue")):
                quizas(f"en {b['en']:.1f} s la cabeza pega un salto: pon `\"sigue\": \"cara\"` en los dos trozos o tápalo con algo de lo que se habla", f"the head jumps at {b['en']:.1f} s: use `\"sigue\": \"cara\"` in both pieces or cover it with something they're talking about", b["en"])
    vistos: dict = {}
    for p in planos:
        if p.get("clip") and p.get("clase") == "toma":
            for q in vistos.setdefault(p["ruta"], []):
                if min(p["a"], q["a"]) - max(p["de"], q["de"]) > 0.5 and p["n"] - q["n"] > 1:
                    quizas(f"el plano {p['n']} repite imágenes del {q['n']}", f"shot {p['n']} repeats footage from shot {q['n']}", p["en"])
                    break
            vistos[p["ruta"]].append(p)

    # ---- Los textos
    if raras := dudosas(m, l.get("dicho", [])):
        lista = [f"«{w['t'].strip('.,;:!?¡¿')}» ({w['en']:.1f} s)" for w in raras[:8]]
        quizas(f"hay palabras que no se oyen claras: {', '.join(lista)}. Mira por el sentido si los subtítulos las escriben bien (`subtitulos.corrige`; igual, si ya están bien)",
               f"some words aren't clear: {', '.join(lista)}. Check that the subtitles spell them right (`subtitulos.corrige`; the same word if it's already right)", raras[0]["en"])
    for g in l["subtitulos"]:
        letras = sum(len(w["t"]) for w in g["palabras"])
        if g["fin"] - g["en"] < 0.18 or letras / max(0.01, g["fin"] - g["en"]) > 34:
            quizas(f"subtítulo muy rápido: «{' '.join(w['t'] for w in g['palabras'])}»", f"subtitle too fast: “{' '.join(w['t'] for w in g['palabras'])}”", g["en"])
    for que, caja in l["fuera"].items():
        no(f"{que} cae donde las redes ponen sus botones", f"{que} falls where the apps put their buttons", caja=caja)
    for que, t in l.get("avisos", {}).items():
        ingles = re.sub(r"^la persona tapa (.+) y no se lee$", r"the person hides \1 and it can't be read", que)
        ingles = re.sub(r"^el producto sale cortado en el plano (\d+):.*", r"the product is cut off in shot \1: lower its `zoom`, or use `puntos` to point at what you want to show up close", ingles)
        quizas(que, ingles.replace("tapa la cara", "covers the face").replace("se monta con los subtítulos", "overlaps the subtitles").replace("se pisan", "overlap").replace("no deja sitio a los subtítulos y mientras sale no se ven", "leaves no room for the subtitles, so they're hidden while it's up"), t)
    for e in salen:
        t = " ".join(str(e.get(k) or "") for k in ("sobre", "texto", "sub", "titulo")).strip()
        if t and e["tipo"] != "documento" and len(t) / max(0.1, e["dura"]) > 26:
            quizas(f"no da tiempo a leer «{abrevia(t, 44)}» en {e['dura']:.1f} s", f"no time to read “{abrevia(t, 44)}” in {e['dura']:.1f} s", e["en"])
    tipos = [t for _, t in sorted([(e["en"], e["tipo"]) for e in salen if e["tipo"] not in RAPIDAS] + [(p["en"], (p.get("escena") or {}).get("tipo") or "escena") for p in planos if p.get("clase") == "escena"])]
    seguidas = max((len(x[0]) for x in re.finditer(r"(\S+ )\1{2,}", " ".join(tipos) + " ")), default=0)
    if len(tipos) >= 5 and max(tipos.count(x) for x in set(tipos)) / len(tipos) > 0.62 or seguidas and len(tipos) >= 4:
        q = max(set(tipos), key=tipos.count)
        quizas(f"casi todo son piezas «{q}»: varía, que parece una plantilla", f"almost every graphic is a “{q}”: mix it up, it looks like a template")
    for a, b in zip(planos, planos[1:]):
        if (b.get("entra") or {}).get("tipo") in PARTEN and a.get("caras") and b.get("caras"):
            quizas(f"«{b['entra']['tipo']}» parte la cara de los dos planos: ahí se entiende mejor un corte o un fundido", f"“{b['entra']['tipo']}” slices the faces in both shots: a cut or a fade reads better there", b["en"])
    entradas = [p["entra"]["tipo"] for p in planos if p.get("entra")]
    if len(planos) > 7 and len(entradas) > len(planos) * 0.6:
        quizas(f"{len(entradas)} transiciones en {len(planos)} planos: las buenas se notan cuando son pocas", f"{len(entradas)} transitions in {len(planos)} shots: good ones stand out when there are few")
    t = textos(m, l)
    for x in re.split(r"[\n,;]+", canal.perfil()["nunca"]):
        x = x.strip()
        if 3 <= len(x) <= 40 and re.search(rf"\b{re.escape(x)}\b", t, re.I):
            no(f"sale «{x}» y dijiste que no puede salir nunca", f"“{x}” appears and you said it can never appear")
    # Lo que es de otros hay que decirlo
    cred = lee(carpeta(codigo) / "clips/creditos.json", {})
    usados = {Path(p["ruta"]).name for p in planos if p.get("ruta")} | {x for x in cred if x in str(m)}
    if faltan := [x["autor"] for k, x in cred.items() if k in usados and x.get("obliga") and x["autor"] and x["autor"].lower() not in t.lower()]:
        quizas(f"hay que citar a {', '.join(faltan[:4])} en el texto de la publicación", f"{', '.join(faltan[:4])} must be credited in the post text")

    tiempos = [(k / 2, "") for k in range(0, 6) if k / 2 < total]
    for p in planos[1:]:
        tiempos += [(max(0, p["en"] - 0.05), "antes"), (p["en"] + 0.05, f"corte {p['n']}")]
    medios_ = [((p["en"] + p["fin"]) / 2, f"plano {p['n']}") for p in planos]
    hojas = [hoja_revision(v, tiempos[:40], obra / "revision_cortes.png"), hoja_revision(v, [*medios_, (total - 0.1, "final")][:40], obra / "revision_planos.png")]
    c = curva(l)
    unicos = lambda xs: list({x["que"]: x for x in xs}.values())
    if isinstance(m.get("subtitulos"), dict) and m["subtitulos"].get("traduce"):
        for f in habla.traducido(l.get("dicho", []), m["subtitulos"]["traduce"])[1]:
            quizas(f"Falta traducir: «{f['t']}»", f"Not translated yet: “{f['t']}”", f["en"])
    mal, ojo = unicos(mal), unicos(ojo)
    # Una nota orientativa: lo que falla pesa, lo que no deja entenderlo también, y lo dudoso menos
    valles = sum(x < 0.12 for x in c[1:-2]) / max(1, len(c))
    nota = max(5, 100 - sum(18 for _ in mal) - sum(9 if x.get("peso") == 2 else 4 for x in ojo) - 20 * valles)
    if e := espectador.mira(v, l, m, obra, espectador.toca() if fuera is None else fuera):
        nota = nota * 0.4 + e["nota"] * 6
        if e["nota"] < espectador.BASTA:  # a la tercera se deja pasar: ya decide la persona
            (no if e["veces"] < 3 else quizas)(f"a quien lo ha visto sin saber nada le ha costado entenderlo ({e['nota']:g} de 10)", f"someone who knew nothing about it found it hard to follow ({e['nota']:g} out of 10)", e["confunde"][0]["t"] if e["confunde"] else None)
        for x in e["confunde"]:
            quizas(x["que"], x["que"], x["t"], fuera=True)
    r = {"ok": not mal, "mal": mal, "ojo": ojo, "curva": c, "hojas": [str(h) for h in hojas], "lufs": round(lufs, 1), "pico": round(pico, 1), "dura": round(total, 2), "entiende": round(entiende, 2) if entiende is not None else None,
         "nota": round(nota), "fuera": e, "rapido": rapido, "de": sello(m, codigo)}
    escribe(obra / "revision.json", r)
    return r


def cuenta(video: str, r: dict) -> None:
    di(f"{codigo_de(video)} · {r['dura']:.1f} s · {r['lufs']} LUFS · pico {r['pico']} dB" + (f" · se entiende el {r['entiende'] * 100:.0f} %" if r["entiende"] is not None else "") + f" · nota {r['nota']}")
    marca = lambda x: f"[{x['t']:.1f} s] " if x["t"] is not None else ""
    if e := r.get("fuera"):
        di(f"  Alguien que no sabía nada lo ha visto y ha entendido esto: «{e['cuenta']}»")
        di(f"  Se entiende {e['nota']:g} de 10. " + (f"Supo de qué iba en el segundo {e['lo_supe']:g}. " if e["lo_supe"] is not None else "No llegó a saber de qué iba. ") + (f"Se habría ido en el {e['me_iria']:g}. " if e["me_iria"] is not None else "Lo habría visto entero. ") + (f"Lo mejor: {e['mejor']}" if e["mejor"] else ""))
        for x in e["sobra"]:
            di("  − sobra:", marca(x) + x["que"])
    for x in r["mal"]:
        di("  ✗", marca(x) + x["que"] + (f" (ocupa x {x['caja'][0]}–{x['caja'][2]}, y {x['caja'][1]}–{x['caja'][3]})" if x.get("caja") else ""))
    for x in r["ojo"]:
        di("  ·", marca(x) + ("no lo entendió o le molestó: " if x.get("fuera") else "") + x["que"])
    if not r["mal"] and not r["ojo"]:
        di("  ✓ Sin nada que señalar")
    barras = "▁▂▃▄▅▆▇█"
    di("  Atención:", "".join(barras[min(7, int(x * 8))] for x in r["curva"]))
    di("Míralo tú: " + ", ".join(nombra(Path(h)) for h in r["hojas"]))
