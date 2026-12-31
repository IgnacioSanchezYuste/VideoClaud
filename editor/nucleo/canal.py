"""El canal (quién eres, para quién, cómo suenas, qué aspecto tienes) y la ficha de cada vídeo, con lo que has pedido.

    canales/<canal>/canal.json    tu perfil              canales/<canal>/marca.json   logo, colores, voz
    canales/<canal>/conocimiento/ lo que se va aprendiendo de ti, de tu público y de tu tema
    canales/<canal>/videos/V001-titulo/{video,guion,montaje,publicacion,notas}.json y clips/
"""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import threading
from pathlib import Path

from . import comun, estilos
from .comun import APP, FIGURA, FORMATOS, Fallo, carpeta, carpetas, clips, codigo_de, dos, escribe, figuras, huella, lee, limpia_nombre, mueve, nombra, sitio, usa

_cerrojo = threading.RLock()
REDES = {"tiktok": "TikTok", "instagram": "Instagram", "youtube": "YouTube", "facebook": "Facebook", "linkedin": "LinkedIn", "twitter": "X", "threads": "Threads", "pinterest": "Pinterest"}
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
TIPOS = {"clips": "ya ha grabado y quiere que se monte", "idea": "tiene una idea y hay que escribir el guion para que lo grabe", "ia": "no graba nada: se hace entero con voz de IA, gráficos, fotos y vídeos de archivo",
         "largo": "tiene un vídeo largo y quiere sacarle vídeos cortos", "copia": "quiere uno con el estilo de otro que ha dejado como referencia"}

# clave: (tipo, opciones, valor de serie). Los nombres que ve la gente los pone la app en su idioma
PERFIL = {
    "nombre": ("t", None, ""), "idioma": ("uno", ["es", "en", "pt", "fr", "it", "de", "ca"], "es"), "que": ("t", None, ""), "nicho": ("t", None, ""), "publico": ("t", None, ""),
    "tono": ("varios", ["cercano", "experto", "divertido", "elegante", "directo", "emotivo", "provocador", "tranquilo"], []), "objetivo": ("uno", ["seguidores", "ventas", "clientes", "comunidad", "marca", "ensenar"], "seguidores"),
    "redes": ("dict", None, {}), "web": ("t", None, ""), "sale": ("uno", ["cara", "voz", "manos", "nada"], "cara"), "equipo": ("varios", ["movil", "camara", "tripode", "micro", "foco", "pantalla", "ayuda"], []),
    "dias": ("varios", DIAS, []), "ritmo": ("n", None, 3), "nunca": ("t", None, ""), "gustan": ("t", None, ""), "cta": ("t", None, ""), "formato": ("uno", list(FORMATOS), "9:16"), "duracion": ("n", None, 40), "estilos": ("lista", None, []),
    "auto.preguntar": ("si", None, True), "auto.montar": ("si", None, False), "auto.ideas": ("si", None, False), "auto.dia": ("uno", DIAS, "lunes"), "auto.numeros": ("si", None, True), "auto.hora": ("t", None, "20:00"), "auto.copia": ("si", None, False),
}
MARCA = {"nombre", "usuario", "web", "logo", "logo_claro", "color", "color2", "voz", "idioma", "lema", "fuentes", "paleta"}
ENCARGO = {"cuenta", "objetivo", "publico", "formato", "duracion", "estilo", "paleta", "ritmo", "voz", "musica", "subtitulos", "cta", "incluye", "evita", "referencia", "propuesta", "cuantos", "idioma", "fuente", "gancho", "forma", "serie", "graba"}


# ---------------------------------------------------------------- canales
def canales() -> list[dict]:
    s = sitio()
    if s.propio:
        return [{"id": s.canal, "nombre": perfil().get("nombre") or s.canal, "actual": True}]
    d = s.taller / "canales"
    return [{"id": x.name, "nombre": lee(x / "canal.json", {}).get("nombre") or x.name, "color": lee(x / "marca.json", {}).get("color"), "actual": x.name == s.canal}
            for x in (sorted(d.iterdir()) if d.exists() else []) if x.is_dir() and not x.name.startswith(".")]


def deja_notas(d: Path, nombre: str) -> None:
    """Para quien abra la carpeta del canal con un agente sin pasar por la app: qué es esto y con qué se trabaja."""
    vc = APP / ("vc.cmd" if os.name == "nt" else "vc")
    t = dos(f"""# {nombre}

Esta carpeta es un canal de VideoClaud. Los vídeos se hacen con su orden, `vc`: `"{vc}"`. Lánzala desde aquí.

- Cómo se trabaja y qué no se hace nunca: `{APP / 'editor/estudio/encargo.md'}`. Léelo antes de empezar.
- `vc contexto` cuenta de qué va el canal y qué le gusta a la persona; `vc guia`, las guías del oficio; `vc estilos`, los estilos.
- Las carpetas `videos/`, `marca/`, `musica/` y `conocimiento/` son suyas. `publicar/` es lo terminado: no se publica sin su permiso.
""", f"""# {nombre}

This folder is a VideoClaud channel. Videos are made with its command, `vc`: `"{vc}"`. Run it from here.

- How to work here and what is never done: `{APP / 'editor/estudio/encargo.md'}` (in Spanish). Read it before you start, and talk to the person in English.
- `vc contexto` tells you what the channel is about and what this person likes; `vc guia` lists the craft guides; `vc estilos`, the styles.
- `videos/`, `marca/`, `musica/` and `conocimiento/` belong to the person. `publicar/` holds finished work: nothing gets published without their approval.
""")
    if not (f := d / "AGENTS.md").exists() or f.read_text("utf-8") != t:
        f.write_text(t, "utf-8")
        (d / "CLAUDE.md").write_text("@AGENTS.md\n", "utf-8")


def abre_canal(nombre: str, nuevo: bool = False) -> str:
    """Cambia de canal; con `nuevo`, lo crea."""
    s = sitio()
    if s.propio:
        raise Fallo("Este editor es de un solo canal")
    id_ = limpia_nombre(nombre) or "canal"
    d = s.taller / "canales"
    if nuevo:
        base, k = id_, 2
        while (d / id_).exists():
            id_, k = f"{base}-{k}", k + 1
        for x in ("videos", "marca", "musica", "conocimiento"):
            (d / id_ / x).mkdir(parents=True, exist_ok=True)
        escribe(d / id_ / "canal.json", {"nombre": nombre.strip()[:80]})
    elif not (d / id_).is_dir():
        raise Fallo(f"No existe el canal «{nombre}»")
    escribe(s.taller / "taller.json", {**lee(s.taller / "taller.json", {}), "canal": id_})
    usa(canal=id_)
    deja_notas(d / id_, str(lee(d / id_ / "canal.json", {}).get("nombre") or id_))
    return id_


def _valor(k: str, v):
    tipo, ops, _ = PERFIL[k]
    if tipo == "si":
        return v.strip().lower() in ("si", "sí", "yes", "true", "1") if isinstance(v, str) else bool(v)
    if tipo == "n":
        try:
            return max(1, min(3600, float(v) if float(v) % 1 else int(float(v))))
        except (TypeError, ValueError):
            raise Fallo(f"{k}: tiene que ser un número") from None
    if tipo in ("varios", "lista"):
        v = [x.strip() for x in v.split(",") if x.strip()] if isinstance(v, str) else [str(x) for x in v or []]
        hay = ops or list(estilos.carpetas())
        if mal := [x for x in v if x not in hay]:
            raise Fallo(f"{k}: no vale {', '.join(mal)}. Opciones: {', '.join(hay)}")
        return v
    if tipo == "dict":
        return {a: str(b).strip().rstrip("/").split("/")[-1].lstrip("@")[:80] for a, b in (v or {}).items() if a in REDES}
    v = str(v if v is not None else "").strip()[:1500]
    if tipo == "uno" and v not in ops:
        raise Fallo(f"{k}: no vale «{v}». Opciones: {', '.join(ops)}")
    return v


def perfil() -> dict:
    d = lee(sitio().raiz / "canal.json", {})
    return {k: d.get(k, x[2]) for k, x in PERFIL.items()}


def guarda_perfil(cambios: dict) -> dict:
    if sobra := set(cambios) - set(PERFIL):
        raise Fallo(f"No conozco {', '.join(sorted(sobra))}. Hay: {', '.join(PERFIL)}")
    with _cerrojo:
        f = sitio().raiz / "canal.json"
        escribe(f, {**lee(f, {}), **{k: _valor(k, v) for k, v in cambios.items()}})
    return perfil()


def faltan() -> list[str]:
    """Lo mínimo para no trabajar a ciegas."""
    p = perfil()
    return [k for k in ("nombre", "que", "publico") if not p[k]]


def marca() -> dict:
    return lee(sitio().raiz / "marca.json", {})


def guarda_marca(cambios: dict) -> dict:
    if sobra := set(cambios) - MARCA:
        raise Fallo(f"La marca no tiene {', '.join(sorted(sobra))}. Hay: {', '.join(sorted(MARCA))}")
    for k in ("color", "color2"):
        if cambios.get(k):
            estilos.rgb(cambios[k])
    with _cerrojo:
        escribe(sitio().raiz / "marca.json", {k: v for k, v in {**marca(), **cambios}.items() if v not in (None, "", {}, [])})
    return marca()


def recuerda(que: str) -> None:
    """Algo que has dicho que quieres siempre (o nunca). Se tiene en cuenta en todos los vídeos."""
    f = sitio().raiz / "conocimiento/gustos.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    t = f.read_text("utf-8") if f.exists() else "# Lo que quieres siempre\n"
    if que.strip().rstrip(".").lower() not in t.lower():
        f.write_text(f"{t.rstrip()}\n- {que.strip()}\n", "utf-8")


# ---------------------------------------------------------------- la ficha de un vídeo
def ficha(video: str) -> dict:
    d = carpeta(video)
    f = lee(d / "video.json", {})
    return {"id": codigo_de(video), "titulo": f.get("titulo") or re.sub(r"^[vV]\d+[-_ ]*", "", d.name).replace("-", " ").capitalize() or codigo_de(video), "tipo": f.get("tipo", "clips"), "encargo": {}, **f}


def pon(video: str, **k) -> dict:
    with _cerrojo:
        f = carpeta(video) / "video.json"
        d = {**lee(f, {}), **k}
        if "encargo" in k:
            if sobra := set(k["encargo"] or {}) - ENCARGO:
                raise Fallo(f"El encargo no tiene {', '.join(sorted(sobra))}. Hay: {', '.join(sorted(ENCARGO))}")
        escribe(f, {a: b for a, b in d.items() if b is not None})
    return ficha(video)


def nuevo(titulo: str, tipo: str = "clips", encargo: dict | None = None, **k) -> str:
    """Crea la carpeta de un vídeo y devuelve su código."""
    if tipo not in TIPOS:
        raise Fallo(f"No existe el tipo «{tipo}». Hay: {', '.join(TIPOS)}")
    with _cerrojo:
        s = sitio()
        s.videos.mkdir(parents=True, exist_ok=True)
        antes = [d.name for x in (s.publicar.glob("V*"), s.trabajo.glob("V*"), (s.trabajo / "papelera").glob("*-V*")) for d in x]  # el número de uno que se tiró no se usa otra vez
        usados = [int(codigo_de(d.name)[1:]) for d in carpetas()] + [int(m[1]) for n in antes if (m := re.search(r"(?:^|-)V0*(\d+)", n))]
        codigo = f"V{max(usados, default=0) + 1:0{s.cifras}d}"
        d = s.videos / f"{codigo}-{limpia_nombre(titulo)[:48] or 'video'}"
        (d / "clips").mkdir(parents=True)
        pon(codigo, titulo=titulo.strip()[:120], tipo=tipo, creado=dt.datetime.now().isoformat(timespec="seconds"), encargo=encargo or {}, **k)
    return codigo


def hermano(video: str, que: str, titulo: str | None = None, montaje: dict | None = None, **encargo) -> str:
    """Otra versión de un vídeo (otro principio, otro idioma, otro formato): montaje propio, los mismos clips."""
    o, d = ficha(video), carpeta(video)
    raiz = o.get("version_de") or o["id"]
    c = nuevo(titulo or f"{o['titulo']} · {que}", o["tipo"], {**o["encargo"], **encargo}, version_de=raiz, que=que, clips_de=o.get("clips_de") or o["id"])
    for f in ("guion.json", "publicacion.json"):
        if (d / f).exists():
            shutil.copy(d / f, carpeta(c) / f)
    if (d / "escenas").exists():
        shutil.copytree(d / "escenas", carpeta(c) / "escenas")
    m = montaje or lee(d / "montaje.json")
    if m:
        escribe(carpeta(c) / "montaje.json", m)
    for k in ("cache", "vista"):  # lo que ya está cortado sirve para los dos
        if (a := sitio().obra(o["id"]) / k).is_dir():
            try:
                shutil.copytree(a, sitio().obra(c) / k, copy_function=_enlaza, dirs_exist_ok=True)
            except (OSError, shutil.Error):
                pass  # se vuelve a hacer y ya está
    return c


def _enlaza(de: str, a: str) -> None:
    try:
        os.link(de, a)
    except OSError:
        shutil.copy2(de, a)


def borra(video: str) -> Path:
    """A la papelera del canal. No se borra nada de verdad."""
    d = carpeta(video)
    p = sitio().trabajo / "papelera" / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{d.name}"
    p.parent.mkdir(parents=True, exist_ok=True)
    mueve(d, p)
    obra = sitio().obra(codigo_de(d.name))
    if (obra / "versiones.json").exists():
        mueve(obra / "versiones.json", p / "versiones.json")
    shutil.rmtree(obra, ignore_errors=True)
    return p


def guion(video: str) -> dict:
    """{gancho, planos: [{ve, dice, tipo, consejo, segundos}], necesita, donde}"""
    return lee(carpeta(video) / "guion.json", {})


def por_grabar(g: dict) -> list[int]:
    """Los planos del guion que hay que grabar (1, 2, 3…): los de dibujo los pone el programa."""
    return [i for i, p in enumerate(g.get("planos") or [], 1) if p.get("tipo") != "dibujo"]


def estado(video: str, publicado: dict | None = None) -> str:
    """idea → guion → grabado → montando → listo → programado → publicado. Se deduce de lo que hay, nadie lo apunta."""
    c, d, s = codigo_de(video), carpeta(video), sitio()
    f = lee(d / "video.json", {})
    if f.get("estado") == "descartado":
        return "descartado"
    r = (publicado if publicado is not None else lee(s.raiz / "datos/publicados.json", {})).get(c, {}).get("redes", {})
    if any(x.get("estado") == "publicado" for x in r.values()):
        return "publicado"
    if any(x.get("estado") == "programado" for x in r.values()):
        return "programado"
    if (s.publicar / d.name / f"{c}.mp4").exists():
        return "listo"
    if (d / "montaje.json").exists():
        return "montando"
    if clips(c) or clips(c, FIGURA):
        return "grabado"
    return "guion" if (d / "guion.json").exists() else "idea"


# ---------------------------------------------------------------- lo que lee la IA antes de tocar nada
def _md(titulo: str, filas: list[tuple[str, object]]) -> str:
    t = [f"- **{k}:** {', '.join(map(str, v)) if isinstance(v, list) else v}" for k, v in filas if v not in (None, "", [], {}, False)]
    return f"## {titulo}\n" + "\n".join(t) if t else ""


def contexto(video: str | None = None) -> str:
    """Todo lo que hay que saber: el canal, la marca, los gustos aprendidos y el encargo de este vídeo."""
    p, m, s = perfil(), marca(), sitio()
    partes = [f"# {p['nombre'] or s.canal}", _md("El canal", [("De qué va", p["que"]), ("Nicho", p["nicho"]), ("Para quién", p["publico"]), ("Tono", p["tono"]), ("Qué busca", p["objetivo"]), ("Qué se ve de esta persona", {"cara": "cara y voz", "voz": "solo la voz", "manos": "solo las manos", "nada": "nada: vídeos sin nadie"}[p["sale"]]),
              ("Equipo", p["equipo"]), ("Redes", [f"{REDES[k]} @{v}" for k, v in p["redes"].items() if v]), ("Web", p["web"]), ("Se pide al final", p["cta"]), ("NO puede salir nunca", p["nunca"]), ("Cuentas que le gustan", p["gustan"]), ("Idioma", p["idioma"]), ("Estilos preferidos", p["estilos"])]),
              _md("La marca", [(k, m.get(k)) for k in ("nombre", "usuario", "web", "lema", "color", "color2", "logo", "voz")])]
    for f, t in (("gustos.md", "Gustos aprendidos (mandan sobre todo lo demás)"), ("aprendido.md", "Lo que han enseñado los números"), ("nicho.md", None)):
        x = s.raiz / "conocimiento" / f
        if x.exists():
            partes.append(f"## {t}\n" + re.sub(r"^# .*\n+", "", x.read_text("utf-8")).strip()[:4000] if t else f"Hay más sobre su tema en `{nombra(x)}`.")
    if video:
        c, d = codigo_de(video), carpeta(video)
        f = ficha(c)
        e = f["encargo"]
        prop = e.get("propuesta")
        partes.append(_md(f"El encargo de {c}: {f['titulo']}", [("Situación", TIPOS.get(f["tipo"])), ("De qué va", e.get("cuenta")), ("Día en que quiere publicarlo", f.get("dia")), ("No se puede grabar hasta", f.get("espera")), ("Para conseguir", e.get("objetivo")), ("Público", e.get("publico")), ("Primera frase que quiere", e.get("gancho")), ("Formato", e.get("formato") or p["formato"]),
                      ("Duración", f"{e.get('duracion') or p['duracion']} s, más o menos"), ("Estilo", "el que mejor le vaya: elígelo tú" if e.get("estilo") in (None, "", "auto") else e["estilo"]), ("Paleta", e.get("paleta")), ("Ritmo", e.get("ritmo")), ("Voz", e.get("voz")), ("Música", e.get("musica")), ("Subtítulos", e.get("subtitulos")),
                      ("Puede grabar", {"cara": "su cara hablando", "voz": "su voz y planos sueltos", "manos": "sus manos o su pantalla, sin cara"}.get(e.get("graba"))), ("Tiene que salir", e.get("incluye")), ("Que no salga", e.get("evita")), ("Al final se pide", e.get("cta") or p["cta"]), ("Referencia", e.get("referencia")), ("Cuántos cortos", e.get("cuantos")), ("Idioma", e.get("idioma") or p["idioma"]), ("Otra versión de", f.get("version_de") and f"{f['version_de']}: {f.get('que')}")]))
        if e.get("forma") not in (None, "", "auto"):
            from .guias import forma
            partes.append("## La forma que ha elegido\n" + forma(e["forma"], e.get("duracion") or p["duracion"]))
        if e.get("serie"):
            from . import serie
            partes.append(serie.explica(e["serie"]))
        if prop:
            partes.append(_md("La dirección que ha elegido", [(k, prop.get(k)) for k in ("titulo", "gancho", "estructura", "estilo", "por_que")]))
        from . import medios
        hay, rotos = clips(c), [x for x in clips(c) if not medios.sirve(x)]
        partes.append(_md("Lo que hay", [("Clips", [x.name for x in hay if x not in rotos][:40] or "ninguno"), ("Rotos o copiados a medias (no se usan: dile que los vuelva a copiar)", [x.name for x in rotos[:20]]), ("Modelos en 3D (pieza producto3d; vc material los enseña)", [x.name for x in figuras(c)]), ("Quién habla", [f"la voz {k} es {v}" for k, v in (f.get("voces") or {}).items()]), ("Guion", (d / "guion.json").exists() and f"`{nombra(d / 'guion.json')}`"), ("Montaje", (d / "montaje.json").exists() and f"`{nombra(d / 'montaje.json')}`"), ("Carpeta", f"`{nombra(d)}`")]))
        if ns := [n for n in lee(d / "notas.json", []) if not n.get("hecha")]:
            partes.append("## Notas pendientes sobre el montaje\n" + "\n".join(f"- [{n['t']:.1f} s] {n['texto']}" for n in ns))
    return "\n\n".join(x for x in partes if x) + "\n"


def ajusta_ordenador(**k) -> dict:
    """Lo de este ordenador, que no viaja con el taller: carpeta de trabajo, claves, idioma de la app."""
    with _cerrojo:
        f = comun.CASA / "ordenador.json"
        d = {a: b for a, b in {**lee(f, {}), **k}.items() if b not in (None, "")}
        escribe(f, d)
        if os.name != "nt":
            f.chmod(0o600)
    return d


def firma() -> str:
    return huella(perfil(), marca())
