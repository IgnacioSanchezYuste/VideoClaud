"""Las órdenes de `vc`: lo que usa la IA para editar, y cualquiera desde una terminal."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

from .comun import APP, FORMATOS, Fallo, avance, aviso, busca, calla, carpeta, codigo_de, di, dos, escribe, extension, huella, lee, nombra, sitio, usa


# ---------------------------------------------------------------- lo que hace falta tener instalado
def preparar(baja: bool = True) -> int:
    import subprocess
    mal = 0

    def linea(ok, que, arreglo=""):
        nonlocal mal
        mal += not ok
        di(("✓ " if ok else "✗ ") + que + ("" if ok else f" → {arreglo}"))
    for x in ("ffmpeg", "ffprobe", "node"):
        linea(bool(shutil.which(x)), x, dos(f"instala {x}", f"install {x}"))
    prueba, resto = ([sys.executable, "-c", f"import {x}"] for x in ("numpy, PIL, sherpa_onnx", "onnxruntime, pi_heif"))
    ok = subprocess.run(prueba, capture_output=True).returncode == 0
    if not ok or subprocess.run(resto, capture_output=True).returncode:
        di(dos("Instalando lo que falta de Python…", "Installing the missing Python packages…"))
        subprocess.run([sys.executable, str(APP / "editor/instalar.py")], check=False)
        ok = subprocess.run(prueba, capture_output=True).returncode == 0
    linea(ok, "Python: numpy, pillow, sherpa-onnx", "pip install -r editor/requisitos.txt")
    if not (APP / "node_modules/playwright").exists() and shutil.which("npm"):
        di(dos("Instalando lo que falta para dibujar…", "Installing what's needed to draw…"))
        calla([shutil.which("npm"), "install", "--no-audit", "--no-fund"], cwd=APP)
    p = calla(["node", APP / "editor/capa/navegador.mjs"], cwd=APP) if shutil.which("node") else None
    linea(p is not None and p.returncode == 0, dos("navegador para dibujar", "browser to draw with"), dos("ten instalado Edge o Chrome, o ejecuta: npx playwright install chromium", "install Edge or Chrome, or run: npx playwright install chromium"))
    if baja and ok:
        from . import quien, texto, vision
        for que, f in ((dos("modelo que distingue las voces", "voice model"), quien._modelos), (dos("modelo que entiende la voz", "speech model"), texto.modelo), (dos("modelo que ve las caras", "face model"), lambda: all([vision.modelo(m) for m in ("blaze_face_full_range.tflite", "face_landmarker.task")]))):
            try:
                linea(bool(f()), que)
            except Fallo as e:
                linea(False, que, str(e))
    return mal


# ---------------------------------------------------------------- enseñar cosas
def comprobar(video: str) -> None:
    """La línea de tiempo en texto: qué hay en cada segundo. Falla si algo del montaje está mal, sin renderizar nada."""
    from . import habla, mezcla, montar
    mal = mal_escrito(video)
    try:
        c = montar.compone(video)
    except Fallo as f:
        raise Fallo("\n  ".join(["Hay que arreglar esto en montaje.json:", *dict.fromkeys([*mal, str(f)])]) if mal else str(f))
    est, mu = c["estilo"], mezcla.musica_de(c)
    di(f"{c['codigo']} · {c['total']:.2f} s · {c['formato']} · estilo {est['id']} · {len(c['planos'])} planos · música: {(mu.get('genero') or mu.get('archivo')) if mu else 'no'}")
    fila = lambda e: (" · ".join(str(e[k]).replace("\n", " / ")[:70] for k in ("texto", "titulo", "numero", "nombre", "hasta") if isinstance(e.get(k), (str, int, float))) or ", ".join(k for k in e if k not in ("tipo", "en", "dura", "o", "h", "capa")))[:110]
    for p in c["planos"]:
        o = p.get("oye")
        que = f"escena {p['escena']['tipo']}: {fila(p['escena'])}" if "escena" in p else f"foto {Path(p['ruta']).name}" if "imagen" in p else f"clip {Path(p['ruta']).name} {p['de']:g}–{p['a']:g}"
        mas = [f"{k} {json.dumps(p[k], ensure_ascii=False)}" for k in ("velocidad", "encuadre", "marco", "persona") if p.get(k) not in (None, 1, {})] + ([f"se oye {o['ruta'].name} {o['de']:g}–{o['a']:g}"] if o else [])
        di(f"{p['n']:3d}  {p['en']:6.2f}–{p['fin']:.2f}  {('→' + p['entra']['tipo'] + ' ') if p.get('entra') else ''}{que}{'  ' + ' · '.join(mas) if mas else ''}")
        for e in sorted((e for e in c["elementos"] if e.get("o") and p["en"] - 1e-6 <= e["en"] < p["fin"] - 1e-6), key=lambda e: e["en"]):
            di(f"        {e['en']:6.2f}–{e['en'] + e['dura']:.2f}  {e['tipo']}{' (detrás)' if e.get('detras') else ''}: {fila(e)}")
        if d := [w["t"] for w in c["ws"] if p["en"] - 0.02 <= w["en"] < p["fin"] - 0.02]:
            di(f"        dice: {' '.join(d)}")
    for s in c["sonidos"]:
        di(f"  ♪ {s['en']:6.2f}  {s.get('sonido') or s.get('archivo')}")
    t = c["m"].get("subtitulos")
    if isinstance(t, dict) and t.get("traduce"):
        for f in habla.traducido(c["ws"], t["traduce"])[1]:
            di(f"  ! sin traducir, {f['en']:.1f} s: {f['t']}")
    elif otro := habla.en_otro_idioma(c["ws"], c["m"].get("idioma", "es")):
        di(f"  ! Se habla en {'inglés' if otro == 'en' else 'español'} y el vídeo es en {'español' if otro == 'en' else 'inglés'}: traduce los subtítulos con `subtitulos.traduce` (vc guia traducir)")
    if mal:
        raise Fallo("\n  ".join(["Hay que arreglar esto en montaje.json:", *mal]))


def mal_escrito(video: str) -> list[str]:
    from . import estilos, montar
    from .repaso import repasa
    m = lee(carpeta(video) / "montaje.json", {})
    try:
        propias = montar.codigo_propio(carpeta(video), estilos.resuelve(m.get("estilo"), lee(sitio().raiz / "marca.json", {})))
        return repasa(m, propias)
    except (Fallo, TypeError, AttributeError, KeyError, ValueError):  # algo más gordo: lo dirá `compone`
        return []


def fotos(video: str, tiempos: list[float], ancho: int = 0) -> Path:
    """Unos cuantos instantes ya montados, juntos en una imagen. Cuantos menos, más grandes."""
    from PIL import Image, ImageDraw
    from . import montar
    from .vistas import letra
    fs = montar.foto(video, tiempos)
    ims = [Image.open(f).convert("RGB") for f in fs]
    tumbado = ims[0].width > ims[0].height
    w = ancho or ((780, 510, 510) if tumbado else (540, 360, 270))[(len(ims) > 2) + (len(ims) > 4)]
    h = round(w * ims[0].height / ims[0].width)
    cols = min(len(ims), 3 if tumbado else 6)
    hoja = Image.new("RGB", (cols * (w + 6), -(-len(ims) // cols) * (h + 30)), "#141416")
    d = ImageDraw.Draw(hoja)
    for i, (im, f) in enumerate(zip(ims, fs)):
        x, y = i % cols * (w + 6), i // cols * (h + 30)
        hoja.paste(im.resize((w, h), Image.LANCZOS), (x, y + 26))
        d.text((x + 3, y + 2), f"{float(f.stem):.2f}", font=letra(18), fill="#FF7A45")
    s = fs[0].parent.with_suffix(".jpg")
    hoja.save(s, quality=90)
    di(f"Míralas: {nombra(s)}")
    return s


def piezas(que: str | None) -> None:
    from .montar import _catalogo
    cat = _catalogo()
    grupos = cat["_grupos"]
    if que in cat and que[0] != "_":
        p = cat[que]
        di(f"{que}: {p['que']['es']}")
        for k, v in p["campos"].items():
            di(f"  {k}: {v}")
        di("  Ejemplo: " + json.dumps({"tipo": que, **p["ejemplo"]}, ensure_ascii=False))
        di("  Además valen los campos de todas: vc piezas comunes")
        return
    if que == "comunes":
        for k, v in cat["_comunes"].items():
            di(f"  {k}: {v}")
        return
    if que and que not in grupos:
        from .montar import CLAVES, CLAVES_PLANO
        if que in CLAVES or que in CLAVES_PLANO:
            raise Fallo(f"«{que}» no es una pieza, es un campo del montaje: vc guia montaje")
        raise Fallo(f"No hay pieza ni grupo «{que}». Grupos: {', '.join(grupos)}")
    for g in ([que] if que else grupos):
        di(f"\n{grupos[g][0]}")
        for k, v in cat.items():
            if k[0] != "_" and v["g"] == g:
                di(f"  {k:16} {v['que']['es']}")
    di("\nDetalle de una: vc piezas titular. Tipos: t texto, n número, b sí/no, c color, m archivo, P punto [x, y], L lista; ! obligatorio")


def ver_estilos(id_: str | None) -> None:
    from . import estilos
    if id_:
        e = estilos.lee_estilo(id_)
        di(f"{e['id']}: {e['nombre']['es']}. {e['lema']['es']}\nPaletas: {', '.join(e['paletas'])} · música {e['musica'].get('genero')} · voz {e.get('voz')} · plano máximo {e.get('ritmo', {}).get('plano_max')} s · algo nuevo cada {e.get('ritmo', {}).get('algo_cada')} s\n")
        for d in e["carpetas"]:
            if (d / "guia.md").exists():
                di((d / "guia.md").read_text("utf-8"))
        return
    for e in estilos.todos():
        di(f"{e['id']:12} [{e.get('grupo', 'propio')}] {e['nombre']['es']}: {e['lema']['es']}")
    di("Cómo se edita en uno: vc estilos impacto")


def sonidos(que: str | None) -> None:
    from . import efectos
    d = efectos.catalogo()
    b = (que or "").lower()
    for k, v in d.items():
        if b in k or b in json.dumps(v, ensure_ascii=False).lower():
            di(f"  {k:30} {v['d']:.1f} s  {v['que']} Para: {v.get('para', '')}")


def iconos(que: str) -> None:
    d = lee(APP / "editor/banco/iconos/iconos.json")
    b = que.lower()
    hay = [k for k, v in d.items() if b in k or b in v[1]]
    di(", ".join(hay[:80]) or f"No hay ninguno con «{que}» (se buscan en inglés)")


def pregunta(texto: str, opciones: list[str], espera: float = 560) -> str:
    """Una tarjeta en la app para la persona. Devuelve lo que contesta, o que decidas tú si no hay nadie."""
    d = sitio().trabajo / "preguntas"
    d.mkdir(parents=True, exist_ok=True)
    vivo = lee(sitio().trabajo / "app.json", {})
    if time.time() - vivo.get("latido", 0) > 15:
        return "Ahora no hay nadie delante: decide tú con lo que sabes, y dilo al acabar."
    f = d / f"{time.time_ns()}.json"
    escribe(f, {"id": f.stem, "texto": texto, "opciones": opciones, "video": os.environ.get("VC_VIDEO"), "en": time.time()})
    fin = time.time() + espera
    try:
        while time.time() < fin:
            if (r := lee(f, {}).get("respuesta")) is not None:
                return f"Ha contestado: {r}"
            time.sleep(0.5)
        return "No ha contestado: decide tú con lo que sabes, y dilo al acabar."
    finally:
        f.unlink(missing_ok=True)


def estado() -> None:
    from . import canal
    from .comun import carpetas
    p = canal.perfil()
    di(f"Canal: {p['nombre'] or sitio().canal}")
    for d in carpetas():
        f = canal.ficha(d.name)
        e = canal.estado(f["id"])
        di(f"  {f['id']} {e:10} {f['titulo']}" + (f"  (en espera hasta: {f['espera']})" if f.get("espera") and e in ("idea", "guion", "grabado") else ""))


# ---------------------------------------------------------------- las órdenes
def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="vc", description="Edita vídeos. Para empezar: vc app")
    p.add_argument("--taller", type=Path, help="otra carpeta de trabajo")
    p.add_argument("--canal", help="otro canal")
    s = p.add_subparsers(dest="orden", metavar="orden")

    def orden(nombre, ayuda, *args, video=True):
        x = s.add_parser(nombre, help=ayuda, description=ayuda)
        if video:
            x.add_argument("video", help="V001, V002… (vale V1)")
        for a in args:
            nombres, k = (a, {}) if isinstance(a, str) else a
            x.add_argument(*nombres.split(), **k)
        return x
    si, num = {"action": "store_true"}, {"type": float}
    orden("app", "abre la app", ("--callado", si), ("--puerto", {"type": int}), video=False)
    orden("preparar", "comprueba (e instala) lo que hace falta", video=False)
    orden("actualiza", "pone la última versión del programa", video=False)
    orden("estado", "en qué punto está cada vídeo", video=False)
    orden("contexto", "lo que hay que saber antes de editar: canal, marca, gustos y encargo", ("video", {"nargs": "?"}), video=False)
    orden("guia", "las guías del oficio: editar, jugadas, ganchos, guion… (sin nada, la lista)", ("tema", {"nargs": "?"}), ("detalle", {"nargs": "?"}), video=False)
    orden("material", "qué hay en los clips: lo que se dice, lo que se ve y hojas de fotogramas")
    orden("ver", "un tramo de un clip al detalle: fotogramas, onda y palabras", ("clip", {"nargs": "?"}), ("--de", {"type": float, "default": 0}), ("--a", num))
    orden("buscar", "dónde se dice algo en los clips", "que")
    orden("largo", "índice de un vídeo largo y los trozos que prometen", ("clip", {"nargs": "?"}))
    orden("sacar", 'crea cortos a partir de trozos: \'[{"de": 12.4, "a": 48.0, "titulo": "…", "gancho": "…"}]\' (o un archivo .json)', "trozos", ("--estilo", {}))
    orden("borrador", "un primer montaje automático, limpio y con estilo", ("--estilo", {}), ("--pisa", si))
    orden("limpiar", "quita silencios, muletillas, tartamudeos y tomas repetidas del montaje", ("--que", {"default": "silencio,muletilla,tartamudeo,repetida"}), ("--silencio", {"type": float, "default": 0.35}), ("--prueba", si))
    orden("tocar", 'cambia el montaje sin romper lo que cuelga de cada plano: \'{"que": "corta", "t": 3.2}\'', "cambio")
    orden("comprobar", "la línea de tiempo en texto; falla si algo está mal")
    orden("frases", "lo que se dice en el vídeo ya montado, frase a frase y con su segundo")
    orden("foto", "cómo queda en unos segundos concretos, sin hacer el vídeo", ("tiempos", {"nargs": "+", "type": float}))
    orden("montar", "hace el vídeo", ("--rapido", si), ("--formato", {"choices": list(FORMATOS)}))
    orden("revisar", "control de calidad, hojas para mirarlo y alguien que lo ve sin saber nada", ("--rapido", si), ("--fuera", si), ("--siempre", si))
    orden("portada", "saca la portada", ("--en", num), ("--texto", {}), ("--formato", {"choices": list(FORMATOS)}))
    orden("entregar", "final, revisión, portada, subtítulos y textos a publicar/", ("--formatos", {"help": "1:1,16:9…"}), ("--igual", {"action": "store_true", "help": "aunque la revisión encuentre fallos: solo si lo pide la persona"}))
    orden("subtitulos", "los subtítulos en un archivo aparte", ("--ext", {"choices": ["srt", "vtt"], "default": "srt"}))
    orden("paquete", "carpeta para seguir en Premiere, DaVinci o Final Cut")
    orden("carrusel", "láminas para pasar con el dedo, con el estilo del vídeo (y un PDF). Sin nada, las de carrusel.json o unas automáticas", ("--formato", {"choices": list(FORMATOS)}), ("--de-nuevo", {"action": "store_true", "dest": "nuevo", "help": "tira las que hay y saca otras automáticas"}))
    orden("audio", "el sonido del vídeo hecho, en un MP3")
    orden("nuevo", "crea un vídeo", "titulo", ("--tipo", {"default": "idea"}), ("--encargo", {"help": "JSON"}), video=False)
    orden("version", "otra versión de un vídeo con los mismos clips", "que", ("--titulo", {}), ("--idioma", {}), ("--formato", {"choices": list(FORMATOS)}))
    orden("piezas", "todo lo que se puede poner encima del vídeo; con sus nombres, los campos de cada una", ("que", {"nargs": "*"}), video=False)
    orden("estilos", "los estilos, o la guía de uno", ("id", {"nargs": "?"}), video=False)
    orden("sonidos", "efectos de sonido; se pueden buscar varios a la vez", ("que", {"nargs": "*"}), video=False)
    orden("iconos", "busca iconos (en inglés)", "que", video=False)
    orden("voces", "las voces que leen", video=False)
    orden("generos", "los géneros de música", video=False)
    orden("transiciones", "las transiciones", video=False)
    orden("archivo", "busca fotos y vídeos libres", "que", ("--tipo", {"choices": ["foto", "video"], "default": "foto"}), ("--forma", {"choices": ["vertical", "horizontal", "cuadrado"]}), ("--n", {"type": int, "default": 12}), video=False)
    orden("bajar", "baja a los clips algo encontrado con «archivo»", ("claves", {"nargs": "+"}))
    orden("referencia", "estudia un vídeo que gusta: ritmo, colores, voz y sonido", "archivo", video=False)
    orden("pregunta", "pregunta a la persona con una tarjeta en la app y espera la respuesta", "texto", ("opciones", {"nargs": "*"}), video=False)
    orden("recuerda", "apunta un gusto para siempre", "que", video=False)
    orden("publicado", "apunta que ya has subido tú un vídeo: vc publicado V001 tiktok https://www.instagram.com/reel/…", ("donde", {"nargs": "+"}))
    orden("numeros", "trae las estadísticas de las redes", video=False)
    mias = getattr(extension(), "MIAS", {}) if not (argv or sys.argv[1:])[:1] == ["--taller"] else {}
    for k, (ayuda, args, _) in mias.items():  # las del repo que lleva el editor dentro
        orden(k, ayuda, *args, video=False)
    a = p.parse_args(argv)
    if not a.orden:
        p.print_help()
        return 0
    if a.taller or a.canal or os.environ.get("VC_CANAL"):
        usa(a.taller, a.canal or os.environ.get("VC_CANAL"))
    elif c := next((x for x in (Path.cwd(), *Path.cwd().parents) if (x / "canal.json").exists() and x.parent.name == "canales"), None):
        usa(c.parent.parent, c.name)  # se está trabajando dentro de la carpeta de un canal
    try:
        return (mias[a.orden][2](a) if a.orden in mias else _haz(a)) or 0
    except BrokenPipeError:  # `vc estado | head`: quien leía ya se ha ido, y no es un error
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        return 0
    except Fallo as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1


def _json(x: str):
    try:
        return json.loads(Path(x).read_text("utf-8") if x.endswith(".json") and len(x) < 400 else x)
    except (OSError, ValueError) as e:
        raise Fallo(f"Eso no es JSON válido: {e}") from e


def _haz(a) -> int | None:
    from . import canal
    o = a.orden
    v = getattr(a, "video", None)
    if o == "ver" and not a.clip:  # `vc ver clip.mp4` a secas: el del vídeo en el que se está trabajando
        v, a.clip = os.environ.get("VC_VIDEO"), v
        if not v:
            raise Fallo(f"¿De qué vídeo? vc ver V001 {a.clip}")
    if o == "app":
        from estudio import servidor
        servidor.abre(a.callado, a.puerto)
    elif o == "actualiza":
        from . import version
        r = version.pon()
        di(f"✓ {r['version']}", *(f"\n  - {x}" for x in r["novedades"]), dos("\nCierra la app y ábrela otra vez.", "\nClose the app and open it again."))
    elif o == "preparar":
        return preparar()
    elif o == "estado":
        estado()
    elif o == "contexto":
        di(canal.contexto(v))
    elif o == "guia":
        from . import guias
        di(guias.guia(a.tema, a.detalle))
    elif o == "frases":
        from . import habla, montar
        ws = montar.compone(v)["ws"]
        for x in habla.frases(ws):
            di(f"[{x['en']:6.2f}–{x['fin']:6.2f}] {x['t']}")
        if not ws:
            di("No se dice nada")
    elif o == "material":
        from . import vistas
        vistas.material(v)
    elif o == "ver":
        from . import medios, vistas
        f = busca(v, a.clip)
        fin = a.a or medios.datos(f)["dura"]
        di("Míralo: " + nombra(vistas.tira(f, a.de, fin, sitio().obra(codigo_de(v)) / f"ver_{f.stem}_{a.de:g}-{fin:g}.png")))
    elif o == "buscar":
        from . import habla
        for x in habla.busca_en(v, a.que) or [None]:
            di(f"{x['clip']} {x['en']:.2f}–{x['fin']:.2f}: …{x['t']}…" if x else "No lo dice nadie")
    elif o == "largo":
        from . import largo, medios
        cs = [c for c in medios.buenos(v) if not medios.es_foto(c)]
        if not cs:
            raise Fallo("No hay ningún vídeo")
        c = busca(v, a.clip) if a.clip else max(cs, key=lambda c: medios.datos(c)["dura"])
        di(f"Léelo: {nombra(largo.indice(v, c))}")
    elif o == "sacar":
        from . import largo
        di("Creados: " + ", ".join(largo.saca(v, _json(a.trozos), a.estilo)))
    elif o == "borrador":
        from . import habla
        f = carpeta(v) / "montaje.json"
        if f.exists() and not a.pisa:
            raise Fallo(f"Ya hay un montaje en {nombra(f)}. Para empezar de cero: --pisa")
        escribe(f, habla.primer_corte(v, a.estilo))
        di(f"Hecho: {nombra(f)}")
        comprobar(v)
    elif o == "limpiar":
        from . import habla, montar, toques
        f = carpeta(v) / "montaje.json"
        m = lee(f)
        q = habla.limpieza(montar.compone(v, m), a.silencio)
        elegidos = [x for k in a.que.split(",") for x in q.get(k.strip(), [])]
        for k in q:
            di(f"{k}: {len(q[k])}" + (" → " + " · ".join(f"[{x['en']:.1f}] {x['t']}" for x in q[k][:12]) if q[k] else ""))
        if elegidos and not a.prueba:
            m2, _ = toques.haz(v, m, {"que": "tramos", "rangos": [[x["en"], x["fin"]] for x in elegidos]})
            escribe(f, m2)
            di(f"Quitados {len(elegidos)} trozos")
    elif o == "tocar":
        from . import toques
        f = carpeta(v) / "montaje.json"
        c = _json(a.cambio)
        m = lee(f)
        for x in c if isinstance(c, list) else [c]:
            m, marca = toques.haz(v, m, x)
        escribe(f, m)
        comprobar(v)
    elif o == "comprobar":
        comprobar(v)
    elif o == "foto":
        fotos(v, a.tiempos)
        for x in mal_escrito(v):
            aviso(x)
    elif o == "montar":
        from .montar import monta
        for x in mal_escrito(v):
            aviso(x)
        monta(v, a.rapido, formato=a.formato, avance=avance)
    elif o == "revisar":
        from . import revisar
        r = revisar.revisa(v, a.rapido, True if a.fuera else None, avance)
        revisar.cuenta(v, r)
        return 0 if r["ok"] or a.siempre else 2
    elif o == "portada":
        from .entrega import portada
        portada(v, a.en, a.texto, a.formato)
    elif o == "entregar":
        from .entrega import entrega
        entrega(v, a.formatos.split(",") if a.formatos else None, avance, a.igual)
    elif o == "subtitulos":
        from .entrega import subtitulos
        di(nombra(subtitulos(v, a.ext)))
    elif o == "paquete":
        from .entrega import paquete
        di(nombra(paquete(v, avance)))
    elif o == "carrusel":
        from . import carrusel
        carrusel.haz(v, carrusel.automatico(v) if a.nuevo else None, a.formato, avance)
    elif o == "audio":
        from .entrega import audio
        di(nombra(audio(v)))
    elif o == "nuevo":
        c = canal.nuevo(a.titulo, a.tipo, _json(a.encargo) if a.encargo else None)
        di(f"{c} en {nombra(carpeta(c))}")
    elif o == "version":
        c = canal.hermano(v, a.que, a.titulo, **{k: x for k, x in (("idioma", a.idioma), ("formato", a.formato)) if x})
        di(f"{c} en {nombra(carpeta(c))}")
    elif o == "piezas":
        for x in a.que or [None]:
            piezas(x)
    elif o == "estilos":
        ver_estilos(a.id)
    elif o == "sonidos":
        for x in a.que or [None]:
            sonidos(x)
    elif o == "iconos":
        iconos(a.que)
    elif o == "voces":
        from . import voz
        for k, x in voz.VOCES.items():
            di(f"  {k:8} {x[1]}")
    elif o == "generos":
        from .musica import GENEROS
        for k, x in GENEROS.items():
            di(f"  {k:12} {x['bpm'][0]}–{x['bpm'][1]} golpes por minuto  {x.get('que', '')}")
    elif o == "transiciones":
        from .montar import TRANSICIONES
        di(", ".join(f"{k} ({x:g} s)" for k, x in TRANSICIONES.items()) + ". Y «normal», «fuerte» y «suave», que son las del estilo")
    elif o == "archivo":
        from . import archivo
        r = archivo.busca(a.que, a.tipo, a.forma, a.n, paciencia=80)
        for x in r["resultados"][: a.n]:
            di(f"{x['clave']}  {x['ancho']}×{x['alto']}{' · ' + str(x['dura']) + ' s' if x.get('dura') else ''} · {x['titulo'][:80]} · {x['autor'][:40]} · {x['licencia']}{' (hay que citar)' if x['obliga'] else ''}")
        for k, x in r["fallos"].items():
            di(f"  {k}: {x}")
        if r["resultados"]:
            di("Míralas antes de elegir: " + nombra(hoja_archivo(r["resultados"][: a.n])))
    elif o == "bajar":
        from . import archivo
        for k in a.claves:
            di(nombra(archivo.baja(v, k)))
    elif o == "referencia":
        from . import referencia
        f = Path(a.archivo)
        if not (f := f if f.exists() else sitio().raiz / a.archivo).is_file():
            raise Fallo(dos(f"No encuentro el vídeo «{a.archivo}»", f"I can't find the video “{a.archivo}”"))
        di(referencia.cuenta(referencia.estudia(f)))
    elif o == "pregunta":
        di(pregunta(a.texto, a.opciones))
    elif o == "recuerda":
        canal.recuerda(a.que)
        di("Apuntado en conocimiento/gustos.md")
    elif o == "publicado":
        from . import redes
        if os.environ.get("VC_APP"):
            raise Fallo("Eso lo apunta la persona, con el botón de «Publicar»")
        di(f"{codigo_de(v)}, publicado en {', '.join(redes.publicado_en(v, a.donde))}")
    elif o == "numeros":
        from . import redes
        redes.ordena()
    return 0


def hoja_archivo(rs: list[dict]) -> Path:
    """Las miniaturas de una búsqueda, con su clave, para elegir mirando."""
    import io
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image, ImageDraw
    from .archivo import abre
    from .vistas import letra

    def una(x):
        try:
            with abre(x["mini"], paciencia=25) as r:
                im = Image.open(io.BytesIO(r.read(8 << 20))).convert("RGB")
                im.thumbnail((300, 220))
                return im
        except (OSError, ValueError, TypeError, AttributeError, Fallo):
            im = Image.new("RGB", (300, 220), "#333")
            ImageDraw.Draw(im).text((150, 110), dos("No se ha podido ver", "Could not be loaded"), font=letra(22), fill="#ddd", anchor="mm")
            return im
    with ThreadPoolExecutor(6) as ex:
        ims = list(ex.map(una, rs))
    hoja = Image.new("RGB", (5 * 306, -(-len(ims) // 5) * 252), "#141416")
    d = ImageDraw.Draw(hoja)
    for i, (im, x) in enumerate(zip(ims, rs)):
        hoja.paste(im, (i % 5 * 306, i // 5 * 252 + 28))
        d.text((i % 5 * 306 + 4, i // 5 * 252 + 3), x["clave"], font=letra(18), fill="#FF7A45")
    s = sitio().trabajo / f"archivo_{huella([x['clave'] for x in rs])}.jpg"
    hoja.save(s, quality=88)
    return s
