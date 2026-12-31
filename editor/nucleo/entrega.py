"""Lo que sale del estudio: portada, subtítulos sueltos, otros formatos, el paquete para editores profesionales y la carpeta para publicar."""
from __future__ import annotations

import copy
import re
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

from . import canal, estilos, habla, medios, mezcla, montar
from .comun import FORMATOS, FPS, Fallo, a_medias, acaba, aviso, carpeta, codigo_de, corre, di, dos, en_lista, escribe, ffmpeg, huella_archivo, lee, nombra, plana, sello, sitio, vale


def _hecho(codigo: str) -> tuple[Path, dict]:
    obra = sitio().obra(codigo)
    l = lee(obra / "linea.json")
    v = next((f for f in (obra / f"{codigo}.mp4", obra / f"{codigo}_rapido.mp4") if f.exists()), None)
    if not l or not v:
        raise Fallo(dos(f"Primero hay que hacer el vídeo: vc montar {codigo}", f"Render the video first: vc montar {codigo}"))
    return v, l


def otra_marca(video: str) -> bool:
    """Si desde que se hizo el vídeo has cambiado algo de tu marca que sale en él: un color, el logo, la web."""
    de, m = lee(sitio().obra(codigo_de(video)) / "final.json", {}).get("marca"), lee(carpeta(video) / "montaje.json")
    return bool(de and m) and de != montar.sello_marca(m)


def al_dia(video: str) -> bool | None:
    """Si lo que hay en publicar/ salió del montaje de ahora. None: no se ha entregado."""
    de = lee(sitio().raiz / "datos/entregados.json", {}).get(codigo_de(video))
    return vale(de, lee(carpeta(video) / "montaje.json"), codigo_de(video)) if de else None


# ---------------------------------------------------------------- portada
def _caras_de(codigo: str, v: Path, cuales: dict[int, list], F: dict) -> dict[int, list | None]:
    """{momento (a cuatro por segundo): [ojos abiertos, mira a la cámara, expresión, boca a medio decir algo]} de los que se piden, con dónde está su cara."""
    from PIL import Image

    from . import vision
    cache = sitio().obra(codigo) / "gestos.json"
    marca = huella_archivo(v)
    sabe = d["caras"] if (d := lee(cache, {})).get("de") == marca else {}
    faltan = [i for i in sorted(cuales) if str(i) not in sabe]
    if faltan:
        H = 960 if F["alto"] > F["ancho"] else 720
        W = round(H * F["ancho"] / F["alto"] / 2) * 2
        elige = "+".join(f"eq(n\\,{i})" for i in faltan)
        x = corre(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps=4,select={elige},setpts=N/4/TB,scale={W}:{H},format=rgb24", "-f", "rawvideo", "-"]).stdout
        fotos = {}
        for i, im in zip(faltan, np.frombuffer(x[: len(x) // (W * H * 3) * W * H * 3], np.uint8).reshape(-1, H, W, 3)):
            cx, cy, r = cuales[i][0] * W, cuales[i][1] * H, cuales[i][2] * H * 1.3
            fotos[str(i)] = Image.fromarray(im).crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r)))
        sabe = sabe | vision.gestos(fotos)
        escribe(cache, {"de": marca, "caras": sabe})
    return {i: sabe.get(str(i)) for i in cuales}


def mejores(video: str, cuantos: int = 8) -> list[dict]:
    """Los segundos con mejor cara para una portada: nítidos, con luz, sin transición por medio y con la persona con los ojos abiertos, mirando
    y con cara de algo."""
    codigo = codigo_de(video)
    c = montar.compone(codigo)
    v, _ = _hecho(codigo)
    H = 192 if FORMATOS[c["formato"]]["alto"] >= FORMATOS[c["formato"]]["ancho"] else 90
    W = round(H * FORMATOS[c["formato"]]["ancho"] / FORMATOS[c["formato"]]["alto"] / 2) * 2
    x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps=4,scale={W}:{H},format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, H, W).astype(np.float32)
    lap = np.abs(4 * x[:, 1:-1, 1:-1] - x[:, :-2, 1:-1] - x[:, 2:, 1:-1] - x[:, 1:-1, :-2] - x[:, 1:-1, 2:]).mean((1, 2))
    lap /= np.percentile(lap, 90) + 1e-3
    notas, caras = [], {}
    for i in range(len(x)):
        t = i / 4 + 0.05
        p = next((p for p in c["planos"] if p["en"] <= t < p["fin"]), None)
        if not p or t - p["en"] < 0.25 + (p["entra"]["nf"] / FPS if p.get("entra") else 0) or p["fin"] - t < 0.1:
            continue
        luz, con = x[i].mean(), x[i].std()
        if cara := p.get("cara"):
            caras[i] = cara
        notas.append((float(min(1.2, lap[i]) + min(1, con / 60) - (luz < 35) - (luz > 220) + (0.9 * min(1, cara[2] / 0.22) if cara else 0) + (0.35 if p["clase"] == "escena" else 0)), t, p["n"], i))
    if caras:
        por: dict[int, int] = {}
        mira = {}
        for _, _, k, i in sorted(notas, reverse=True):  # las que ya prometen, repartidas entre los planos
            if i in caras and len(mira) < 60 and por.setdefault(k, 0) < 10:
                por[k] += 1
                mira[i] = caras[i]
        try:
            gestos = _caras_de(codigo, v, mira, FORMATOS[c["formato"]])
        except (Fallo, OSError, ValueError) as e:  # sin esto también hay portada
            aviso(e)
            gestos = {}
        for j, (n, t, k, i) in enumerate(notas):
            if gestos and i in caras:
                g = gestos.get(i)
                notas[j] = (n + (1.5 * (g[0] - 1) + 0.6 * g[1] + 0.6 * g[2] * g[0] - 0.5 * g[3] if g else -0.5), t, k, i)
    salen: list[dict] = []
    usados: list[tuple[int, int]] = []
    for otra in (False, True):  # primero, lo mejor de cada plano y sin dos iguales; si faltan, se repite plano
        for n, t, k, i in sorted(notas, reverse=True):
            if len(salen) < cuantos and all(abs(t - s["t"]) > max(0.8, c["total"] / 24) for s in salen) and (otra or all(k != a and np.abs(x[i] - x[b]).mean() > 9 for a, b in usados)):
                salen.append({"t": round(t, 2), "nota": round(n, 2)})
                usados.append((k, i))
    return salen


def titulo_portada(video: str, m: dict | None = None) -> str:
    """Lo que pone en la portada. Si nadie lo ha escrito, lo primero que se lee en el vídeo, que ya es su promesa; si es largo, su primera frase.
    Un texto vacío es que no se quiere ninguno."""
    m = m or lee(carpeta(video) / "montaje.json", {})
    if (suyo := (m.get("portada") or {}).get("texto")) is not None:
        return suyo
    piezas = [*[p for p in ((m.get("planos") or [{}])[0].get("piezas") or [])], *[e for e in m.get("elementos") or [] if isinstance(e.get("en", 0), (int, float)) and e.get("en", 0) < 2 and not e.get("plano")]]
    for x in (*[e.get("texto") for e in piezas if e.get("tipo") in ("gancho", "titular")], lee(carpeta(video) / "publicacion.json", {}).get("titulo"), m.get("titulo")):
        x = str(x or "").strip()
        for t in (x, re.split(r"(?<=[.!?…])\s+", x)[0].rstrip(".")):
            if 1 < len(t.split()) <= 8:
                return t
    return ""


def _por_detras(cfg: dict, p: dict | None) -> bool:
    """El título, grande y por detrás de la cabeza, como al empezar el vídeo: si no se ha dicho otra cosa y hay una sola persona, ni lejos ni
    comiéndose la pantalla."""
    if cfg.get("detras") is False or cfg.get("detras") is None and (cfg.get("pos") or cfg.get("pieza")):
        return False
    cs = (p or {}).get("caras") or []
    return bool(p and p["clase"] == "toma" and "clip" in p and not p.get("abajo") and len(cs) == 1 and 0.11 < cs[0][2] < 0.46)


def portada(video: str, t: float | None = None, texto: str | None = None, formato: str | None = None, pieza: dict | None = None) -> Path:
    """Un fotograma del vídeo con el título del estilo, sin subtítulos. Lo que diga montaje.json en «portada» es lo de serie."""
    codigo = codigo_de(video)
    m = lee(carpeta(codigo) / "montaje.json")
    if not m:
        raise Fallo(dos("Todavía no hay montaje", "There is no edit yet"))
    cfg = m.get("portada", {})
    t = float(t if t is not None else cfg.get("en") if cfg.get("en") is not None else (mejores(codigo, 1) or [{"t": 0.5}])[0]["t"])
    texto = texto if texto is not None else titulo_portada(codigo, m)
    m = copy.deepcopy(m)
    if formato:
        m["formato"] = formato
    for p in m["planos"]:
        p.pop("piezas", None)
    m |= {"elementos": [], "subtitulos": False, "musica": False, "sonidos": [], "_portada": True}
    if texto or pieza or cfg.get("pieza"):
        q = {"tipo": "titular", **estilos.resuelve(m.get("estilo"), lee(sitio().raiz / "marca.json", {}))["portada"], "texto": texto, **{k: v for k, v in cfg.items() if k in ("sobre", "sub", "detras", "pos", "tam", "alinea")}, **(cfg.get("pieza") or {}), **(pieza or {})}
        planos = montar.compone(codigo, m)["planos"]
        suyo = next((p for p in reversed(planos) if p["en"] <= t), planos[0])  # empieza dentro del plano que se ve: de él salen la letra clara u oscura y dónde cabe
        q.pop("detras", None)
        if _por_detras(cfg | (pieza or {}), suyo):
            q["detras"] = True
        m["elementos"] = [{**q, "en": max(suyo["en"], t - 0.5), "dura": 0.8, "ya": True, "queda": True, "sonido": False}]
        m["persona_fina"] = True  # es una sola imagen y se mira parada: el recorte, el bueno
    F = FORMATOS[m.get("formato", "9:16")]
    f = montar.foto(codigo, [t], F["ancho"], m)[0]
    sale = sitio().obra(codigo) / f"portada{'_' + formato.replace(':', 'x') if formato else ''}.jpg"
    shutil.copy(f, sale)
    di(nombra(sale))
    return sale


# ---------------------------------------------------------------- subtítulos
def _reloj(t: float, coma: str = ",") -> str:
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{coma}{ms % 1000:03d}"


def lineas(l: dict, letras: int = 40) -> list[dict]:
    """Subtítulos de los de siempre, en una o dos líneas: para subirlos a YouTube o a quien los pida."""
    salen, ws = [], l.get("dicho", [])
    for f in habla.frases(ws):
        i = f["i"]
        while i < f["j"]:
            j, n = i, 0
            while j < f["j"] and (n + len(ws[j]["t"]) + 1 <= letras * 2 or j == i) and ws[j]["fin"] - ws[i]["en"] < 6:
                n += len(ws[j]["t"]) + 1
                j += 1
            if j < f["j"] and f["j"] - j < 3 and j - i > 5:  # que no se quede una palabra colgando
                j -= 2
            t = " ".join(w["t"] for w in ws[i:j])
            if len(t) > letras:
                k = min((m.start() for m in re.finditer(" ", t)), key=lambda q: abs(q - len(t) / 2), default=0)
                t = t[:k] + "\n" + t[k + 1 :] if k else t
            salen.append({"en": ws[i]["en"], "fin": ws[j - 1]["fin"], "t": t})
            i = j
    for a, b in zip(salen, [*salen[1:], None]):
        a["fin"] = round(min(a["fin"] + 0.25, b["en"] if b else l["total"]), 3)
    return salen


def subtitulos(video: str, ext: str = "srt") -> Path:
    codigo = codigo_de(video)
    c = montar.compone(codigo)
    t = c["m"]["subtitulos"] if isinstance(c["m"].get("subtitulos"), dict) else {}
    ws = habla.traducido(c["ws"], t["traduce"])[0] if t.get("traduce") else c["ws"]
    if arregla := {plana(k): v for k, v in (t.get("corrige") or {}).items()}:  # lo que se ha corregido en pantalla, aquí también
        ws = [w if (x := arregla.get(plana(w["t"]))) is None else dict(w, t=x + "".join(y for y in w["t"][-1:] if y in ".,;:?!")) for w in ws]
        ws = [w for w in ws if w["t"].strip(".,;:?!")]
    ls = lineas({"dicho": ws, "total": c["total"]})
    a_mano = [{"en": g["en"], "fin": g["en"] + g["dura"], "t": g["texto"].replace("*", "")} for g in (montar.situa(g, c["planos"], c["total"], c["ws"]) for g in t.get("manual") or [])]
    ls = sorted([x for x in ls if not any(g["en"] < (x["en"] + x["fin"]) / 2 < g["fin"] for g in a_mano)] + a_mano, key=lambda x: x["en"])
    if not ls:
        raise Fallo(dos("En este vídeo no habla nadie", "Nobody talks in this video"))
    s = sitio().obra(codigo) / f"{codigo}.{ext}"
    cuerpo = "\n".join(f"{'' if ext == 'vtt' else str(i) + chr(10)}{_reloj(x['en'], '.' if ext == 'vtt' else ',')} --> {_reloj(x['fin'], '.' if ext == 'vtt' else ',')}\n{x['t']}\n" for i, x in enumerate(ls, 1))
    s.write_text(("WEBVTT\n\n" if ext == "vtt" else "") + cuerpo, "utf-8")
    return s


def audio(video: str) -> Path:
    """El sonido del vídeo final, suelto: para un pódcast, un mensaje de voz o quien lo pida."""
    codigo = codigo_de(video)
    d = sitio().publicar / carpeta(codigo).name
    v = d / f"{codigo}.mp4"
    if not v.exists():
        v, _ = _hecho(codigo)
    s = d / f"{codigo}.mp3"
    s.parent.mkdir(parents=True, exist_ok=True)
    tmp = a_medias(s)
    ffmpeg("-i", v, "-vn", "-c:a", "libmp3lame", "-b:a", "256k", "-metadata", f"title={canal.ficha(codigo)['titulo']}", tmp)
    acaba(tmp, s, igual=False)
    return s


# ---------------------------------------------------------------- para seguir en Premiere, DaVinci o Final Cut
def paquete(video: str, avance=lambda x, que: None) -> Path:
    """La carpeta para un editor profesional: imagen limpia ya cortada y con color, los gráficos en un vídeo transparente, cada
    pista de sonido por separado, los subtítulos y la línea de tiempo en XML con los cortes en su sitio."""
    codigo = codigo_de(video)
    m = lee(carpeta(codigo) / "montaje.json")
    obra = sitio().obra(codigo)
    if not vale(lee(obra / "final.json", {}).get("de"), m, codigo) or otra_marca(codigo) or not (obra / "base.mp4").exists():
        montar.monta(codigo, avance=lambda x, que: avance(x * 0.7, que))
    c = montar.compone(codigo)
    F = FORMATOS[c["formato"]]
    d = sitio().raiz / "exportar" / carpeta(codigo).name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    avance(0.72, "capa")
    shutil.copy(obra / "base.mp4", d / "imagen.mp4")
    shutil.copy(obra / f"{codigo}.mp4", d / f"{codigo}_final.mp4")
    capa = obra / f"capa_{F['ancho']}"
    op = {int(f.stem) for f in (capa / "o").glob("*.jpg")}
    lista, n = obra / "exporta.txt", round(c["total"] * FPS)
    lista.write_text("".join(en_lista(capa / "o" / f"{i:05d}.jpg" if i in op else capa / f"{i:05d}.png", 1 / FPS) for i in range(n)), "utf-8")
    tmp = a_medias(d / "graficos.mov")
    # Dos entradas: los transparentes tal cual y los que llenan la pantalla encima, opacos
    ve = "+".join(f"between(n,{a},{b - 1})" for a, b in _tramos(sorted(op))) or "0"
    vacio = obra / "vacio.txt"
    primero = min(op) if op else None
    ent = ["-framerate", FPS, "-i", capa / "%05d.png"]
    if op:
        vacio.write_text("".join(en_lista(capa / "o" / f"{i if i in op else primero:05d}.jpg", 1 / FPS) for i in range(n)), "utf-8")
        ent += ["-f", "concat", "-safe", 0, "-i", vacio]
    fin = medios.a_video("yuva444p10le") + "[v]"
    graf = f"[0:v]format=rgba[a];[1:v]settb=1/{FPS},setpts=N,format=rgba[b];[a][b]overlay=format=auto:enable='{ve}',{fin}" if op else f"[0:v]{fin}"
    ffmpeg(*ent, "-filter_complex", graf, "-map", "[v]", "-frames:v", n, "-r", FPS, "-c:v", "prores_ks", "-profile:v", "4444", "-vendor", "apl0", "-qscale:v", 11, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", tmp)
    acaba(tmp, d / "graficos.mov")
    avance(0.9, "sonido")
    mezcla.sonoriza(c, d / "mezcla.wav", d)
    if c["ws"]:
        shutil.copy(subtitulos(codigo), d / f"{codigo}.srt")
    (d / f"{codigo}.xml").write_text(_xml(c, d, codigo, n), "utf-8")
    (d / f"{codigo}.edl").write_text(_edl(c, codigo), "utf-8")
    (d / "LEEME.txt").write_text(dos(
        f"Abre {codigo}.xml en Premiere o DaVinci Resolve (Archivo > Importar).\n\nimagen.mp4    el vídeo cortado, encuadrado y con color, sin textos\ngraficos.mov  todos los textos y gráficos, con fondo transparente: va encima\nvoz.wav, musica.wav, efectos.wav  cada cosa por separado, ya a su volumen\nmezcla.wav    todo junto\n{codigo}.edl    de qué clip y qué segundo sale cada corte\n",
        f"Open {codigo}.xml in Premiere or DaVinci Resolve (File > Import).\n\nimagen.mp4    the picture: cut, framed and graded, with no text\ngraficos.mov  every title and graphic on a transparent background: goes on top\nvoz.wav, musica.wav, efectos.wav  speech, music and effects, already levelled\nmezcla.wav    everything together\n{codigo}.edl    which clip and time each cut comes from\n"), "utf-8")
    avance(1, "hecho")
    return d


def _tramos(xs: list[int]) -> list[list[int]]:
    s: list[list[int]] = []
    for i in xs:
        if s and s[-1][1] == i:
            s[-1][1] = i + 1
        else:
            s.append([i, i + 1])
    return s


def _xml(c: dict, d: Path, codigo: str, n: int) -> str:
    F = FORMATOS[c["formato"]]
    rate = f"<rate><timebase>{FPS}</timebase><ntsc>FALSE</ntsc></rate>"
    ya: set[str] = set()

    def archivo(nombre: str, video: bool) -> str:
        id_ = nombre.replace(".", "_")
        if id_ in ya:
            return f'<file id="{id_}"/>'
        ya.add(id_)
        medio = f"<video><samplecharacteristics>{rate}<width>{F['ancho']}</width><height>{F['alto']}</height></samplecharacteristics></video>" if video else "<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>"
        return f'<file id="{id_}"><name>{nombre}</name><pathurl>{escape((d / nombre).resolve().as_uri())}</pathurl>{rate}<duration>{n}</duration><media>{medio}</media></file>'

    def trozo(k: str, nombre: str, a: int, b: int, titulo: str, video: bool = True, extra: str = "") -> str:
        return f'<clipitem id="{k}"><name>{escape(titulo)}</name><enabled>TRUE</enabled><duration>{n}</duration>{rate}<start>{a}</start><end>{b}</end><in>{a}</in><out>{b}</out>{archivo(nombre, video)}{extra}</clipitem>'
    planos = "".join(trozo(f"p{p['n']}", "imagen.mp4", p["f0"], p["f0"] + p["nf"], f"{p['n']} {Path(str(p.get('ruta', p.get('clip') or 'escena'))).name}") for p in c["planos"])
    pistas = [f"<track>{planos}</track>", f"<track>{trozo('graficos', 'graficos.mov', 0, n, 'Gráficos', extra='<alphatype>straight</alphatype>')}</track>"]
    suena = "".join(f"<track>{trozo(x, f'{x}.wav', 0, n, x, False, f'<sourcetrack><mediatype>audio</mediatype><trackindex>{k}</trackindex></sourcetrack>')}</track>" for x in ("voz", "efectos", "musica") for k in (1, 2))
    marcas = "".join(f"<marker><name>{escape(e['tipo'])}</name><comment>{escape(str(e.get('texto') or e.get('titulo') or ''))[:80]}</comment><in>{round(e['en'] * FPS)}</in><out>-1</out></marker>" for e in c["elementos"] if e.get("o"))
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="5"><sequence id="{codigo}"><name>{escape(codigo + " " + str(c["m"].get("titulo", "")))}</name><duration>{n}</duration>{rate}<media><video><format><samplecharacteristics>{rate}<width>{F["ancho"]}</width>'
            f'<height>{F["alto"]}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></format>{"".join(pistas)}</video><audio>{suena}</audio></media>{marcas}</sequence></xmeml>\n')


def _edl(c: dict, codigo: str) -> str:
    tc = lambda f: f"{f // 108000:02d}:{f // 1800 % 60:02d}:{f // 30 % 60:02d}:{f % 30:02d}"
    t = [f"TITLE: {codigo}", "FCM: NON-DROP FRAME", ""]
    for p in c["planos"]:
        de = round(p.get("de", 0) * FPS) if "clip" in p else 0
        largo = round((p["a"] - p["de"]) * FPS) if "clip" in p and not p.get("congela") else p["nf"]
        t += [f"{p['n']:03d}  {'AX' if 'ruta' in p else 'BL':<8} V     C        {tc(de)} {tc(de + largo)} {tc(p['f0'])} {tc(p['f0'] + p['nf'])}"]
        if "ruta" in p:
            t.append(f"* FROM CLIP NAME: {p['ruta'].name}")
        if p.get("velocidad", 1) != 1:
            t.append(f"M2   AX       {30 * p['velocidad']:05.1f}                {tc(de)}")
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------- lo que se publica
def textos(video: str) -> dict:
    """{titulo, texto, redes: {tiktok: …, youtube: …}, descripcion, etiquetas: […], comentario, al_publicar: […]}"""
    return lee(carpeta(video) / "publicacion.json", {})


def titulo_youtube(video: str) -> str:
    """YouTube es la única que pide un título aparte: lo escrito para ella, si cabe en una línea."""
    p = textos(video)
    suyo = ((p.get("redes") or {}).get("youtube") or "").strip()
    return (suyo if suyo and "\n" not in suyo and len(suyo) <= 100 else p.get("titulo") or canal.ficha(codigo_de(video))["titulo"])[:100]


def texto_para(video: str, red: str) -> str:
    p = textos(video)
    t = (p.get("redes") or {}).get(red) or p.get("texto") or p.get("titulo") or ""
    if red == "youtube":  # lo que va debajo del vídeo
        t = p.get("descripcion") or (p.get("texto") if t.strip() == titulo_youtube(video) else t) or t
    et = " ".join("#" + re.sub(r"[^\w]", "", x) for x in p.get("etiquetas", []))
    return t if "#" in t or not et else f"{t}\n\n{et}"


def hoja_de_textos(video: str) -> None:
    """El `texto.md` que va con el vídeo, al día con los textos de ahora."""
    codigo = codigo_de(video)
    p = sitio().publicar / carpeta(codigo).name
    if p.is_dir() and (t := textos(codigo)):
        (p / "texto.md").write_text(_hoja_de_textos(codigo, t), "utf-8")


def _hoja_de_textos(codigo: str, t: dict) -> str:
    """Todo lo que hay que pegar al subirlo a mano, red por red."""
    s, suyas = [f"# {t.get('titulo') or canal.ficha(codigo)['titulo']}"], [k for k in canal.REDES if (t.get("redes") or {}).get(k) or canal.perfil()["redes"].get(k)]
    for k in suyas:
        s += [f"\n## {canal.REDES[k]}\n", *([dos("**Título:** ", "**Title:** ") + titulo_youtube(codigo) + "\n"] if k == "youtube" else []), texto_para(codigo, k)]
    if not suyas:  # no ha dicho en qué redes está: el texto, que valga para cualquiera
        s += [dos("\n## Texto\n", "\n## Caption\n"), texto_para(codigo, "")]
        if t.get("descripcion"):
            s += [dos("\n## Descripción larga\n", "\n## Long description\n"), t["descripcion"]]
    if t.get("comentario"):
        s += [dos("\n## Primer comentario, desde tu cuenta\n", "\n## First comment, from your account\n"), t["comentario"]]
    if t.get("al_publicar"):
        s += [dos("\n## Al publicar\n", "\n## When you post it\n"), *(f"- {x}" for x in t["al_publicar"])]
    return "\n".join(s) + "\n"


def entrega(video: str, formatos: list[str] | None = None, avance=lambda x, que: None, igual: bool = False) -> Path:
    """Deja en publicar/ el vídeo final, sus otros formatos, la portada, los subtítulos y los textos. Con fallos graves no pasa,
    salvo que lo pida una persona (`igual`): la IA tiene que arreglarlos."""
    from .revisar import cuenta, revisa
    codigo, d, s = codigo_de(video), carpeta(video), sitio()
    m = lee(d / "montaje.json")
    de, obra = sello(m, codigo), s.obra(codigo)
    if not vale(lee(obra / "final.json", {}).get("de"), m, codigo) or otra_marca(codigo) or not (obra / f"{codigo}.mp4").exists():
        montar.monta(codigo, avance=lambda x, que: avance(x * 0.6, que))
    avance(0.62, "revisa")
    r = revisa(codigo)
    cuenta(codigo, r)
    if not r["ok"] and not igual:
        raise Fallo(dos("No se entrega con fallos: ", "It can't be delivered with errors: ") + " · ".join(x["que"] for x in r["mal"]))
    p = s.publicar / d.name
    p.mkdir(parents=True, exist_ok=True)
    pide = list(formatos if formatos is not None else m.get("variantes", []))
    if al_dia(codigo) is False:  # el vídeo ha cambiado: los otros formatos que ya se habían sacado se quedarían viejos
        pide += [f for f in FORMATOS if (p / f"{codigo}_{f.replace(':', 'x')}.mp4").exists()]
    otros = [f for f in dict.fromkeys(pide) if f != m.get("formato", "9:16")]
    for k, f in enumerate(otros):
        v = montar.monta(codigo, formato=f, avance=lambda x, que, k=k: avance(0.65 + 0.25 * (k + x) / len(otros), que))
        shutil.copy(v, p / f"{codigo}_{f.replace(':', 'x')}.mp4")
    avance(0.92, "portada")
    shutil.copy(portada(codigo), p / "portada.jpg")
    shutil.copy(obra / f"{codigo}.mp4", p / f"{codigo}.mp4")
    if lee(obra / "linea.json").get("dicho"):
        shutil.copy(subtitulos(codigo), p / f"{codigo}.srt")
    hoja_de_textos(codigo)
    e = s.raiz / "datos/entregados.json"
    escribe(e, {**lee(e, {}), codigo: de})
    avance(1, "hecho")
    di(dos(f"Listo en {nombra(p)}: vídeo, portada, subtítulos y textos.", f"Ready in {nombra(p)}: video, cover, subtitles and texts."))
    return p
