"""Conocer el material sin verlo entero: qué se dice, qué se ve, qué toma es la buena, y hojas de fotogramas para mirarlo de un vistazo."""
from __future__ import annotations

import io
import json
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from . import habla, medios, pulso, vision
from .comun import APP, Fallo, codigo_de, corre, di, escribe, figuras, huella, huella_archivo, lee, nombra, sitio, solo_uno
from .texto import transcribe

VERSION = 4
TINTA, FONDO, VIVO, SUAVE = "#F3F1EC", "#141416", "#FF7A45", "#8FA7BF"


def letra(n: int):
    return ImageFont.truetype(str(APP / "editor/capa/fuentes/inter-tight.woff2"), n)


def foto(p: Path, t: float, alto: int) -> Image.Image:
    if medios.es_foto(p):
        im = Image.open(medios.derecha(p)).convert("RGB")
        im.thumbnail((alto * 3, alto))
        return im
    b = medios.fotograma(p, t, alto)
    return Image.open(io.BytesIO(b)).convert("RGB") if b else Image.new("RGB", (alto * 9 // 16, alto), "#400")


def analiza(p: Path) -> dict:
    """Lo que se puede medir de un clip: luz, nitidez, movimiento, caras y los trozos que más valen. Se guarda."""
    s = sitio().trabajo / "analisis" / f"{p.stem}_{huella(VERSION, *(['foto'] if medios.es_foto(p) else []), huella_archivo(p))}.json"
    if d := lee(s):
        return d
    with solo_uno(s):
        return lee(s) or _analiza(medios.derecha(p), s)


def _analiza(p: Path, s: Path) -> dict:
    d = medios.datos(p)
    sale = {"dura": d["dura"], "audio": d["audio"], "video": d["video"]}
    if d["video"]:
        alto = max(2, round(160 * d["alto"] / d["ancho"] / 2) * 2)
        v = 1 if medios.es_foto(p) else 4 if d["dura"] < 900 else 1
        ritmo = "" if medios.es_foto(p) else f"fps={v}:start_time=0,"
        x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-i", p, "-vf", f"{ritmo}scale=160:{alto},format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, alto, 160).astype(np.float32)
        luz = x.mean((1, 2))
        lap = np.abs(4 * x[:, 1:-1, 1:-1] - x[:, :-2, 1:-1] - x[:, 2:, 1:-1] - x[:, 1:-1, :-2] - x[:, 1:-1, 2:]).mean((1, 2))
        mueve = np.concatenate([[0], np.abs(np.diff(x, axis=0)).mean((1, 2))]) if len(x) > 1 else np.zeros(1)
        caras = vision.pista(p)
        n = max(1, len(vision.caras(p)))
        sale |= {"ancho": d["ancho"], "alto": d["alto"], "fps": d["fps"], "hdr": d["hdr"], "luz": round(float(luz.mean()), 1), "contraste": round(float(x.std((1, 2)).mean()), 1), "nitidez": round(float(np.median(lap)), 2), "movimiento": round(float(mueve.mean()), 2), "temblor": 0.0 if medios.es_foto(p) else pulso.temblor(p),
                 "cara": {"rato": round(len(caras) / n, 2), "x": round(float(np.median([c[1] for c in caras])), 2), "y": round(float(np.median([c[2] for c in caras])), 2), "alto": round(float(np.median([c[3] for c in caras])), 2), "cuantas": max(1, vision.cuantas(p))} if caras else None}
        # Los trozos que más valen: nítidos, con luz y en los que pasa algo
        if len(x) > v * 2:
            lado = v * 2
            suma = lambda y: np.convolve(y, np.ones(lado), "valid") / lado
            q = suma(np.clip(mueve, 0, 14)) / 6 + suma(lap / (np.percentile(lap, 90) + 1e-3)) - 1.5 * (suma(luz) < 28) - 1.0 * (suma(luz) > 235)
            buenos: list[int] = []
            for i in np.argsort(-q):
                if len(buenos) >= max(3, min(12, int(d["dura"] / 8))):
                    break
                if all(abs(i - j) >= lado * 1.2 for j in buenos):
                    buenos.append(int(i))
            sale["buenos"] = [[round(i / v, 2), round(min(d["dura"], (i + lado) / v), 2)] for i in sorted(buenos)]
            corta = np.flatnonzero((mueve > 26) & (mueve > 4 * (np.median(mueve) + 1)))
            sale["cortes"] = len(corta)
    escribe(s, sale)
    return sale


def tamano(a: dict) -> str:
    """Cómo de cerca está la persona."""
    c = a.get("cara")
    if not c or c["rato"] < 0.15:
        return "sin cara"
    return "primerísimo plano" if c["alto"] > 0.42 else "primer plano" if c["alto"] > 0.24 else "plano medio" if c["alto"] > 0.12 else "plano general"


def pegas(p: Path, a: dict) -> list[str]:
    """Lo que un editor le diría a quien ha grabado."""
    if not a.get("video"):
        return []
    s = []
    if a["luz"] < 48:
        s.append("muy oscuro")
    if a["luz"] > 205:
        s.append("quemado")
    if a["nitidez"] < 3.2 and a["contraste"] > 25:
        s.append("borroso")
    if min(a["ancho"], a["alto"]) < 700:
        s.append("poca resolución")
    if a.get("temblor", 0) > pulso.MOLESTA:
        s.append("tiembla: «estabilizar»")
    return s


def golpes(p: Path, cuantos: int = 6) -> list[float]:
    """Sonidos secos (clics, golpes, encajes): sirven para cortar o poner un texto justo ahí."""
    if not medios.datos(p)["audio"]:
        return []
    x = np.abs(medios.sonido(p, sr=8000, canales=1)[:, 0])
    n = 160
    if len(x) < n * 5:
        return []
    e = x[: len(x) // n * n].reshape(-1, n).max(1)
    sube = np.diff(e, prepend=e[0])
    salen: list[int] = []
    for i in np.argsort(-sube):
        if sube[i] < 0.08 or len(salen) >= cuantos:
            break
        if all(abs(i - j) > 15 for j in salen):
            salen.append(int(i))
    return sorted(round(i * n / 8000, 2) for i in salen)


def tira(p: Path, de: float, a: float, sale: Path, fotos: int = 10) -> Path:
    """Fotogramas, onda y palabras de un tramo: para decidir un corte al milímetro."""
    ancho, alto = 1600, 250
    a = min(a, medios.datos(p)["dura"])
    if a - de < 0.1:
        raise Fallo("El tramo es demasiado corto o está fuera del clip")
    ts = np.linspace(de, max(de, a - 0.04), fotos)
    with ThreadPoolExecutor(4) as ex:
        ims = list(ex.map(lambda t: foto(p, t, alto), ts))
    hoja = Image.new("RGB", (ancho, alto + 230), FONDO)
    d = ImageDraw.Draw(hoja)
    paso = ancho / fotos
    for i, (im, t) in enumerate(zip(ims, ts)):
        im = ImageOps.fit(im, (int(paso) - 4, alto)) if im.width > paso else im
        hoja.paste(im, (int(i * paso), 0))
        d.text((int(i * paso) + 6, 4), f"{t:.2f}", font=letra(20), fill=VIVO, stroke_width=3, stroke_fill="black")
    x = lambda t: (t - de) / (a - de) * ancho
    if medios.datos(p)["audio"]:
        s = np.abs(medios.sonido(p, de, a, canales=1)[:, 0])
        n = max(1, len(s) // ancho)
        e = s[: len(s) // n * n].reshape(-1, n).max(1)
        e = e / (e.max() or 1)
        for i, v in enumerate(e[:ancho]):
            d.line([(i, alto + 70 - 55 * v), (i, alto + 70 + 55 * v)], fill=SUAVE)
        for i, w in enumerate(w for w in transcribe(p) if w["fin"] > de and w["en"] < a):
            y = alto + 138 + (i % 3) * 28
            d.line([(x(w["en"]), alto + 10), (x(w["en"]), y)], fill="#555")
            d.text((x(w["en"]) + 3, y), f"{w['t']} {w['en']:.2f}", font=letra(20), fill=TINTA)
    sale.parent.mkdir(parents=True, exist_ok=True)
    hoja.save(sale)
    return sale


def ficha_figura(p: Path) -> dict:
    """Qué trae dentro un modelo en 3D: {variantes: [colores que se pueden pedir], materiales: [partes que se pueden pintar]}."""
    if p.suffix.lower() != ".glb":
        return {"variantes": [], "materiales": ["todo"]}
    try:
        with open(p, "rb") as f:
            b = f.read(20)
            g = json.loads(f.read(struct.unpack("<I", b[12:16])[0])) if b[:4] == b"glTF" else {}
    except (OSError, ValueError, struct.error):
        g = {}
    return {"variantes": [v.get("name", "") for v in g.get("extensions", {}).get("KHR_materials_variants", {}).get("variants", [])], "materiales": list(dict.fromkeys(m["name"] for m in g.get("materials", []) if m.get("name")))}


VUELTA = ((-90, 8, "gira -90"), (0, 8, "gira 0"), (90, 8, "gira 90"), (180, 8, "gira 180"), (0, 80, "sube 80"))


def hoja_figura(video: str, p: Path) -> Path:
    """El modelo por todos los lados y en todos sus colores: así se sabe qué gira hay que poner para enseñar cada cara."""
    from . import montar
    ficha = ficha_figura(p)
    s = sitio().trabajo / "figuras" / f"{p.stem}_{huella(3, huella_archivo(p))}.jpg"
    if s.exists():
        return s
    vistas = [({"gira": g, "sube": y}, que) for g, y, que in VUELTA] + [({"gira": 60, "sube": 14, "variante": v}, f"variante {v}") for v in ficha["variantes"][:7]]
    m = {"_obra": "figuras", "formato": "1:1", "estilo": {"id": "escaparate", "paleta": "claro", "siempre": False}, "musica": False, "subtitulos": False, "efectos": False,
         "planos": [{"escena": {"tipo": "producto3d", "modelo": p.name, "vel": 0, "ya": True, "calidad": 0.5, **v}, "dura": 0.5, "entra": "corte"} for v, _ in vistas]}
    ims = [Image.open(x).convert("RGB") for x in montar.foto(video, [0.5 * k + 0.25 for k in range(len(vistas))], 540, m, donde="figura")]
    n, cols = 300, min(5, len(ims))
    hoja = Image.new("RGB", (cols * (n + 6), -(-len(ims) // cols) * (n + 34)), FONDO)
    d = ImageDraw.Draw(hoja)
    for i, (im, (_, que)) in enumerate(zip(ims, vistas)):
        hoja.paste(im.resize((n, n)), (i % cols * (n + 6), i // cols * (n + 34) + 28))
        d.text((i % cols * (n + 6) + 4, i // cols * (n + 34) + 3), que, font=letra(19), fill=VIVO)
    s.parent.mkdir(parents=True, exist_ok=True)
    ims[len(VUELTA) if ficha["variantes"] else 1].resize((360, 360)).save(s.with_suffix(".mini.jpg"), quality=86)
    hoja.save(s, quality=88)
    return s


def material(video: str) -> Path | None:
    """El índice de lo que hay: material.md para leer y material*.png para mirar."""
    codigo = codigo_de(video)
    hay, en3d = medios.buenos(codigo), figuras(codigo)
    if not hay and not en3d:
        di(f"{codigo}: todavía no hay clips.")
        return None
    obra = sitio().obra(codigo)
    obra.mkdir(parents=True, exist_ok=True)
    for vieja in obra.glob("material*"):
        vieja.unlink()
    lineas, filas = [f"# Material de {codigo}", ""], []
    with ThreadPoolExecutor(2) as ex:
        analisis = list(ex.map(analiza, hay))
    from . import charla, juntos
    for g in juntos.grupos(codigo):
        otras = [x["nombre"] for x in g["clips"] if x["video"] and x["nombre"] != g["base"]]
        lineas += [f"**Grabados a la vez**: {', '.join(x['nombre'] for x in g['clips'])}. Corta por `{g['base']}`."
                   + (f" Donde mejor se oye es en `{g['micro']}`: pon `\"micro\": \"{g['micro']}\"` en el montaje y se oirá ese en todos los planos." if g["micro"] != g["base"] else "")
                   + (f" Para ver el mismo instante desde otra cámara: `\"tapa\": {{\"clip\": \"{otras[0]}\"}}`, sin `de`." if otras else ""), ""]
    miralos = []
    for f in en3d:
        x = ficha_figura(f)
        miralos.append(hoja_figura(codigo, f))
        lineas += [f"## {f.name}", f"Modelo en 3D: se enseña con la pieza `producto3d` (`vc piezas producto3d`). Por todos los lados, en {nombra(miralos[-1])}."]
        lineas += [f"- Colores que trae: {', '.join(x['variantes'])}. Se piden con `\"variante\": \"{x['variantes'][0]}\"`, y dentro de `pasos` cambia de uno a otro mientras gira."] if x["variantes"] else []
        lineas += [f"- Partes que se pueden pintar: {', '.join(x['materiales'][:12])}. Con `\"variante\": {{\"{x['materiales'][0]}\": \"#color\"}}`.", ""] if x["materiales"] else [""]
    for f, a in zip(hay, analisis):
        lineas.append(f"## {f.name}")
        if medios.es_foto(f):
            lineas += [f"Foto {a['ancho']}×{a['alto']}{' con fondo transparente' if medios.transparente(f) else ''}. {tamano(a).capitalize()}.", ""]
            filas.append((f, [0]))
            continue
        ws = transcribe(f) if a["audio"] else []
        if not a["video"]:
            lineas.append(f"Solo sonido, {a['dura']:.1f} s.")
        else:
            forma = "vertical" if a["alto"] > a["ancho"] else "horizontal" if a["ancho"] > a["alto"] else "cuadrado"
            c = a.get("cara")
            lineas.append(f"{a['dura']:.1f} s · {a['ancho']}×{a['alto']} {forma} · {a['fps']:g} fps{' · HDR' if a['hdr'] else ''}{'' if a['audio'] else ' · sin sonido'} · {tamano(a)}"
                          + (f" (cara en x {c['x']:g}, y {c['y']:g}; sale el {c['rato'] * 100:.0f} % del rato{', hasta ' + str(c['cuantas']) + ' personas' if c['cuantas'] > 1 else ''})" if c and c["rato"] >= 0.15 else ""))
            q = pegas(f, a)
            if len(ws) > 12 and sum("duda" in w for w in ws) > 0.12 * len(ws):
                q.append("se oye mal: lo que hay escrito puede no ser lo que dice, así que no montes nada que dependa de una frase con (?) sin comprobarla")
            if q:
                lineas.append(f"- Ojo: {', '.join(q)}")
            gente = vision.a_la_vez(f) if c and c["cuantas"] > 1 else []
            if len(gente) > 1:
                lineas.append(f"- Se ven {len(gente)} personas, de izquierda a derecha: " + ", ".join(f"{g['n']} (x {g['x']:.2f})" for g in gente) + '. Para ir a una: `"encuadre": {"sigue": 2, "zoom": 1.4}`')
            n = 6 if a["dura"] < 120 else 24
            filas += [(f, [a["dura"] * k for k in np.linspace(0.02, 0.98, n)][i : i + 6]) for i in range(0, n, 6)]
        fr = habla.frases(ws)
        fuera = {}
        if any("duda" in w for w in ws):
            lineas.append("- Lo que lleva (?) no se oye claro: mira por el sentido de la frase si está bien escrito y, si no, corrígelo en `subtitulos.corrige`.")
        for x in habla.tropiezos(ws):
            if x["que"] == "repetida":
                fuera |= {k: "toma repetida: la buena es la de después" for k in range(x["i"], x["j"])}
        fuera |= {k: "a medias: el clip corta la frase y no se entiende" for k in habla.a_medias_(ws, a["dura"])}
        if len(fr) > 160:
            from . import largo
            lineas += [f"- Habla mucho rato ({len(fr)} frases). Está todo en `{nombra(largo.indice(codigo, f))}`."]
        elif fr and a["video"] and a["dura"] < 900 and (q := charla.mira(codigo, f)):
            from . import canal, quien
            llama = {int(k): f" ({v})" for k, v in (canal.ficha(codigo).get("voces") or {}).items()}
            suya = {v: (c["ruta"].name, p) for c in reversed(q["camaras"]) for v, p in c["voz"].items()}
            lineas.append("- Es una conversación: " + "; ".join(f"la voz {v}{llama.get(v, '')} es la persona {suya[v][1]} de `{suya[v][0]}`" if v in suya else f"a la voz {v}{llama.get(v, '')} no se la ve" for v in sorted(q["voces"])) + ". Pon `quien` en cada plano para que sus subtítulos lleven su color.")
            lineas += [f"- [{x[0]['en']:.2f}–{x[-1]['fin']:.2f}] **{x[0]['q']}:** {habla.con_dudas(x)}" for x in quien.frases(charla.palabras(q))]
        elif fr:
            lineas += [f"- [{x['en']:.2f}–{x['fin']:.2f}] {habla.con_dudas(ws[x['i'] : x['j']])}{'  ← ' + fuera[x['i']] if x['i'] in fuera else ''}" for x in fr]
        else:
            if a["video"] and a.get("buenos"):
                lineas.append("- Nadie habla. Los mejores trozos: " + ", ".join(f"{x:g}–{y:g}" for x, y in a["buenos"][:6]) + " s")
            if g := golpes(f):
                lineas.append(f"- Sonidos secos en: {', '.join(map(str, g))} s")
        lineas.append("")
    (obra / "material.md").write_text("\n".join(lineas), "utf-8")
    alto, hojas = 200, []
    for k in range(0, min(len(filas), 48), 8):
        tanda = filas[k : k + 8]
        hoja = Image.new("RGB", (1500, len(tanda) * (alto + 34)), FONDO)
        d = ImageDraw.Draw(hoja)
        for j, (f, ts) in enumerate(tanda):
            y = j * (alto + 34)
            d.text((8, y + 4), f.name, font=letra(22), fill=VIVO)
            with ThreadPoolExecutor(4) as ex:
                ims = list(ex.map(lambda t: foto(f, t, alto), ts))
            x = 0
            for im, t in zip(ims, ts):
                im.thumbnail((246, alto))
                hoja.paste(im, (x, y + 32))
                d.text((x + 5, y + 34), f"{t:.1f}", font=letra(18), fill=TINTA, stroke_width=3, stroke_fill="black")
                x += 250
        s = obra / f"material{'' if k == 0 else '_' + str(k // 8 + 1)}.png"
        hoja.save(s)
        hojas.append(s)
    di(f"{len(hay) + len(en3d)} archivos. Lee {nombra(obra / 'material.md')} y mira {', '.join(map(nombra, hojas + miralos)) or '(no hay imágenes)'}")
    return obra / "material.md"


def hoja_revision(video: Path, tiempos: list[tuple[float, str]], sale: Path, cols: int = 8) -> Path:
    d = medios.datos(video)
    h = 356 if d["alto"] >= d["ancho"] else 200
    w = max(60, round(h * d["ancho"] / d["alto"]))
    with ThreadPoolExecutor(4) as ex:
        ims = list(ex.map(lambda x: foto(video, x[0], h), tiempos))
    hoja = Image.new("RGB", (cols * (w + 6), -(-len(tiempos) // cols) * (h + 30)), FONDO)
    d = ImageDraw.Draw(hoja)
    for i, (im, (t, nota)) in enumerate(zip(ims, tiempos)):
        x, y = i % cols * (w + 6), i // cols * (h + 30)
        hoja.paste(im, (x, y + 26))
        d.text((x + 3, y + 2), f"{t:.2f} {nota}", font=letra(18), fill=VIVO if nota.startswith("corte") else TINTA)
    hoja.save(sale)
    return sale
