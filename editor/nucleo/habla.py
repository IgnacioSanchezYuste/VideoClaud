"""Lo que se dice: frases, tropiezos, tomas repetidas y silencios; y un primer corte que ya se puede ver antes de que la IA edite."""
from __future__ import annotations

import difflib
import math
import re
from pathlib import Path

from . import medios
from .comun import FIGURA, Fallo, abrevia, aviso, busca, clips, codigo_de, dos
from .comun import plana as llana
from .texto import transcribe

MULETILLAS = {"eh", "ehh", "ehm", "em", "emm", "mm", "mmm", "hm", "hmm", "uh", "uhh", "uhm", "um", "umm", "er", "erm", "euh", "ahm", "aeh"}
DOBLES = {"muy", "no", "si", "ya", "tan", "mas", "very", "really", "so", "bye", "ja", "ha", "je", "hey", "que", "yes", "poco", "casi", "luego", "wow", "way", "much", "bla", "tic", "tac", "nunca", "siempre", "never", "had", "that"}
CUELGAN = set("""y e o que de del a al el la los las un una unos unas con en por para pero porque como si cuando donde mi tu su mis tus sus es son este esta muy sin sobre entre hasta desde ni se
 and or but the an to of in on at by for with from as if when because so my your his her their our its is are was were be im youre theyre thats theres very than""".split())  # con estas no acaba ninguna frase
VACIAS = set("""a al algo ante antes asi aun aunque bien cada como con cosa cosas cual cuando de del desde donde dos el ella ellos en entonces era eran es esa ese eso esta estan estar este esto estos fue ha hace hacer hacia han has hasta hay la las le les lo los mas me mi
 mis mucho muy nada ni no nos o os otra otro para pero poco por porque pues que quien se sea ser si sin sobre solo son soy su sus tal tambien tan te tener tiene todo todos tu tus un una uno unos va vamos vas vez voy y ya yo about all also and any are as at be because been but by can could did do does
 for from get go going got had has have he her here him his how i if im in into is it its just know like make me more my not now of on one or our out really right she should so some than that thats the their them then there they thing things this to too up us very want was we were what when where which who why will with would you your youre""".split())


def frases(ws: list[dict], hueco: float = 0.7) -> list[dict]:
    """Frases por la puntuación y los silencios: {i, j, en, fin, t}; ws[i:j] son sus palabras."""
    salen, i = [], 0
    for k, w in enumerate(ws):
        if k + 1 == len(ws) or re.search(r"[.!?…]$", w["t"]) or ws[k + 1]["en"] - w["fin"] > hueco:
            salen.append({"i": i, "j": k + 1, "en": ws[i]["en"], "fin": w["fin"], "t": " ".join(x["t"] for x in ws[i : k + 1])})
            i = k + 1
    return salen


def con_dudas(ws: list[dict]) -> str:
    """Lo dicho, para leerlo: lo que no se oye claro lleva (?) detrás."""
    return " ".join(w["t"] + ("(?)" if "duda" in w else "") for w in ws)


def traducido(ws: list[dict], tabla: dict) -> tuple[list[dict], list[dict]]:
    """Lo mismo que se dice, en otro idioma: {frase: su traducción}. Cada una ocupa el tiempo de la suya. Devuelve también las que faltan.
    Vale aunque un corte le haya comido una palabra a la frase, y aunque la mitad sea de un plano sin subtítulos (lo `mudo`)."""
    llave = lambda s: "".join(llana(x) for x in s.split())
    tabla, salen, faltan = {llave(k): v for k, v in tabla.items()}, [], []

    def busca(l: list[dict]) -> str | None:
        k = llave(" ".join(w["t"] for w in l))
        return tabla.get(k) or next((tabla[c] for c in difflib.get_close_matches(k, list(tabla), 1, 0.84)), None)

    for f in frases(ws):
        suyas = ws[f["i"] : f["j"]]
        x, se_ven = busca(suyas), [w for w in suyas if not w.get("mudo")]
        if x is None and 0 < len(se_ven) < len(suyas) and (x := busca(se_ven)):
            salen += [w for w in suyas if w.get("mudo")]
            suyas = se_ven
        if x is None:
            faltan += [f] if se_ven else []
            salen += suyas
            continue
        ps, a, fin = x.split(), suyas[0]["en"], suyas[-1]["fin"]
        largo, dura = sum(len(p) + 1 for p in ps), fin - a
        for p in ps:
            b = a + dura * (len(p) + 1) / largo
            de = min(suyas, key=lambda w: abs(w["en"] + w["fin"] - a - b))
            salen.append({**de, "t": p, "en": round(a, 3), "fin": round(b, 3)})
            a = b
    return sorted(salen, key=lambda w: w["en"]), faltan


def en_otro_idioma(ws: list[dict], idioma: str) -> str | None:
    """Si lo que se oye no es en el idioma del vídeo, en cuál es. Solo distingue español e inglés, y solo si está muy claro."""
    from .montar import FLOJAS
    ps = [p for w in ws if not w.get("raro") for p in [llana(w["t"])] if p]
    if idioma not in ("es", "en") or len(ps) < 12:
        return None
    k = {i: sum(p in {llana(x) for x in FLOJAS[i]} for p in ps) / len(ps) for i in ("es", "en")}
    otro = "en" if idioma == "es" else "es"
    return otro if k[otro] > 0.22 and k[otro] > 2.5 * k[idioma] else None


def _igual(a: list[str], b: list[str]) -> float:
    return difflib.SequenceMatcher(None, "".join(a), "".join(b), autojunk=False).ratio()


def tropiezos(ws: list[dict]) -> list[dict]:
    """Lo que un editor quitaría siempre: {que: muletilla | tartamudeo | repetida, i, j, t}. En orden y sin pisarse."""
    p, salen, fuera = [llana(w["t"]) for w in ws], [], set()

    def pon(que, i, j):
        if i < j and not fuera & set(range(i, j)):
            fuera.update(range(i, j))
            salen.append({"que": que, "i": i, "j": j, "en": ws[i]["en"], "fin": ws[j - 1]["fin"], "t": " ".join(w["t"] for w in ws[i:j])})

    # Una frase que se vuelve a decir un poco después, entera o a medias: vale la última
    fr = frases(ws)
    for x, a in enumerate(fr):
        A = p[a["i"] : a["j"]]
        for b in fr[x + 1 : x + 7]:
            B = p[b["i"] : b["j"]]
            if b["en"] - a["fin"] > 90:
                break
            largo = len("".join(A))
            entera = len(A) >= 3 and largo >= 12 and _igual(A, B) > 0.78
            amedias = len(A) >= 3 and largo >= 10 and len(B) > len(A) and _igual(A, B[: len(A)]) > 0.86
            if entera or amedias:
                pon("repetida", a["i"], a["j"])
                break
    for i, w in enumerate(p):
        if w in MULETILLAS:
            pon("muletilla", i, i + 1)
    vivas = [i for i in range(len(ws)) if i not in fuera]
    k = 0
    while k < len(vivas):
        for n in range(8, 0, -1):  # «yo creo que yo creo que»: fuera la primera
            a, b = vivas[k : k + n], vivas[k + n : k + 2 * n]
            if len(b) < n or ws[b[0]]["en"] - ws[a[-1]]["fin"] > 2.5 or [p[i] for i in a] != [p[i] for i in b] or not all(p[i] for i in a):
                continue
            if n == 1 and (p[a[0]] in DOBLES or p[a[0]].isdigit() or re.search(r"[.!?,]$", ws[a[0]]["t"]) and ws[b[0]]["en"] - ws[a[0]]["fin"] < 0.1):
                continue
            pon("tartamudeo", a[0], a[-1] + 1)
            k += n - 1
            break
        else:
            if k + 1 < len(vivas):  # «I I'm»
                a, b = ws[vivas[k]]["t"].lower().strip(".,"), ws[vivas[k + 1]]["t"].lower()
                if a and re.match(re.escape(a) + r"['’]", b):
                    pon("tartamudeo", vivas[k], vivas[k] + 1)
        k += 1
    return sorted(salen, key=lambda x: x["i"])


def a_medias_(ws: list[dict], dura: float) -> set[int]:
    """Las palabras de una frase que el clip pilla empezada, o de la que se queda sin acabar porque se corta: no se entienden."""
    fin = lambda k: ws[k]["t"][-1:] in ".!?…"  # noqa: E731
    if len(ws) < 6:
        return set()
    sale: set[int] = set()
    k = next((i for i in range(len(ws)) if fin(i)), len(ws))
    if ws[0]["en"] < 0.5 and k < 4 and ws[0]["t"][:1].islower() and len(ws) - k > 4:
        sale |= set(range(k + 1))
    if dura - ws[-1]["fin"] < 0.6 and llana(ws[-1]["t"]) in CUELGAN and not fin(len(ws) - 1):
        k = next((i for i in range(len(ws) - 2, -1, -1) if fin(i)), -1)
        if 0 < len(ws) - 1 - k <= 10 and k >= 3:
            sale |= set(range(k + 1, len(ws)))
    return sale


def trozos(ws: list[dict], dura: float, silencio: float = 0.35, aire: tuple[float, float] = (0.07, 0.13), quita=("muletilla", "tartamudeo", "repetida")) -> list[dict]:
    """Los tramos del clip que se quedan después de limpiar: {i, j, de, a, t, sigue}. `sigue`: va seguido del anterior, sin nada quitado en medio."""
    fuera = {k for x in tropiezos(ws) if x["que"] in quita for k in range(x["i"], x["j"])} | a_medias_(ws, dura)
    g: list[list[int]] = []
    for i in range(len(ws)):
        if i in fuera:
            continue
        if g and g[-1][1] == i and ws[i]["en"] - ws[i - 1]["fin"] < silencio:
            g[-1][1] = i + 1
        else:
            g.append([i, i + 1])
    salen = []
    for i, j in g:
        de = max(ws[i]["en"] - aire[0], ws[i - 1]["fin"] if i else 0)
        a = min(ws[j - 1]["fin"] + aire[1], ws[j]["en"] if j < len(ws) else dura)
        salen.append({"i": i, "j": j, "de": round(de, 3), "a": round(a, 3), "t": " ".join(w["t"] for w in ws[i:j])})
    return salen


def parte(t: dict, ws: list[dict], tope: float) -> list[dict]:
    """Un tramo largo, en planos: se corta al acabar una frase o en una coma, para cambiar el encuadre ahí."""
    if t["a"] - t["de"] <= tope:
        return [t]
    mejor, i, j = None, t["i"], t["j"]
    medio = (t["de"] + t["a"]) / 2
    for k in range(i + 1, j):
        x = ws[k]["en"]
        if min(x - t["de"], t["a"] - x) < 0.9:
            continue
        fin = ws[k - 1]["t"][-1:]
        q = abs(x - medio) / (t["a"] - t["de"]) - (0.5 if fin in ".!?…" else 0.25 if fin in ",;:" else 0) - min(0.2, x - ws[k - 1]["fin"])
        if mejor is None or q < mejor[0]:
            mejor = (q, k)
    if not mejor:
        return [t]
    k = mejor[1]
    x = round(ws[k]["en"] - min(0.04, (ws[k]["en"] - ws[k - 1]["fin"]) / 2), 3)
    uno = {**t, "j": k, "a": x, "t": " ".join(w["t"] for w in ws[i:k])}
    dos = {**t, "i": k, "de": x, "sigue": True, "t": " ".join(w["t"] for w in ws[k:j])}
    return parte(uno, ws, tope) + parte(dos, ws, tope)


# ---------------------------------------------------------------- en un montaje que ya está hecho
def limpieza(c: dict, silencio: float = 0.35, deja: float = 0.14) -> dict:
    """Qué se podría quitar del vídeo: {silencio, muletilla, tartamudeo, repetida} → [{en, fin, t}], en segundos del vídeo final."""
    salen = {"silencio": [], "muletilla": [], "tartamudeo": [], "repetida": []}
    ws = [w for w in c["ws"] if w["de"][0] == "p"]
    for x in tropiezos(ws):
        i, j = x["i"], x["j"]
        a, b = ws[i]["en"], ws[j]["en"] if j < len(ws) and ws[j]["en"] - ws[j - 1]["fin"] < 0.6 else ws[j - 1]["fin"]
        salen[x["que"]].append({"en": round(max(0, a - 0.02), 3), "fin": round(b - 0.02, 3), "t": x["t"]})
    for p in c["planos"]:
        d = [w for w in ws if w["de"][1] == p["n"]]
        if len(d) < 2 or p.get("narra"):
            continue
        huecos = [(p["en"], d[0]["en"], 0, 1), *((a["fin"], b["en"], 1, 1) for a, b in zip(d, d[1:])), (d[-1]["fin"], p["fin"], 1, 0)]
        for a, b, ini, fin in huecos:
            if b - a > silencio + 0.04:
                x, y = a + deja * 0.55 * ini, b - deja * 0.45 * fin
                if y - x > 0.12:
                    salen["silencio"].append({"en": round(x, 3), "fin": round(y, 3), "t": f"{b - a:.1f} s"})
    # Lo que ya va dentro de una toma repetida no se cuenta dos veces
    tapa = [(x["en"], x["fin"]) for x in salen["repetida"]]
    for k in ("silencio", "muletilla", "tartamudeo"):
        salen[k] = [x for x in salen[k] if not any(a - 0.05 <= x["en"] and x["fin"] <= b + 0.05 for a, b in tapa)]
    return salen


# ---------------------------------------------------------------- el primer corte
# Largas o cortas, rellenan la frase: no son lo importante de ella
DE_PASO = set("""ahora claro bueno entonces luego despues ademas incluso siempre nunca quizas quiza tampoco todavia ayer hoy manana gente ejemplo verdad momento parte forma manera tipo puede pueden podemos puedo quiere quiero queremos digamos
 sabes sabeis mira mirad vamos hacemos tenemos estamos estoy estaba estaban habia tengo tienen alguien algunos algunas cualquier mientras durante segun
 actually basically maybe perhaps always never today yesterday tomorrow people example sure kind sort means gonna wanna guess think pretty little again already another every even being doing having around while during someone something anything everything whatever""".split())
PRESENTAN = set("el la los las un una unos unas de del con sin mi tu su mis tus sus nuestro nuestra the a an of with my your his her our their".split())  # detrás suele ir la cosa de la que se habla
CONJUGADA = re.compile(r"(mente|[aei]mos|aba[ns]?|ando|[iy]endo|(ar|ier)on|ly|ing)$")  # «usualmente», «manteníamos», «really»
INFINITIVO = re.compile(r"[aei]r(se|me|te|nos|l[aeo]s?)?$")


def _peso(ws: list[dict], k: int, veces: dict[str, int]) -> float:
    w = llana(ws[k]["t"])
    verbo = len(w) > 5 and (1.2 if CONJUGADA.search(w) else 0.8 if INFINITIVO.search(w) else 0)
    suya = 0.8 * (k > 0 and verbo != 1.2 and llana(ws[k - 1]["t"]) in PRESENTAN) - 1.5 * (w in DE_PASO)
    return (3 if re.search(r"\d", w) else 0) + min(10, len(w)) / 5 - veces[w] * 0.4 + suya - verbo


def fuertes(ws: list[dict], cuantas: int = 12) -> list[str]:
    """Las palabras que merece la pena destacar, como mucho una por frase: cifras y las cosas de las que se habla, no lo que las une."""
    veces: dict[str, int] = {}
    for w in ws:
        veces[llana(w["t"])] = veces.get(llana(w["t"]), 0) + 1
    salen = []
    for f in frases(ws):
        v = [_peso(ws, k, veces) for k in range(f["i"], f["j"])]
        mejor = max(range(len(v)), key=v.__getitem__)
        w = llana(ws[f["i"] + mejor]["t"])
        if v[mejor] > 0.75 and (len(w) > 4 and w not in VACIAS or w.isdigit()):
            salen.append(w)
    return list(dict.fromkeys(salen))[:cuantas]


CERCA = 1.12  # el segundo encuadre de quien habla: se nota que cambia, y no parece un zoom
NOMBRES_VACIOS = set("clip clips video videos vídeo toma tomas plano planos foto fotos imagen imagenes recurso recursos broll grabacion prueba final copia nuevo nueva camara movil screen recording photo image shot take footage vertical horizontal".split())


RITMOS = {"frenetico": 0.62, "vivo": 0.85, "tranquilo": 1.35}  # lo que duran los planos con lo que se elige en las preguntas


def _a_su_gusto(m: dict, e: dict) -> None:
    """La música y los subtítulos que ha elegido en las preguntas, con las claves del montaje."""
    if e.get("subtitulos") in ("sin", "no", False):
        m["subtitulos"] = False
    elif (modo := {"palabra a palabra": "salta", "limpios": "linea", "frases": "franja"}.get(e.get("subtitulos"))) and m.get("subtitulos") is not False:
        m["subtitulos"] = {**(m["subtitulos"] if isinstance(m.get("subtitulos"), dict) else {}), "modo": modo}
    if e.get("musica") in ("ninguna", "no", False):
        m["musica"] = False
    elif (vol := {"suave": -14, "protagonista": -5}.get(e.get("musica"))) and m.get("musica") is not False:
        m["musica"] = {**(m["musica"] if isinstance(m.get("musica"), dict) else {}), "vol": vol}


def _base(codigo: str, estilo: str | None, hablado: bool) -> tuple[dict, float]:
    """El montaje vacío, con lo que se ha pedido para este vídeo, y lo más que puede durar un plano."""
    from . import canal, estilos, serie
    f, p = canal.ficha(codigo), canal.perfil()
    e = f["encargo"]
    como = serie.patron(e["serie"]).get("base", {}) if e.get("serie") else {}
    if como and not estilo and e.get("estilo") in (None, "", "auto"):
        suyo = como["estilo"] if isinstance(como.get("estilo"), dict) else {"id": como.get("estilo")}
        estilo = suyo.get("id")
    else:
        como.pop("estilo", None)
    pref = [x for x in p["estilos"] if x in estilos.carpetas()]
    est = estilo or (e.get("estilo") if e.get("estilo") not in (None, "", "auto") else None) or (pref[0] if pref else "impacto" if hablado else "bruto")
    d = estilos.lee_estilo(est)
    ritmo = RITMOS.get(e.get("ritmo"), 1)
    m = {"id": codigo, "titulo": f["titulo"], "estilo": {"id": est, "paleta": e["paleta"]} if e.get("paleta") in d.get("paletas", {}) else est, "formato": e.get("formato") or p["formato"], "idioma": e.get("idioma") or p["idioma"], "planos": []}
    m |= {k: v for k, v in como.items() if k not in ("formato", "idioma") or not e.get(k)}
    return m, max(1.6, d.get("ritmo", {}).get("plano_max", 3.5) * 1.15 * ritmo)


def _hablados(m: dict, segs: list, angulos: dict | None = None) -> None:
    """La persona hablando, con la cámara quieta. Hay dos encuadres, el normal y otro un poco más cerca, y se pasa de uno a otro al empezar
    otra idea, no en cada corte. Como la cara se queda siempre en el mismo sitio, los cortes casi no se ven."""
    from . import vistas

    def encuadre(c) -> dict:
        a = vistas.analiza(c)
        return ({"sigue": "cara"} if a.get("cara") and a["cara"]["rato"] > 0.3 else {}) | ({"zoom": CERCA} if cerca else {})
    cerca, en, desde, antes = False, 0.0, 0.0, None
    for k, (c, x) in enumerate(segs):
        if antes and en - desde > 4 and (antes[0] != c or not x.get("t") or antes[1].get("t", "")[-1:] in ".!?…" or x["de"] - antes[1]["a"] > 0.6):
            cerca, desde = not cerca, en
        q = {"clip": c.name, "de": x["de"], "a": x["a"], "encuadre": encuadre(c)}
        otras = (angulos or {}).get(c.name) or []
        if otras and k % 5 in (2, 4):  # hay otra cámara grabando lo mismo: de vez en cuando se ve desde ella
            o = otras[k // 5 % len(otras)]
            q["tapa"] = {"clip": o.name, "encuadre": encuadre(o)}
        m["planos"].append(q)
        en, antes = en + x["a"] - x["de"], (c, x)


def _nombrado(archivo: Path, ws: list[dict]) -> bool:
    """Si lo que dice el nombre de un archivo se dice en estas palabras: «mesa_rota.mp4» va encima de «se me rompió la mesa»."""
    suyas = [x for x in (llana(y) for y in re.split(r"[\W\d_]+", archivo.stem)) if len(x) > 3 and x not in NOMBRES_VACIOS and x not in VACIAS]
    dichas = [llana(w["t"]) for w in ws]
    return any(a == b or len(b) > 3 and a[: max(4, len(a) - 2)] == b[: max(4, len(a) - 2)] for a in suyas for b in dichas)


def _cabe_detras(codigo: str, m: dict) -> bool:
    """El título va detrás de la persona si en el primer plano hay una sola cara, ni perdida a lo lejos ni comiéndose la pantalla."""
    from . import montar
    try:
        cs = montar.compone(codigo, {**m, "planos": m["planos"][:1], "subtitulos": False})["planos"][0].get("caras") or []
    except Fallo:
        return False
    return len(cs) == 1 and 0.11 < cs[0][2] < 0.46


# Lo que se escribe para pedir un vídeo, no para ponerlo encima: «quiero que se vea…», «un vídeo sobre…»
PIDE = re.compile(r"^(quiero|quisiera|querr[ií]a|necesito|me gustar[ií]a|haz(me|lo)?|h[aá]zme|que (sea|se|quede)|un(os)? v[ií]deos?|v[ií]deos? (de|sobre|para|del)|es (un|una|el|la)|i want|i need|i'd like|make|please|a video|videos? (of|about|for)|it'?s (a|an|the))\b", re.I)
# «Quiero un vídeo para explicar cómo se hace el pan» → «Cómo se hace el pan»
ENCARGOS = [re.compile(x, re.I) for x in (
    r"^(quiero|quisiera|querr[ií]a|necesito|me gustar[ií]a|haz(me)?|es(?= (un|una|el|la|los|las) )|trata de|trata sobre|va de|va sobre|i want( to)?|i need( to)?|i'd like( to)?|please|it'?s( about|(?= (a|an|the) )))\s+",
    r"^((hacer|make) )?((un|el|a|the) )?(v[ií]deos?|reels?|shorts?) (de|del|sobre|para|donde|about|of|for|to|where)\s+",
    r"^(presentar|ense[ñn]ar|mostrar|explicar|contar|hablar de|hablar sobre|anunciar|promocionar|vender|dar a conocer|present|introduce|show|explain|tell|announce|promote|sell|talk about)\s+")]
EMPIEZA = re.compile(r"^(el|la|los|las|lo que|un|una|unos|unas|mi|mis|tu|tus|nuestr[oa]s?|c[oó]mo|por qu[eé]|qu[eé]|cu[aá]ndo|d[oó]nde|cu[aá]nto|the|a|an|my|our|your|how|why|what|when|where)\b", re.I)
RELLENO = re.compile(r"^((ok|okay|bueno|vale|entonces|pues|bien|ahora|mira|oye|a ver|hola|amigos|chicos|so|well|now|look|hey|hi|alright|right|guys)\b[\s,.:;]*)+", re.I)


def _vale_de_titulo(t: str) -> bool:
    """Se lee de un vistazo y dice algo entero: ni una frase cortada, ni un párrafo, ni las instrucciones de quien pide el vídeo."""
    ps = t.split()
    return 1 <= len(ps) <= 10 and len(t) <= 54 and not re.search(r"(…|\.\.\.)$", t) and llana(ps[-1]) not in CUELGAN and not PIDE.match(t)


def _sin_pedir(t: str) -> str:
    """El título que hay dentro de lo que pide la persona. Si no hay ninguno, lo que ha escrito."""
    q = t
    for x in ENCARGOS:
        q = x.sub("", q, count=1)
    return q[:1].upper() + q[1:] if q != t and EMPIEZA.match(q) else t


def titular_de(ws: list[dict]) -> str:
    """Una frase de lo que se dice que sirva de título: una pregunta del principio o la primera, si es corta y está entera. Nada, si no la hay:
    un título a medias confunde más que ninguno."""
    fr = [f for f in frases(ws) if f["en"] < ws[0]["en"] + 12][:6] if ws else []
    for vale in (lambda k, t: t.endswith("?"), lambda k, t: k == 0 and t[-1:] in ".!"):
        for k, f in enumerate(fr):
            entera, t = f["t"].strip(), f["t"].strip()
            if entera[:1].islower() or any("duda" in w for w in ws[f["i"] : f["j"]]):
                continue
            t = "¿" + t.split("¿")[-1] if "¿" in t else RELLENO.sub("", t)
            t = t[:1].upper() + t[1:] if not t.startswith("¿") else "¿" + t[1:2].upper() + t[2:]
            if vale(k, t) and _vale_de_titulo(t.rstrip(".")) and 2 <= len(t.split()) <= 8:
                return t.rstrip(".")
    return ""


def _titulo(codigo: str, f: dict) -> str:
    """Lo que se lee en la primera imagen. «Vídeo nuevo», el nombre de un archivo o una frase a medias no le dicen nada a nadie: entonces, nada."""
    if g := (f["encargo"].get("gancho") or "").strip():
        return _dos_lineas(g)
    t = _sin_pedir(f["titulo"].strip())
    return _dos_lineas(t) if _vale_de_titulo(t) and llana(t) not in {llana(x) for x in ("Vídeo nuevo", "New video", codigo, *(c.stem for c in clips(codigo)))} else ""


def _respira(codigo: str, p: dict) -> None:
    """Medio segundo de aire detrás de la última palabra, si el clip lo tiene: acabar encima de ella parece un fallo."""
    c = next((x for x in clips(codigo) if x.name == p.get("clip")), None)
    if c is None or medios.es_foto(c) or "a" not in p or "narra" in p:
        return
    sigue = next((w["en"] - 0.06 for w in (transcribe(c) if medios.datos(c)["audio"] else []) if w["en"] > p["a"] - 0.02), 1e9)
    if (a := min(p["a"] + 0.5, sigue, medios.datos(c)["dura"] - 0.04)) > p["a"] + 0.08:
        p["a"] = round(a, 3)


def _lectura(texto: str) -> float:
    """Los segundos que hacen falta para leer un texto que entra con su animación."""
    return 0.7 + 0.3 * len(texto.replace("*", " ").split())


def _da_tiempo(codigo: str, m: dict, p: dict, texto: str) -> bool:
    """Alarga un plano que va con la música para que dé tiempo a leer lo que lleva. ¿Ha cabido?"""
    if "pulsos" not in p:
        return False
    from . import estilos, montar
    g = montar.golpe(codigo, m, estilos.resuelve(m["estilo"]))[0]
    pide = 2 * math.ceil(_lectura(texto) / g / 2 - 0.05)
    if c := next((x for x in clips(codigo) if x.name == p.get("clip")), None):
        pide = min(pide, int((medios.datos(c)["dura"] - p.get("de", 0)) / p.get("velocidad", 1) / g))
    p["pulsos"] = max(p["pulsos"], pide)
    return _lectura(texto) <= p["pulsos"] * g + 0.1


def _lo_que_dura(codigo: str, m: dict, texto: str, dichas: list[dict]) -> dict:
    """Cuánto está puesto el título: lo que se tarda en leerlo, y se va con un corte mejor que a mitad de un plano. Si es lo mismo que se está
    diciendo, no lleva debajo el subtítulo repitiéndolo."""
    ps = [llana(x) for x in texto.replace("*", " ").split()]
    falta, t, cortes, dicho = _lectura(texto), 0.0, [], None
    if _da_tiempo(codigo, m, m["planos"][0], texto):  # se lee entero y se va con el corte
        return {}
    i = next((i for i in range(min(10, len(dichas) - len(ps) + 1)) if [llana(w["t"]) for w in dichas[i : i + len(ps)]] == ps), None) if len(ps) > 1 else None
    for p in m["planos"][:4]:
        if "clip" not in p or "a" not in p:
            break
        if i is not None and dicho is None and p["de"] - 0.05 <= (fin := dichas[i + len(ps) - 1]["fin"]) <= p["a"] + 0.05:
            dicho = t + (fin - p["de"]) / p.get("velocidad", 1)
        t += (p["a"] - p["de"]) / p.get("velocidad", 1)
        cortes.append(t)
    falta = max(1.5, falta, dicho or 0)
    dura = next((c for c in cortes if max(falta - 0.15, dicho or 0) <= c <= falta + 1.6), max(falta, min(2.2, t or 2.2)))
    return {"dura": round(dura, 2)} | ({"sin_subtitulos": True} if dicho and dicho <= dura else {})


def _remata(codigo: str, m: dict, dichas: list[dict]) -> dict:
    """El título del principio, lo que se pide al final y las palabras fuertes de los subtítulos."""
    from . import canal, serie
    f, p = canal.ficha(codigo), canal.perfil()
    e = f["encargo"]
    como, texto = serie.patron(e["serie"]) if e.get("serie") else {}, _titulo(codigo, f)
    abre = como.get("arranque")
    if not texto:
        pass
    elif abre and "texto" in abre and abre["tipo"] in ("titular", "gancho", "rotulo", "capitulo"):  # el mismo arranque que el de la serie, con lo de hoy
        m["planos"][0].setdefault("piezas", []).append({k: v for k, v in abre.items() if k not in ("al_decir", "hasta_decir", "adelanta", "sub", "sobre")} | {"texto": texto})
    else:
        p0 = m["planos"][0]
        detras = "clip" in p0 and bool(dichas) and _cabe_detras(codigo, m)
        p0.setdefault("piezas", []).append({"tipo": "titular", "texto": texto, **_al_lado(m, p0, "arriba"), **_lo_que_dura(codigo, m, texto, dichas), **({"detras": True} if detras else {})})
    if como.get("fijas"):
        m["elementos"] = como["fijas"]
    cierra, ultimo = {}, m["planos"][-1]
    if como.get("cierre") and not e.get("cta"):
        cierra = {k: v for k, v in como["cierre"].items() if k not in ("al_decir", "hasta_decir", "adelanta", "en")}
    elif pide := " ".join(str(e.get("cta") or p.get("cta") or "").split()):
        corto = {"tipo": "suscribete", "texto": pide, "pos": "centro" if dichas else "abajo"} | ({"escala": 1.5} if m["formato"] == "16:9" else {})
        largo = {"tipo": "rotulo", "texto": abrevia(pide, 80)} if dichas else {"tipo": "titular", "texto": _dos_lineas(pide), "tam": 104, "pos": "abajo"} | ({"ancho": 830} if m["formato"] == "9:16" else {})
        cierra = corto if len(pide) <= 24 else largo
    elif _es_producto(ultimo) and len(m["planos"]) > 2 and 1 <= len(texto.split()) <= 4:  # un anuncio acaba con el nombre
        cierra = {"tipo": "titular", "texto": texto}
    if cierra:
        ultimo.setdefault("piezas", []).append(cierra | _al_lado(m, ultimo, "abajo"))
        _da_tiempo(codigo, m, ultimo, str(cierra.get("texto") or ""))
    if dichas:
        m["subtitulos"] = {**(m["subtitulos"] if isinstance(m.get("subtitulos"), dict) else {}), "resaltar": fuertes(dichas)} if m.get("subtitulos") is not False else False
    _intenta(_respira, codigo, m["planos"][-1])
    _a_su_gusto(m, e)
    return m


def _es_producto(p: dict) -> bool:
    return (p.get("escena") or {}).get("tipo") == "producto3d"


def _al_lado(m: dict, p: dict, donde: str) -> dict:
    """Dónde va un texto en un plano con un producto en 3D, que se aparta para dejarle sitio. En los demás planos, donde siempre."""
    if not _es_producto(p):
        return {}
    q, ancho = p["escena"], m["formato"] == "16:9"
    q["deja"] = "izquierda" if ancho else donde
    q.pop("zoom", None)
    return {"pos": "centro", "alinea": "izq", "ancho": 780} if ancho else {"pos": donde} | ({"ancho": 830} if (m["formato"], donde) == ("9:16", "abajo") else {})  # abajo a la derecha van los botones de la red


def _intenta(f, *a, si_no=None):
    """Lo que mejora el primer corte pero no hace falta para tenerlo: si falla, se sigue sin ello."""
    try:
        return f(*a)
    except Exception as e:  # noqa: BLE001
        aviso(f"{getattr(f, '__name__', '')}: {e}")
        return si_no


def _a_la_vez(codigo: str, m: dict) -> dict:
    """Lo que se grabó a la vez: se corta por una cámara, se oye el mejor micro y las demás son otros ángulos: {base: [las otras]}."""
    from . import juntos
    hay, angulos = medios.buenos(codigo), {}
    for g in juntos.grupos(codigo) if len(hay) > 1 else []:
        angulos[g["base"]] = [c for c in hay if c.name in {x["nombre"] for x in g["clips"] if x["video"]} - {g["base"]}]
        if g["micro"] != g["base"]:
            m["micro"] = g["micro"]
    return angulos


def montaje_de(video: str, ruta, ws: list[dict], estilo: str | None = None) -> dict:
    """El primer corte de un trozo de un vídeo largo: `ws` son las palabras que se quedan."""
    from . import charla
    codigo = codigo_de(video)
    m, tope = _base(codigo, estilo, True)
    ts = [y for x in trozos(ws, medios.datos(ruta)["dura"]) for y in parte(x, ws, tope) if y["a"] - y["de"] > 0.22]
    angulos = _intenta(_a_la_vez, codigo, m, si_no={})
    dialogo = _intenta(charla.mira, codigo, ruta) if medios.datos(ruta)["dura"] < 900 else None
    if dialogo and (ps := charla.planos(dialogo, ts, tope, m["formato"])):
        m["planos"] += ps
    else:
        _hablados(m, [(ruta, x) for x in ts], angulos)
    return _presenta(codigo, _remata(codigo, m, [w for w in ws if any(x["de"] <= w["en"] <= x["a"] for x in ts)]))


def primer_corte(video: str, estilo: str | None = None) -> dict:
    """Un montaje limpio y ya con estilo, sin IA: las tomas buenas, sin silencios, con cambios de encuadre, imágenes de recurso y subtítulos."""
    from . import canal, vistas
    codigo = codigo_de(video)
    hay, en3d = medios.buenos(codigo), clips(codigo, FIGURA)
    if not hay and not en3d:
        raise Fallo("Todavía no hay clips con los que hacer un montaje")
    hablan, mudos, fotos = [], [], []
    for c in hay:
        if medios.es_foto(c):
            fotos.append(c)
        elif medios.datos(c)["video"]:
            ws = transcribe(c) if medios.datos(c)["audio"] else []
            (hablan if len(ws) >= 4 and len(ws) / max(1.0, medios.datos(c)["dura"]) > 0.25 else mudos).append(c)
    m, tope = _base(codigo, estilo, bool(hablan))
    from . import charla
    angulos = _intenta(_a_la_vez, codigo, m, si_no={})
    for base, otras in angulos.items():
        hablan, mudos = [c for c in hablan if c not in otras], [c for c in mudos if c not in otras]
        if m.get("micro") and (b := busca(codigo, base)) in mudos and charla.oye(codigo, b):  # a la cámara no se le entendía, pero al micro sí
            mudos.remove(b)
            hablan.append(b)
    lineas, segs, dichas = [x["dice"] for x in canal.guion(codigo).get("planos", []) if x.get("dice")], [], []
    dialogo = _intenta(charla.mira, codigo, hablan[0]) if len(hablan) == 1 and medios.datos(hablan[0])["dura"] < 900 else None
    for c in hablan:
        ws, ts = charla.oye(codigo, c), None
        if len(lineas) >= 2 and len(hablan) == 1:  # con guion se sabe qué hay que decir: la última toma buena de cada frase
            from . import voz
            try:
                ts = [{"de": x["de"], "a": x["a"]} for x in voz._tomas([y for x in lineas for y in voz._frases(x)], c, m["idioma"])]
            except Fallo:
                ts = None
        ts = [x for x in ts or [y for x in trozos(ws, medios.datos(c)["dura"]) for y in parte(x, ws, tope)] if x["a"] - x["de"] > 0.22]
        segs += [(c, x) for x in ts]
        dichas += [w for w in ws if any(x["de"] <= w["en"] <= x["a"] for x in ts)]
    if segs:
        if dialogo and (ps := charla.planos(dialogo, [x for _, x in segs], tope, m["formato"])):
            m["planos"] += ps
        else:
            _hablados(m, segs, angulos)
        # Una imagen encima de lo que se dice, solo si es de lo que se está hablando: puesta porque sí, despista. Nunca al empezar ni al final
        recurso, en, ultimo = [*mudos, *fotos], 0.0, 0.0
        for k, q in enumerate(m["planos"]):
            d = q["a"] - q["de"]
            if en > 2 and en - ultimo > 3.2 and 0.9 < d < 4.5 and k < len(m["planos"]) - 1 and "tapa" not in q and "abajo" not in q:
                suyas = [w for w in dichas if q["de"] - 0.05 <= w["en"] <= q["a"]] if len(hablan) == 1 else []
                if c := next((c for c in recurso if _nombrado(c, suyas)), None):
                    recurso.remove(c)
                    q["tapa"] = {"imagen": c.name, "encuadre": {"zoom": [1.0, 1.05]}} if medios.es_foto(c) else {"clip": c.name, "de": (vistas.analiza(c).get("buenos") or [[0, 2]])[0][0]}
                    ultimo = en
            en += d
        recurso += en3d
        if recurso:
            aviso(dos(f"Sin poner, porque no sé dónde van: {', '.join(c.name for c in recurso)}. Arrástralos a su sitio o pídeselo a la IA.", f"Left out, because I don't know where they belong: {', '.join(c.name for c in recurso)}. Drag them into place or ask the AI."))
    else:
        p, e = canal.perfil(), canal.ficha(codigo)["encargo"]
        meta = float(e.get("duracion") or min(p["duracion"], 30))
        por = max(1, round(meta / 1.6 / max(1, len(mudos) + len(fotos))))
        elegidos = [(c, b) for c in mudos for b in (vistas.analiza(c).get("buenos") or [[0, min(2.0, medios.datos(c)["dura"])]])[:por]] + [(c, None) for c in fotos]
        for k, (c, b) in enumerate(elegidos[: max(4, round(meta / 1.1))]):
            n = [4, 2, 2, 4, 2, 2][k % 6]  # una foto se mueve un pelo; un clip ya se mueve solo
            m["planos"].append({"imagen": c.name, "pulsos": n, "encuadre": {"zoom": [1.0, 1.05] if k % 2 else [1.05, 1.0]}} if b is None else {"clip": c.name, "de": b[0], "pulsos": n, "audio": False})
        if en3d:
            m["planos"] = _giros(en3d[0], m["planos"])
    if not m["planos"]:
        raise Fallo("En los clips no hay nada que se pueda montar solo")
    return _presenta(codigo, _remata(codigo, m, dichas))


def _giros(f, otros: list[dict]) -> list[dict]:
    """Un producto en 3D como en un anuncio: entero, desde arriba, por detrás (o en sus otros colores) y otra vez entero para acabar. Lo demás
    que haya va en medio. La cámara, despacio."""
    from . import vistas
    plano = lambda n, **k: {"escena": {"tipo": "producto3d", "modelo": f.name, **k}, "pulsos": n}
    vs = vistas.ficha_figura(f)["variantes"][:3]
    medio = [plano(4, gira=55, sube=26, zoom=1.05, vel=-9, ya=True), plano(2 * len(vs), gira=-30, sube=10, vel=8, ya=True, pasos=[{"en": 0.25 + 0.75 * i, "variante": v} for i, v in enumerate(vs)]) if len(vs) > 1 else plano(4, gira=150, sube=8, vel=12, ya=True)]
    k = -(-len(otros) // 2)
    return [plano(4, gira=-42, sube=8, pasos=[{"en": 0.1, "gira": 18, "mueve": 2.0}]), *otros[:k], medio[0], *otros[k:], medio[1], plano(4, gira=-24, sube=8, zoom=0.92, vel=9, ya=True)]


def _presenta(codigo: str, m: dict) -> dict:
    """Si se sabe cómo se llama cada voz, su nombre sale la primera vez que se la ve hablar."""
    from . import canal
    for n, x in (canal.ficha(codigo).get("voces") or {}).items():
        for p in m["planos"]:
            d = (p.get("a") or 0) - (p.get("de") or 0)
            ya = max((q.get("en", 0) + q.get("dura", d) for q in p.get("piezas", [])), default=0.0)
            if str(p.get("quien")) == str(n) and "abajo" not in p and d - ya > 1.3:
                nombre, _, cargo = x.partition(",")
                en = round(ya + 0.2 if ya else 0.35, 2)
                p.setdefault("piezas", []).append({"tipo": "nombre", "nombre": nombre.strip(), **({"cargo": cargo.strip()} if cargo.strip() else {}), "en": en, "dura": round(min(2.8, d - en), 2)})
                break
    _intenta(_firme, codigo, m)
    return m


def _firme(codigo: str, m: dict) -> None:
    """A los clips grabados con la mano que tiemblan de más se les quita el temblor."""
    from . import pulso, vistas
    tiembla = {c.name for c in medios.buenos(codigo) if medios.datos(c)["video"] and not medios.es_foto(c) and vistas.analiza(c).get("temblor", 0) > pulso.MOLESTA}
    for p in m["planos"]:
        for q in (p, p.get("tapa") or {}):
            if q.get("clip") in tiembla:
                q["estabilizar"] = True


def _dos_lineas(t: str) -> str:
    """Un título en una o dos líneas parecidas, con lo último destacado."""
    ws = t.split()
    if len(ws) < 3:
        return f"*{t}*"
    k = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))) + 12 * (llana(ws[i - 1]) in CUELGAN))  # «una discusión en un / puente» no se lee bien
    return f"{' '.join(ws[:k])}\n*{' '.join(ws[k:])}*"


def busca_en(video: str, que: str) -> list[dict]:
    """Dónde se dice algo en los clips de un vídeo."""
    b, salen = [llana(x) for x in que.split() if llana(x)], []
    for c in medios.buenos(video):
        if medios.es_foto(c) or not medios.datos(c)["audio"]:
            continue
        ws = transcribe(c)
        p = [llana(w["t"]) for w in ws]
        for i in range(len(ws) - len(b) + 1):
            if p[i : i + len(b)] == b:
                salen.append({"clip": c.name, "en": ws[i]["en"], "fin": ws[i + len(b) - 1]["fin"], "t": " ".join(w["t"] for w in ws[max(0, i - 5) : i + len(b) + 6])})
    return salen
