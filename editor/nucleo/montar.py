"""Del montaje.json al vídeo. El formato está explicado en docs/MONTAJE.md."""
from __future__ import annotations

import difflib
import json
import math
import os
import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import camara, color, estilos, habla, juntos, medios, mezcla, musica, pulso, vision, voz
from .comun import APP, FORMATOS, FPS, VIDEO, Fallo, a_medias, a_medida, acaba, aviso, busca, carpeta, codigo_de, corre, de_url, di, en_lista, escribe, extension, ffmpeg, huella, huella_archivo, lee, nombra, pesan, sello, tipos_de, sitio, solo_uno, url, vale
from .comun import plana as _plana
from .texto import transcribe

VERSION = 17  # súbela si cambia cómo se hacen los planos: invalida la caché
GRANDES = {"titular", "gancho", "palabra", "cita", "capitulo", "numeral", "dato", "precio", "cierre", "cuenta_atras"}  # piezas que mandan en la pantalla mientras salen
MODOS_SUB = ("palabras", "salta", "bloque", "caja", "linea", "maquina", "franja")
FONDOS = ("gris", "desenfoque", "oscuro", "color", "fuera")  # qué se hace con lo que hay detrás de la persona
CLAVES_PLANO = {"narra", "espera", "respira", "pulsos", "piezas", "clip", "imagen", "escena", "de", "a", "dura", "velocidad", "encuadre", "abajo", "audio", "voz", "quien", "subtitulos", "limpiar", "look", "estabilizar",
                "antes", "cola", "motivo", "fondo", "entra", "marco", "persona", "congela", "igualar", "tapa", "reves"}
CLAVES = {"id", "titulo", "estilo", "formato", "planos", "elementos", "voces", "narracion", "sonidos", "musica", "subtitulos", "notas", "objetivo_s", "portada", "efectos", "version", "idioma", "look", "variantes", "persona_fina", "micro", "pitar"}
# Lo que dura cada transición, en segundos
TRANSICIONES = {"fundido": 0.5, "negro": 0.6, "blanco": 0.4, "desenfoque": 0.45, "latigo": 0.36, "zoom": 0.45, "golpe": 0.4, "empuja": 0.45, "lamina": 0.55, "papel": 0.6, "brocha": 0.6, "tinta": 0.7,
                "circulo": 0.5, "bloques": 0.4, "persiana": 0.5, "diagonal": 0.45, "glitch": 0.34, "luz": 0.7, "parpadeo": 0.24, "carrusel": 0.5}
PARTEN = {"brocha", "tinta", "persiana", "bloques"}  # hacen trozos la imagen: de una persona a otra dejan caras partidas
ARCHIVOS = {"archivo", "imagen", "foto", "logo", "modelo", "imagenes", "fotos", "logos", "avatar"}  # claves de una pieza que son archivos
USAN_BASE = {"lupa"}  # piezas que enseñan el propio vídeo


# ---------------------------------------------------------------- tiempos
def recorre(v, t) -> np.ndarray:
    """Cuántos segundos de clip han pasado en el segundo `t` del plano. `v`: un número, o [[segundo, velocidad], …] si cambia por el camino."""
    t = np.asarray(t, float)
    if not isinstance(v, list):
        return t * v
    x, y = np.array(sorted(v), float).T
    if x[0] > 0:
        x, y = np.r_[0, x], np.r_[y[0], y]
    hasta = np.r_[0, np.cumsum(np.diff(x) * (y[1:] + y[:-1]) / 2)]
    i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(x) - 1)
    j, d = np.minimum(i + 1, len(x) - 1), t - x[i]
    return hasta[i] + y[i] * d + np.where(j > i, (y[j] - y[i]) / np.maximum(x[j] - x[i], 1e-6), 0) * d * d / 2


def _rampa(p: dict, quedan: float) -> float:
    """Lo que dura un plano cuya velocidad cambia: lo que diga `dura`, o lo que tarde en llegar a `a`. Deja la velocidad media en `velocidad`."""
    v = p["velocidad"]
    if not (len(v) > 1 and all(isinstance(x, list) and len(x) == 2 and 0.05 <= x[1] <= 20 for x in v)):
        raise Fallo(f'Plano {p["n"]}: la velocidad que cambia se escribe [[segundo, velocidad], …], por ejemplo [[0, 1], [0.8, 0.25], [2, 1]]')
    t = np.arange(0, 60 * FPS) / FPS
    s = recorre(v, t)
    dura = p["dura"] if "dura" in p else float(t[np.searchsorted(s, (p["a"] if "a" in p else p["de"] + quedan) - p["de"])]) if "a" in p else max(x[0] for x in v)
    dura = min(dura, float(t[max(0, np.searchsorted(s, quedan) - 1)]))
    p["rampa_"], p["a"] = v, round(p["de"] + float(recorre(v, dura)), 4)
    p["velocidad"] = round((p["a"] - p["de"]) / dura, 5)
    return dura


def fuente(p: dict, t) -> np.ndarray:
    """Qué segundo del clip se ve en el segundo `t` del plano."""
    if "de" not in p or p.get("congela"):  # una foto, o un clip parado
        return np.full_like(np.asarray(t, float), p.get("de", 0))
    s = recorre(p.get("rampa_") or p.get("velocidad", 1), t)
    return p["a"] - s if p.get("reves") else p["de"] + s


def _lo_que_es(video: str, p: dict) -> None:
    """Una foto puesta en «clip» es una imagen, y un vídeo puesto en «imagen», un clip: manda el archivo."""
    if isinstance(n := p.get("clip"), str) and medios.es_foto(busca(video, n)):
        de, a, v = p.pop("de", 0), p.pop("a", None), p.pop("velocidad", 1)
        p.setdefault("dura", (a - de) / v if a and isinstance(v, (int, float)) and v > 0 else 3)
        for k in ("clip", "congela", "reves", "estabilizar"):
            p.pop(k, None)
        p["imagen"] = n
    elif isinstance(n := p.get("imagen"), str) and "clip" not in p and busca(video, n).suffix.lower() in VIDEO:
        p["clip"] = p.pop("imagen")


def linea(video: str, m: dict) -> list[dict]:
    """Cada plano con su sitio en el vídeo final, en fotogramas enteros."""
    propias = getattr(extension(), "CLAVES", set())
    if sobra := {k for k in m if k[0] != "_"} - CLAVES - propias:
        raise Fallo(f"montaje.json: no conozco {', '.join(sorted(sobra))}")
    if not m.get("planos"):
        raise Fallo("montaje.json no tiene planos")
    salen, f = [], 0
    for i, p in enumerate(m["planos"], 1):
        if sobra := {k for k in p if k[0] != "_"} - CLAVES_PLANO - getattr(extension(), "CLAVES_PLANO", set()):
            raise Fallo(f"Plano {i}: no conozco {', '.join(sorted(sobra))}.{_parecido(min(sobra), CLAVES_PLANO)}")
        p = dict(p, n=i)
        if isinstance(p.get("escena"), str):
            raise Fallo(f'Plano {i}: la escena se escribe {{"escena": {{"tipo": "{p["escena"]}", …}}, "dura": 2}}')
        _lo_que_es(video, p)
        v = p.get("velocidad", 1)
        if "clip" in p:
            p["ruta"] = busca(video, p["clip"])
            d = medios.datos(p["ruta"])
            de = p.setdefault("de", 0.0)
            if p.get("congela"):
                dura = p.get("dura") or 1.5
                p["a"] = de
            elif isinstance(v, list):
                dura = _rampa(p, d["dura"] - de)
            else:
                a = p.setdefault("a", de + p["dura"] * v if "dura" in p else d["dura"])
                if a > d["dura"] + 0.05:
                    raise Fallo(f"Plano {i}: pide hasta {a} s y {p['ruta'].name} dura {d['dura']} s")
                if a <= de:
                    raise Fallo(f"Plano {i}: «a» tiene que ser mayor que «de»")
                dura = (a - de) / v
            if p.get("reves") and dura > 8:
                raise Fallo(f"Plano {i}: hacia atrás, 8 segundos como mucho")
            if (p.get("reves") or isinstance(v, list)) and p.get("audio") is not False:
                p["audio"] = False  # la voz a trompicones no se entiende
        elif "imagen" in p or "escena" in p:
            if "imagen" in p:
                p["ruta"] = medios.derecha(busca(video, p["imagen"]))
            if "dura" not in p:
                raise Fallo(f"Plano {i}: a una imagen o una escena hay que ponerle «dura»")
            dura = p["dura"]
        else:
            raise Fallo(f"Plano {i}: falta «clip», «imagen» o «escena»")
        p |= {"f0": f, "nf": max(1, round(dura * FPS))}
        f += p["nf"]
        p |= {"en": p["f0"] / FPS, "fin": f / FPS}
        salen.append(p)
    return salen


def _micro(codigo: str, p: dict, nombre: str) -> None:
    """Se ve la cámara y se oye el micro que grababa a la vez."""
    o, r = p.get("oye") or p, busca(codigo, nombre)
    if o["ruta"] == r or (t := juntos.pasa(o["ruta"], r, o["de"])) is None or t < -0.05 or t + o["a"] - o["de"] > medios.datos(r)["dura"] + 0.1:
        return  # ese clip no tiene micro: se queda con su sonido
    p["oye"] = {"ruta": r, "clip": nombre, "de": max(0.0, t), "a": t + o["a"] - o["de"], "velocidad": o.get("velocidad", 1)}


def _a_quien(enc: dict) -> int | None:
    """`sigue: "cara"` es la principal; `sigue: 2`, la segunda persona contando desde la izquierda."""
    s = enc.get("sigue")
    return int(s) if isinstance(s, (int, str)) and not isinstance(s, bool) and str(s).isdigit() else None


def _tapa(codigo: str, p: dict) -> None:
    """Un plano tapado: se sigue oyendo a quien habla, pero se ve otra cosa. `oye` guarda de dónde sale el sonido."""
    t = p.pop("tapa")
    t = dict(t) if isinstance(t, dict) else {"clip": t}
    if sobra := set(t) - {"clip", "imagen", "de", "velocidad", "encuadre", "look", "estabilizar", "fondo", "marco", "igualar", "congela", "reves", "abajo"}:
        raise Fallo(f"Plano {p['n']}: en «tapa» no conozco {', '.join(sorted(sobra))}")
    nombre = t.pop("clip", None) or t.get("imagen")
    if not nombre or "clip" not in p:
        raise Fallo(f'Plano {p["n"]}: «tapa» va en un plano con «clip», y se escribe {{"clip": "otro.mp4", "de": 2}} o {{"imagen": "foto.jpg"}}')
    ruta = medios.derecha(busca(codigo, nombre))
    p["oye"] = {k: p.pop(k) for k in ("ruta", "de", "a", "clip")} | {"velocidad": p.pop("velocidad", 1)}
    for k in ("encuadre", "look", "estabilizar", "persona", "marco", "abajo", "igualar"):
        p.pop(k, None)
    p.update(t, ruta=ruta)
    if medios.es_foto(ruta):
        p |= {"imagen": nombre, "dura": p["nf"] / FPS}
        return
    p.pop("imagen", None)
    if "de" not in t and (x := juntos.pasa(p["oye"]["ruta"], ruta, p["oye"]["de"])) is not None:  # otra cámara de lo mismo: el mismo instante
        t = {"de": max(0.0, x), "velocidad": p["oye"]["velocidad"], **t}
        p["velocidad"] = t["velocidad"]
    d, v = medios.datos(ruta)["dura"], t.get("velocidad", 1)
    p |= {"clip": nombre, "de": t.get("de", 0.0)}
    largo = float(recorre(v, p["nf"] / FPS))
    if isinstance(v, list):
        p |= {"rampa_": v, "velocidad": round(largo / (p["nf"] / FPS), 5)}
    if p["de"] + largo > d + 0.05:
        p["de"] = max(0.0, d - largo)  # si no llega, se coge antes; y si es más corto que el plano, se para en el último
    p["a"] = min(d, p["de"] + largo)


def golpe(codigo: str, m: dict, est: dict) -> tuple[float, dict]:
    """Los segundos que hay entre dos golpes de la música de un montaje, y esa música."""
    mu = {**est["musica"], **(m["musica"] if isinstance(m.get("musica"), dict) else {})}
    if mu.get("archivo"):
        r = musica.ritmo(busca(codigo, mu["archivo"]))
        bpm = mu.get("bpm", r["bpm"])
        mu.setdefault("de", r["primero"])
    else:
        bpm = mu["bpm"] = float(mu.get("bpm") or sum(musica.GENEROS[mu["genero"]]["bpm"]) / 2)
    return 60 / bpm, mu


def _al_pulso(codigo: str, m: dict, est: dict) -> dict:
    """Los planos con «pulsos» (un corte por golpe de música) pasan a segundos, y la música se queda en ese tempo."""
    if not any("pulsos" in p for p in m.get("planos") or []):
        return m
    g, mu = golpe(codigo, m, est)
    return {**m, "musica": mu if m.get("musica") is not False else False, "planos": [{**{k: v for k, v in p.items() if k != "pulsos"}, "dura": p["pulsos"] * g} if "pulsos" in p else p for p in m["planos"]]}


def situa(e: dict, planos: list[dict], total: float, dicho: list[dict] | None = None) -> dict:
    """`en` es absoluto; relativo al plano si trae «plano»; o cuando se dice algo si trae «al_decir». Los dos últimos aguantan los cambios de montaje."""
    e = dict(e)
    fin = total
    if "plano" in e:
        k = e.pop("plano")
        if not 1 <= k <= len(planos):
            raise Fallo(f"No hay plano {k}: hay {len(planos)}")
        fin = planos[k - 1]["fin"]
        e["en"] = planos[k - 1]["en"] + e.get("en", 0)
    if "al_decir" in e:
        e["en"] = max(0.0, cuando(e["al_decir"], dicho, e.get("en", 0))["en"] - e.pop("adelanta", 0.08))
        e["al"] = e.pop("al_decir")
        fin = next((p["fin"] for p in planos if p["fin"] > e["en"] + 0.05), total)
    e.setdefault("en", 0.0)
    if "hasta_decir" in e:
        e["dura"] = max(0.3, cuando(e.pop("hasta_decir"), dicho, e["en"])["fin"] - e["en"])
    if "hasta_plano" in e:
        k = e.pop("hasta_plano")
        if k not in range(1, len(planos) + 1):
            raise Fallo(f"No hay plano {k}: hay {len(planos)}")
        if planos[k - 1]["fin"] > e["en"] + 0.1:  # si al reordenar ha quedado antes, dura lo que su plano
            e["dura"] = planos[k - 1]["fin"] - e["en"]
    e.setdefault("dura", max(0.1, fin - e["en"]))
    # Por unas décimas no se asoma a otro plano: ni entra justo antes de un corte, ni acaba justo después, ni se va justo antes
    a, b = e["en"], e["en"] + e["dura"]
    cortes = [p["en"] for p in planos[1:]]
    entra, sale = (min(cortes, key=lambda c: abs(c - x), default=-9) for x in (a, b))
    if 0 < entra - a < 0.12 and b - entra > 0.4:
        a = entra
    if -0.25 < b - sale < 0.2 and sale - a > 0.4:
        b = sale
    e["en"], e["dura"] = round(a, 4), round(min(b - a, total - a), 4)
    return e


def cuando(que: str, dicho: list[dict] | None, desde: float = 0) -> dict:
    """La primera vez que se dice `que` a partir de `desde` («gato#2» es la segunda)."""
    que, _, n = que.partition("#")
    ws, busco = dicho or [], [_plana(x) for x in que.split() if _plana(x)]
    veces = int(n or 1)
    for i in range(len(ws) - len(busco) + 1):
        if ws[i]["en"] >= desde - 0.05 and all(_plana(ws[i + j]["t"]) == b for j, b in enumerate(busco)):
            veces -= 1
            if not veces:
                return {"en": ws[i]["en"], "fin": ws[i + len(busco) - 1]["fin"]}
    raise Fallo(f"Nadie dice «{que}» {f'después del segundo {desde:g} ' if desde else ''}en el vídeo. Se dice: {' '.join(w['t'] for w in ws)[:300] or 'nada'}")


# ---------------------------------------------------------------- imagen
def _medida(p: dict) -> dict:
    """Los datos del clip, con el tamaño de lo que se usa de él: sin las franjas negras que traiga de fábrica."""
    d, u = medios.datos(p["ruta"]), p.get("util")
    return {**d, "ancho": round(d["ancho"] * (u[2] - u[0]) / 2) * 2, "alto": round(d["alto"] * (u[3] - u[1]) / 2) * 2} if u else d


def _sin_franjas(p: dict, cs: list) -> list:
    """Unas caras ([…, x, y, alto] o [x, y, alto, ancho, …]) contadas sobre la parte del clip que se usa."""
    if not (u := p.get("util")) or not cs:
        return cs
    w, h = u[2] - u[0], u[3] - u[1]
    if len(cs[0]) == 4:  # una pista: [t, x, y, alto]
        return [[c[0], (c[1] - u[0]) / w, (c[2] - u[1]) / h, c[3] / h] for c in cs]
    return [[(c[0] - u[0]) / w, (c[1] - u[1]) / h, c[2] / h, c[3] / w, *c[4:]] for c in cs]


def _veces(p: dict) -> list:
    """Las caras del plano, cada vez que se miró el clip."""
    return [[t, _sin_franjas(p, cs)] for t, cs in vision.caras(p["ruta"])]


def _pista(p: dict) -> list:
    return _sin_franjas(p, vision.pista(p["ruta"], _a_quien(p.get("encuadre", {}))))


def _encaja(enc: dict, W: int, H: int, d: dict) -> str:
    """El clip entero sobre su propio reflejo desenfocado. Con `recorta` (de 0 a 0.6) pierde esa parte de los lados y se ve más grande."""
    r = min(max(float(enc.get("recorta") or 0), 0), 0.6)
    ancho = d["ancho"] * H > d["alto"] * W
    corta = f"crop=iw*{1 - r:.4f}:ih:(iw-ow)*{enc.get('x', 0.5)}:0," if r and ancho else f"crop=iw:ih*{1 - r:.4f}:0:(ih-oh)*{enc.get('y', 0.5)}," if r else ""
    return (f"{corta}split[f][p];[f]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.12[f];"
            f"[p]scale={W}:{H}:force_original_aspect_ratio=decrease[p];[f][p]overlay=(W-w)/2:(H-h)*{enc.get('y', 0.5)}")


def _ventana(ruta: Path, p: dict, W: int, H: int, enc: dict, nf: int, quieto: bool = False, capa: dict | None = None) -> str:
    """Encuadre y movimiento. `quieto`: entra un solo fotograma. `capa`: es lo de delante en una foto con relieve."""
    enc, d, cara = dict(enc), _medida({**p, "ruta": ruta}), None
    if enc.pop("modo", None) == "encajar":
        return ",".join([_encaja(enc, W, H, d), *camara.filtros({k: x for k, x in enc.items() if k not in ("y", "x", "sigue", "recorta")}, nf, W, H, W, H, quieto=quieto)])
    enc.pop("recorta", None)
    cual = _a_quien(enc)
    if s := enc.pop("sigue", None):
        if s != "cara" and not cual:
            raise Fallo(f"Plano {p['n']}: «sigue» es «cara» o el número de la persona contando desde la izquierda (1, 2…)")
        pista, todo = vision.pista(ruta, cual), medios.datos(ruta)
        cara = camara.sigue(_sin_franjas(p, pulso.caras(p["pulso_"], pista, todo["alto"] / todo["ancho"]) if p.get("pulso_") else pista), fuente(p, np.arange(nf) / FPS))
        if cara is None and d["ancho"] / d["alto"] > W / H:
            aviso(f"Plano {p['n']}: no veo ninguna cara que seguir en {ruta.name}")
    if capa:  # las dos capas pueden venir más pequeñas que el original
        d = medios.datos(capa["fondo"])
    return ",".join(camara.filtros(enc, nf, W, H, d["ancho"], d["alto"], cara, capa if capa and capa.get("delante") else None, quieto))


def _entrada(ruta: Path, p: dict, W: int, H: int, enc: dict, nf: int) -> str:
    d, pasos = medios.datos(ruta), medios.colores(ruta)
    if p.get("pulso_"):
        pasos += pulso.filtro(ruta, p["pulso_"])
    if u := p.get("util"):
        m = _medida({**p, "ruta": ruta})
        pasos.append(f"crop={m['ancho']}:{m['alto']}:{round(d['ancho'] * u[0] / 2) * 2}:{round(d['alto'] * u[1] / 2) * 2}")
    if p.get("congela"):
        return ",".join([*pasos, "trim=end_frame=1", _ventana(ruta, p, W, H, enc, nf, True)])
    if p.get("reves"):
        pasos += [f"trim=end={p['a'] - p['de']:.4f}", f"fps={max(FPS, min(60, round(d['fps'])))}", "reverse"]
    v = p.get("rampa_") or p.get("velocidad", 1)
    if isinstance(v, list):  # del segundo del clip al del plano, en rectas tan cortas que no se notan
        t = np.arange(0, nf + 2) / FPS
        s = recorre(v, t)
        ms = np.interp(np.linspace(0, s[-1], 601), s, t * 1000)
        pasos.append("setpts='(" + camara.tramos(ms, 2).replace("on", f"((PTS-STARTPTS)*TB*{600 / s[-1]:.5f})") + ")/1000/TB'")
        lenta = min(x[1] for x in v)
    else:
        pasos.append(f"setpts=(PTS-STARTPTS)/{v}")
        if (falta := d.get("tarde", 0) - p.get("de", 0)) > 0.02 and not p.get("reves"):
            pasos.append(f"tpad=start_mode=clone:start_duration={falta / v:.4f}")  # la imagen empieza después que el sonido: se espera a que llegue
        lenta = v
    # A cámara lenta no hay fotogramas para todos: se funden los de al lado, que repetirlos da tirones
    # Con `framerate` solo, si el clip se acaba en mitad de una transición, los fotogramas de relleno salen con la hora cambiada y el ffmpeg nuevo los tira
    pasos.append(f"framerate=fps={FPS}:interp_start=0:interp_end=255:scene=100,fps={FPS}" if d["fps"] * lenta < 0.8 * FPS else f"fps={FPS}")
    return ",".join([*pasos, _ventana(ruta, p, W, H, enc, nf)])


def _suelta(p: dict) -> bool:
    """Una foto sin fondo, que se enseña entera sobre un color."""
    return medios.es_foto(p["ruta"]) and medios.transparente(p["ruta"]) and p.get("encuadre", {}).get("modo") != "llenar"


def _foto(p: dict, est: dict, F: dict) -> None:
    """Una foto parada parece una diapositiva. Mira a la cara, o a lo que destaca, si no se le dice adónde; y si el estilo lo pide («fotos»
    en estilo.json) se mueve sola y con relieve: la figura se separa del fondo. Con «congela», un clip parado también puede llevarlo."""
    enc, suyo = dict(p.get("encuadre") or {}), est.get("fotos") or {}
    if enc.get("modo") == "encajar" or p.get("abajo") or medios.es_foto(p["ruta"]) and _suelta(p):
        return
    foto = medios.es_foto(p["ruta"])
    if foto and suyo.get("zoom") and not {"zoom", "puntos", "movimiento", "mano", "giro", "golpes"} & set(enc):
        enc["zoom"] = [1.0, suyo["zoom"]] if p["n"] % 2 else [suyo["zoom"], 1.0]
    solo, capas_ = foto and "relieve" not in enc and (isinstance(enc.get("zoom"), list) or "puntos" in enc), None
    if p.get("util") and enc.pop("relieve", None):
        aviso(f"Plano {p['n']}: {p['ruta'].name} trae franjas negras, así que va sin relieve")
    if fuerza := suyo.get("relieve", 0) if solo else 0.6 if enc.get("relieve") is True else float(enc.get("relieve") or 0):
        try:
            capas_ = vision.capas(p["ruta"], None if foto else p.get("de", 0))
        except (Fallo, OSError):
            if not solo:
                raise
        if capas_ and (capas_["claro"] or not solo):
            enc |= {"relieve": min(1.0, fuerza), **({} if isinstance(enc.get("zoom"), list) or "puntos" in enc else {"zoom": [1.0, 1.1]})}
            p["capas_"] = {**capas_, "fuerza": enc["relieve"]}
        elif not solo:
            aviso(f"Plano {p['n']}: en {p['ruta'].name} no destaca nada con claridad, así que va sin relieve")
    if foto and not {"x", "y", "sigue", "puntos"} & set(enc):
        d = medios.datos(p["ruta"])
        caras = sorted((c for _, cs in vision.caras(p["ruta"]) for c in cs), key=lambda c: -c[2] * c[4])
        if not caras and not p.get("capas_") and not 0.87 < d["ancho"] * F["alto"] / (d["alto"] * F["ancho"]) < 1.15:  # hay que recortarla: que no se corte lo que destaca
            try:
                capas_ = capas_ or vision.capas(p["ruta"])
            except (Fallo, OSError):
                pass
        mira = (*caras[0][:2], 0.4) if caras else (*capas_["centro"], 0.5) if capas_ else None
        if mira:
            z = float(np.mean(enc.get("zoom", 1)))
            esc = max(F["ancho"] / d["ancho"], F["alto"] / d["alto"]) * z
            grupo = [c for c in caras if c[2] > caras[0][2] * 0.5 and c[4] > 0.4]
            izq, der = min((c[0] - c[3] for c in grupo), default=0), max((c[0] + c[3] for c in grupo), default=0)
            if len(grupo) > 1 and der - izq < F["ancho"] / (d["ancho"] * esc):  # caben todos: el grupo en medio
                mira = ((izq + der) / 2, *mira[1:])
            for k, m, sitio_, L, lado in (("x", mira[0], 0.5, d["ancho"] * esc, F["ancho"]), ("y", mira[1], mira[2], d["alto"] * esc, F["alto"])):
                if L - lado > 4:
                    enc[k] = round(float(np.clip((m * L - sitio_ * lado) / (L - lado), 0, 1)), 3)
    p["encuadre"] = enc


def clave(p: dict, W: int, H: int, sigue: int = 0) -> str:
    ab = p.get("abajo")
    que = {k: p.get(k) for k in ("de", "a", "velocidad", "encuadre", "look", "estabilizar", "fondo", "abajo", "congela", "igualar")} | {k: p[k] for k in ("rampa_", "reves", "util") if p.get(k)} | ({"capas": p["capas_"]["figura"].name} if p.get("capas_") else {})
    return huella(VERSION, color.VERSION, que, p["nf"], sigue, W, H, huella_archivo(p["ruta"]) if "ruta" in p else "", huella_archivo(ab["ruta"]) if ab else "")


def plano(p: dict, W: int, H: int, cache: Path, sigue: int = 0) -> tuple[Path, Path | None]:
    """Un trozo de vídeo ya encuadrado, sin sonido, con los fotogramas justos. Con `sigue`, otro con lo que viene después: lo usa la transición."""
    h = clave(p, W, H, sigue)
    s, r = cache / f"p_{h}.mp4", cache / f"r_{h}.mp4" if sigue else None
    if not s.exists() or r and not r.exists():
        with solo_uno(s):
            if not s.exists() or r and not r.exists():
                _plano(p, W, H, cache, sigue, s, r)
    return s, r


def _plano(p: dict, W: int, H: int, cache: Path, sigue: int, s: Path, r: Path | None) -> None:
    nf, enc, ab = p["nf"], p.get("encuadre", {}), p.get("abajo")
    todo = nf + sigue
    codec = ["-r", FPS, *(["-g", 15, "-c:v", "libx264", "-preset", "ultrafast", "-crf", 16] if min(W, H) < 1080 else ["-c:v", "libx264", "-preset", "veryfast", "-crf", 14]), "-pix_fmt", "yuv420p", *medios.EN_HD, "-video_track_timescale", 30000]
    tmp, tmp2 = a_medias(s), a_medias(r) if r else None
    fin = f"tpad=stop_mode=clone:stop_duration={3 + sigue / FPS:.2f},trim=end_frame={todo},setsar=1,format=yuv420p,{medios.SON_709}"
    fin += f",split[z1][z2];[z1]trim=end_frame={nf}[v];[z2]trim=start_frame={nf},setpts=PTS-STARTPTS[w]" if sigue else "[v]"
    salidas = ["-map", "[v]", "-an", "-frames:v", nf, *codec, tmp, *(["-map", "[w]", "-an", "-frames:v", sigue, *codec, tmp2] if sigue else [])]
    seg = todo / FPS + 0.2
    look = color.filtros(p["look"], W, cache) if p.get("look") else ""
    iguala = color.correccion(p["ruta"], p.get("de") or 0, max(p.get("a") or 0, (p.get("de") or 0) + 0.1), p.get("util")) if p.get("igualar") and "ruta" in p and not (medios.es_foto(p["ruta"]) and _suelta(p)) else ""
    cola = ",".join(x for x in (iguala, look, fin) if x)
    if "ruta" not in p:  # escena: la dibuja la página entera
        ffmpeg("-f", "lavfi", "-t", seg, "-i", f"color=c=black:s={W}x{H}:r={FPS}", "-filter_complex", f"[0]{fin}", *salidas)
    elif capas_ := p.get("capas_"):  # con relieve: el fondo y la figura, cada uno con su cámara
        lejos, cerca = (_ventana(p["ruta"], p, W, H, {k: x for k, x in enc.items() if k != "modo"}, todo, True, {**capas_, "delante": x}) for x in (False, True))
        ffmpeg("-i", capas_["fondo"], "-i", capas_["figura"], "-filter_complex", f"[0]{medios.a_video('yuv444p')},gblur=sigma={capas_['fuerza'] * min(medios.datos(capas_['fondo'])[x] for x in ('ancho', 'alto')) / 900:.2f},{lejos}[b];"
               f"[1]{medios.a_video('yuva444p')},{cerca}[f];[b][f]overlay=format=yuv444,{cola}", *salidas, cwd=cache)
    elif medios.es_foto(p["ruta"]):
        limpio = {k: x for k, x in enc.items() if k != "modo"}
        if _suelta(p):  # un recorte sobre un color liso
            fondo = str(p.get("fondo", "0B0D10")).lstrip("#")
            encaje = ",".join([f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)*{enc.get('y', 0.45)}:color=0x00000000", *camara.filtros({k: x for k, x in limpio.items() if k != "y"}, todo, W, H, W, H, quieto=True)])
            ffmpeg("-i", p["ruta"], "-f", "lavfi", "-t", seg, "-i", f"color=c=0x{fondo}:s={W}x{H}:r={FPS},format=gbrp,{medios.a_video('yuv444p')}",
                   "-filter_complex", f"[0]{medios.a_video('yuva444p')},{encaje}[i];[1][i]overlay=format=yuv444,{cola}", *salidas, cwd=cache)
        else:
            ffmpeg("-i", p["ruta"], "-filter_complex", f"[0]{medios.a_video('yuv444p')},{_ventana(p['ruta'], p, W, H, enc if enc.get('modo') == 'encajar' else limpio, todo, True)},{cola}", *salidas, cwd=cache)
    else:
        v = p.get("velocidad", 1)
        lee_ = lambda q, de, a: [*(["-loop", 1, "-framerate", FPS, "-t", f"{seg:.4f}"] if medios.es_foto(q) else ["-ss", f"{de:.4f}", "-t", f"{a - de + 0.12:.4f}"]), "-i", q]
        hasta = p["de"] + 0.1 if p.get("congela") else p["a"] if p.get("reves") else p["de"] + float(recorre(p.get("rampa_") or v, todo / FPS))
        if p.get("estabilizar") and not p.get("congela"):
            p = dict(p, pulso_=pulso.camino(p["ruta"], p["de"], hasta - p["de"] + 0.12))
        if ab:  # pantalla partida: el clip arriba y otro abajo
            h2, de2 = round(H / 4) * 2, ab.get("de", 0)
            graf = (f"[0]{_entrada(p['ruta'], p, W, h2, enc, todo)}[u];[1]{_entrada(ab['ruta'], dict(p, de=de2, pulso_=None, util=ab.get('util')), W, H - h2, ab.get('encuadre', {}), todo)}[d];[u][d]vstack,drawbox=y={h2 - 5}:h=10:color=0xF2F5F8:t=fill,{cola}")
            ffmpeg(*lee_(p["ruta"], p["de"], hasta), *lee_(ab["ruta"], de2, de2 + todo / FPS * v), "-filter_complex", graf, *salidas, cwd=cache)
        else:
            ffmpeg(*lee_(p["ruta"], p["de"], hasta), "-filter_complex", f"[0]{_entrada(p['ruta'], p, W, H, enc, todo)},{cola}", *salidas, cwd=cache)
    acaba(tmp, s)
    if r:
        acaba(tmp2, r)


# ---------------------------------------------------------------- subtítulos
# Un subtítulo no acaba en una de estas: pasan al siguiente
FLOJAS = {
    "es": set("a al ante con de del desde en entre hasta para por según sin sobre el la los las un una unos unas lo mi tu su mis tus sus me te se le les nos y e o u que si no ni muy más es como este esta estos estas ese esa esos esas cada otro otra otros otras toda todos todas ha han hemos son era eran fue fueron está están estaba cómo qué quién cuándo dónde cuánto".split()),
    "en": set("a an the of to in on at by for from with and or but if so as is are was were be i you he she it we they my your his her its our their this that these those not no very more every each been have had will would can could should does did just into about".split()),
}
FLOJAS["*"] = set().union(*FLOJAS.values())
# Y una frase larga se parte mejor justo antes de una de estas
ENLACES = {"es": set("y e o u ni pero sino porque pues que cuando si aunque como donde mientras para hasta desde".split()), "en": set("and or nor but because that when if although though while where which who so than until since".split())}
ENLACES["*"] = set().union(*ENLACES.values())
AYUDAN = set("ha han hemos son era eran fue fueron está están estaba been have had will would can could should do does did".split())  # tras un verbo así se puede cortar
SUMAN = {"y", "e", "o", "u", "ni", "and", "or", "nor"}  # estas también van bien por dentro: «tenedor o cuchillo»
ABREN = set("pero sino porque pues cuando si aunque mientras but because when if although though while".split())  # y estas abren otra frase


def _limpia(w: str) -> str:
    return w.strip(".,;:«»\"“”…")


def agrupa(palabras: list[dict], claves: set[str], quien: str | None, tope: int = 4, letras: int = 20, idioma: str = "*", enteras: bool = False) -> list[dict]:
    """Parte lo dicho en subtítulos cortos. De todas las formas de partir cada frase se queda con la que menos molesta:
    sin palabras sueltas, sin acabar en «de» o «que» y sin comas por dentro. `enteras`: con su puntuación, para leer la frase de una vez."""
    flojas, enlaces = FLOJAS.get(idioma, FLOJAS["*"]), ENLACES.get(idioma, ENLACES["*"])

    def molesta(g: list[dict], sigue: dict | None) -> float:
        ultimo, largo = sigue is None, sum(len(w["t"]) + 1 for w in g) - 1
        if len(g) > 1 and (len(g) > tope or largo > letras + (0 if enteras else 2)):
            return 1e6
        k = 1 + 0.5 * (1 - largo / letras) ** 2 + 0.5 * max(0, largo - letras) * (not enteras)  # por una letra más no se separa «los | hornos» + (0.1 if enteras else 1.1) * sum(w["t"][-1] in ",;:" for w in g[:-1])
        k += (1.0 if (u := _limpia(g[-1]["t"]).lower()) in AYUDAN else 2.5 * (u in flojas or u in enlaces)) * (not ultimo)
        fuerte = [bool(w.get("clave")) or _plana(w["t"]) in claves for w in g]
        k += (2 if largo < 5 else 0.1 if fuerte[0] else 0.5) * (len(g) == 1 and tope > 1)
        if not enteras:  # detrás de la palabra grande no empieza otra frase: «ORINAS y ahora» no se entiende, «ORINAS | y ahora» sí
            une = [t if (t := _limpia(w["t"]).lower()) in enlaces else "" for w in g[1:]]
            k += 1.8 * any(f and x for f, x in zip(fuerte, une)) + 1.4 * any(x in ABREN for x in une) + 0.2 * any(x and x not in SUMAN for x in une)  # «sin ver esto | porque…»
        k += 1.5 * (not enteras and not ultimo and fuerte[-1] and bool(sigue.get("clave")))  # «masa madre» va junta
        if enteras and not ultimo and g[-1]["t"][-1] not in ",;:":  # leída de una vez, se nota más dónde se parte
            k += 0.3 if _limpia(sigue["t"]).lower() in enlaces else 1.6
        k += 0.6 * (not enteras and g[0].get("de") != g[-1].get("de"))  # mejor que no cruce un corte, pero sin partir por eso «al | espacio»
        return k + 2 * (g[-1]["fin"] - g[0]["en"] < 0.35)

    def parte(f: list[dict]) -> list[list[dict]]:
        mejor = [(0.0, 0)] + [(1e9, 0)] * len(f)
        for j in range(1, len(f) + 1):
            mejor[j] = min((mejor[i][0] + molesta(f[i:j], f[j] if j < len(f) else None), i) for i in range(max(0, j - tope), j))
        cortes, j = [], len(f)
        while j:
            cortes.append(f[mejor[j][1]:j])
            j = mejor[j][1]
        return cortes[::-1]

    seguidas: list[list[dict]] = []
    for w in palabras:
        if not seguidas or w["en"] - seguidas[-1][-1]["fin"] > (0.7 if enteras else 0.3) or seguidas[-1][-1]["t"][-1] in ".?!…":
            seguidas.append([])
        seguidas[-1].append(w)
    salen = [{"en": g[0]["en"], "fin": g[-1]["fin"], "quien": quien, "de": g[-1].get("de"),
              "palabras": [{"t": w["t"] if enteras else _limpia(w["t"]) + ("," if w["t"][-1] == "," and w is not g[-1] else ""), "en": w["en"], "fin": w["fin"], "clave": bool(w.get("clave")) or _plana(w["t"]) in claves} for w in g]}
             for f in seguidas for g in parte(f)]
    junta, queda = (0.6, 0.5) if enteras else (0.4, 0.2)
    for a, b in zip(salen, salen[1:]):
        a["fin"] = b["en"] if b["en"] - a["fin"] < junta else a["fin"] + queda
    if salen:
        salen[-1]["fin"] += queda + 0.05
    # Donde las palabras aparecen al decirlas, ninguna de enlace se queda sola en pantalla: «y», «los» o «este» entran con la que les da sentido.
    # Y si se habla despacio, las de alrededor no se hacen esperar. La resaltada, en su momento: ese es el golpe
    for x in salen:
        for a, b in zip(x["palabras"], x["palabras"][1:]):
            t = _limpia(a["t"]).lower()
            if not b["clave"] and (t in flojas or t in enlaces or len(t) <= 3 or b["en"] - a["en"] > 0.5):
                b["ve"] = a.get("ve", a["en"])
    return salen


def en_dos(ts: list[str], letras: int, idioma: str = "*") -> int:
    """Por qué palabra se parte una frase en dos líneas parecidas (0: cabe en una): tras una coma o antes de un «y», nunca detrás de «de» o «la»."""
    largo = lambda x: sum(len(t) + 1 for t in x) - 1
    if len(ts) < 2 or largo(ts) <= letras:
        return 0
    flojas, enlaces = FLOJAS.get(idioma, FLOJAS["*"]), ENLACES.get(idioma, ENLACES["*"])
    return min(range(1, len(ts)), key=lambda i: abs(largo(ts[:i]) - largo(ts[i:])) + 9 * (_limpia(ts[i - 1]).lower() in flojas) - 6 * (ts[i - 1][-1] in ",;:.?!…") - 5 * (_limpia(ts[i]).lower() in enlaces) + 0.5 * (largo(ts[:i]) > largo(ts[i:])))


def dicho(planos: list[dict], voces: list[dict], dichos: list[dict]) -> list[dict]:
    """Todo lo que se dice, palabra a palabra, con su segundo en el vídeo final. Cada tanda lleva de dónde sale."""
    ws, antes, hasta = [], None, 0.0
    for p in planos:
        o = p.get("oye") or p
        if "clip" not in o or p.get("congela") or p.get("audio") is False or not medios.datos(o["ruta"])["audio"]:
            antes = None
            continue
        v = o.get("velocidad", 1)
        sigue = o["ruta"] == antes and abs(o["de"] - hasta) < 0.05  # la toma continúa: la palabra que cae justo en el corte ya está puesta
        desde, pega = (hasta if sigue else o["de"] - 0.04) + 0.02, {"pega": True} if sigue else {}
        antes, hasta = o["ruta"], o["a"]
        for w in transcribe(o["ruta"]):
            medio = (w["en"] + w["fin"]) / 2
            if desde < medio <= hasta + 0.02:
                ws.append({"t": w["t"], "en": max(p["en"], p["en"] + (w["en"] - o["de"]) / v), "fin": min(p["fin"], p["en"] + (w["fin"] - o["de"]) / v), "de": ("p", p["n"]), "clip": medio, **pega, **({"mudo": True} if p.get("subtitulos") is False else {}), **({"duda": w["duda"]} if "duda" in w else {})})
    for i, x in enumerate(voces):
        for w in x.get("palabras") or transcribe(x["ruta"]):
            if x["de"] - 0.02 <= w["en"] <= x["a"]:
                ws.append({"t": w["t"], "en": x["en"] + w["en"] - x["de"], "fin": x["en"] + w["fin"] - x["de"], "de": ("v", i), **{k: w[k] for k in ("suena", "duda", "mudo") if k in w}})
    for i, d in enumerate(dichos):
        ws += [dict(w, de=("d", i), **({"raro": True} if d.get("raro") else {})) for w in d["palabras"]]  # `raro`: un idioma inventado, que no se puede entender
    return sorted(ws, key=lambda w: w["en"])


def dudosas(m: dict, ws: list[dict]) -> list[dict]:
    """Las palabras de los subtítulos que no se oyen claras y que nadie ha mirado aún. Con `corrige` se da una por mirada, aunque se quede igual."""
    cfg = m.get("subtitulos", {})
    if cfg is False or isinstance(cfg, dict) and cfg.get("traduce"):
        return []
    vistas = {_plana(k) for k in (cfg.get("corrige") or {})} if isinstance(cfg, dict) else set()
    return [w for w in ws if "duda" in w and not w.get("mudo") and _plana(w["t"]) and _plana(w["t"]) not in vistas]


def _de_quien(clase: str, origen: dict, w: dict):
    """De quién es una palabra, para darle su color. Con `quien: "voces"`, se mira en el sonido."""
    if origen.get("quien") != "voces":
        return origen.get("quien")
    from . import quien
    o = origen.get("oye") or origen
    return quien.voz_de(o["ruta"], w["clip"]) if clase == "p" and "clip" in w else None


def subtitulos(m: dict, planos: list[dict], ws: list[dict], voces: list[dict], dichos: list[dict], est: dict) -> list[dict]:
    cfg = m.get("subtitulos", {})
    if cfg is False:
        return []
    if isinstance(cfg, dict) and cfg.get("traduce"):
        ws, _ = habla.traducido(ws, cfg["traduce"])
    cfg = {**est["subtitulos"], **(cfg if isinstance(cfg, dict) else {})}
    if (modo := cfg.get("modo") or MODOS_SUB[0]) not in MODOS_SUB:
        raise Fallo(f"No existe el modo de subtítulos «{modo}». Hay: {', '.join(MODOS_SUB)}.{_parecido(modo, MODOS_SUB)}")
    claves, fuera = {_plana(c) for c in cfg.get("resaltar", [])}, {_plana(k): v for k, v in cfg.get("corrige", {}).items()}
    tope, letras, idioma, tacos = cfg.get("palabras", 4), cfg.get("letras", 20), m.get("idioma", "*"), {_plana(x) for x in m.get("pitar") or []}
    suyo, enteras, tam = m["subtitulos"] if isinstance(m.get("subtitulos"), dict) else {}, modo == "franja", tam_subs(cfg)
    if enteras and est["subtitulos"].get("modo") != "franja":  # la frase entera, en una o dos líneas: no los trozos cortos del estilo
        tope, letras = suyo.get("palabras", 16), suyo.get("letras", 80 if FORMATOS[m.get("formato") or "9:16"]["ancho"] > 1100 else 54)
    letras = letras if "letras" in suyo else max(6, round(letras / tam))
    por = {"p": {p["n"]: p for p in planos}, "v": dict(enumerate(voces)), "d": dict(enumerate(dichos))}
    de_quien = getattr(extension(), "quien", _de_quien)
    grupos, tandas = [], []
    for busco in ([_plana(x) for x in str(c).split() if _plana(x)] for c in cfg.get("resaltar", [])):  # «300 euros»: las dos, y solo si van seguidas
        for i in range(len(ws) - len(busco) + 1) if len(busco) > 1 else ():
            if all(_plana(ws[i + j]["t"]) == b for j, b in enumerate(busco)):
                ws = [*ws[:i], *(dict(w, clave=True) for w in ws[i:i + len(busco)]), *ws[i + len(busco):]]
    for w in ws:
        origen = por[w["de"][0]][w["de"][1]]
        if w.get("mudo") or origen.get("subtitulos" if w["de"][0] == "p" else "subtitulo", True) is False:
            continue
        quien = de_quien(w["de"][0], origen, w)
        k = (w["de"][0] if enteras else w["de"], quien)  # la frase entera no se parte porque cambie el plano
        if w.get("pega") and tandas and tandas[-1][0] == (("p", w["de"][1] - 1), quien):  # ni una corta, si es la misma toma con otra imagen
            tandas[-1] = (k, tandas[-1][1])
        if not tandas or tandas[-1][0] != k:
            tandas.append((k, []))
        if _plana(w["t"]) in tacos:
            w = dict(w, t=w["t"][0] + "•" * max(2, len(_plana(w["t"])) - 1) + ("".join(c for c in w["t"][-1:] if c in ".,;:?!")))
        t = fuera.get(_plana(w["t"]))
        if t is not None:  # corregida, sigue siendo la misma palabra: si iba resaltada, lo sigue estando
            w = dict(w, t=t + ("".join(c for c in w["t"][-1:] if c in ".,;:?!") if t else ""), clave=w.get("clave") or _plana(w["t"]) in claves)
        if w["t"]:
            tandas[-1][1].append(w)
    for (de, quien), g in tandas:
        tapa = getattr(extension(), "subtitulo_de", lambda q: None)(quien) or (tope, letras)
        for x in agrupa(g, claves, quien, *tapa, idioma, enteras):
            clase, n = x.pop("de")
            grupos.append(x | ({"fin": min(x["fin"], por["p"][n]["fin"])} if clase == "p" else {}))
    for g in cfg.get("manual", []):
        g = situa(g, planos, planos[-1]["fin"], ws)
        ts = g["texto"].split()
        paso = g["dura"] / max(1, len(ts))
        grupos.append({"en": g["en"], "fin": g["en"] + g["dura"], "quien": g.get("quien"), "palabras": [{"t": w.strip("*"), "en": g["en"] + i * paso, "fin": g["en"] + (i + 1) * paso, "clave": w.startswith("*") or _plana(w) in claves} for i, w in enumerate(ts)]})
    grupos.sort(key=lambda g: g["en"])
    # Donde hay una pieza que ya lo dice en grande, el subtítulo estorba
    calla = [(e["en"], e["en"] + e["dura"]) for e in m.get("_elementos", []) if e.get("sin_subtitulos")]
    grupos = [g for g in grupos if not any(a - 0.05 <= (g["en"] + g["fin"]) / 2 <= b for a, b in calla)]
    # Y mientras se lee un título, el subtítulo va sencillo: dos cosas enormes a la vez no se leen. Un gancho sin nada resaltado es solo una etiqueta
    manda = [(e["en"], e["en"] + e["dura"]) for e in m.get("_elementos", []) if e["tipo"] in GRANDES and e.get("capa", 0) >= 0 and (e["tipo"] != "gancho" or "*" in str(e.get("texto")))] + [(p["en"], p["fin"]) for p in planos if (p.get("escena") or {}).get("tipo") in GRANDES]
    for g in grupos:
        if any(min(b, g["fin"]) - max(a, g["en"]) > min(0.25, (g["fin"] - g["en"]) / 2) for a, b in manda):
            g["palabras"] = [w | {"clave": False} if w.get("clave") else w for w in g["palabras"]]
    _a_los_cortes(grupos, [p["en"] for p in planos[1:]])
    for a, b in zip(grupos, grupos[1:]):
        a["fin"] = min(a["fin"], b["en"])
    if enteras:
        for g in grupos:
            g["corte"] = en_dos([p["t"] for p in g["palabras"]], max(12, letras // 2 + 2), idioma)
    return [{**g, "en": round(g["en"], 4), "fin": round(g["fin"], 4)} for g in grupos if g["fin"] > g["en"]]


def _a_los_cortes(grupos: list[dict], cortes: list[float]) -> None:
    """Un subtítulo que se asoma unos fotogramas al plano de al lado, o se va justo antes, parece un parpadeo: si cae cerca de un corte, entra o sale con él."""
    if not cortes:
        return
    for g in grupos:
        a, b = (min(cortes, key=lambda c: abs(c - x)) for x in (g["en"], g["fin"]))
        if -0.2 <= g["fin"] - b <= 0.25 and b - g["en"] > 0.3 and g["palabras"][-1]["en"] < b - 0.05:  # la última palabra tiene que llegar a verse
            g["fin"] = b
        if -0.1 <= g["en"] - a <= 0.2 and g["fin"] - a > 0.3:
            g["en"] = a


def tam_subs(cfg) -> float:
    """Lo grandes que se piden los subtítulos: 1 es lo del estilo."""
    t = cfg.get("tam") if isinstance(cfg, dict) else None
    if t is None:
        return 1.0
    if not isinstance(t, (int, float)) or isinstance(t, bool) or not 0.5 <= t <= 2:
        raise Fallo(f"`subtitulos.tam` es un número entre 0.5 y 2 (1 es el tamaño del estilo): «{t}» no vale")
    return float(t)


# ---------------------------------------------------------------- todo junto
def _archivos(e, video: str, usados: list[Path], insertos: list[dict] | None = None, cuando_: tuple[float, float] = (0, 0)):
    """Cambia los nombres de archivo de una pieza por la dirección con la que los pide la página. Los clips que van dentro de una
    pieza («clip») se apuntan en `insertos`: sus fotogramas se sacan aparte."""
    if isinstance(e, list):
        return [_archivos(x, video, usados, insertos, cuando_) for x in e]
    if not isinstance(e, dict):
        return e
    corta, sale = e.get("recorta", e.get("tipo") == "recorte"), {}
    for k, x in e.items():
        if k in ("clip", "imagen") and isinstance(x, str) and x and insertos is not None and not x.startswith(("/", "data:")):
            r = busca(video, x)
            k = "imagen" if medios.es_foto(r) else "clip" if r.suffix.lower() in VIDEO else k  # manda el archivo, se haya puesto como se haya puesto
        if k == "clip" and isinstance(x, str) and insertos is not None:
            en, dura = cuando_
            u = medios.util(r, e.get("de", 0.0), e.get("de", 0.0) + max(0.1, dura * e.get("velocidad", 1)))
            d = _medida({"ruta": r, "util": u})
            esc = min(1, 1080 / min(d["ancho"], d["alto"]))
            x = {"k": len(insertos), "w": round(d["ancho"] * esc / 2) * 2, "h": round(d["alto"] * esc / 2) * 2}
            insertos.append(x | {"ruta": r, "util": u, "de": e.get("de", 0.0), "v": e.get("velocidad", 1), "f0": round(en * FPS), "nf": round(dura * FPS) + 1})
            usados.append(r)
            sale[k] = x
        elif k in ARCHIVOS and x:
            def dire(n):
                if not isinstance(n, str):
                    return _archivos(n, video, usados, insertos, cuando_)
                if n.startswith(("/", "data:")):
                    return n
                r = medios.derecha(busca(video, n))
                if corta and medios.es_foto(r):
                    r = vision.recorte(r)
                usados.append(r)
                return url(r)
            sale[k] = [dire(n) for n in x] if isinstance(x, list) else dire(x)
        else:
            sale[k] = _archivos(x, video, usados, insertos, cuando_)
    return sale


@lru_cache(1)
def _catalogo() -> dict:
    """Las piezas del programa y las del repo que lo lleva dentro."""
    cat, d = lee(APP / "editor/capa/piezas/catalogo.json", {}), sitio().extension
    if not d or not (mas := lee(d / "catalogo.json", {})):
        return cat
    return {**cat, **{k: v if k[0] == "_" else {**v, **({"foto": url(d / "piezas" / k)} if (d / "piezas" / f"{k}.jpg").exists() else {})} for k, v in mas.items()}, "_comunes": cat["_comunes"], "_grupos": {**mas.get("_grupos", {}), **cat["_grupos"]}, **{k: {**cat[k], **mas.get(k, {})} for k in ("_etiquetas", "_opciones")}}


def _parecido(k: str, hay) -> str:
    c = difflib.get_close_matches(k, list(hay), 1, 0.6)
    return f" ¿Querías «{c[0]}»?" if c else ""


def codigo_propio(dir_: Path, est: dict) -> str:
    """El código de las piezas que no son del catálogo: para saber si una que no se conoce la ha hecho alguien."""
    return "\n".join(f.read_text("utf-8") for f in [*a_medida(dir_.name), *map(de_url, [*getattr(extension(), "MODULOS", []), *est.get("modulos", [])])] if f)


def sello_marca(m: dict) -> str:
    """Lo que un vídeo coge de tu marca: los colores y las letras, si su estilo los usa, la voz, si narra, y tu nombre, tu web y tu logo, si alguna pieza los enseña."""
    marca = lee(sitio().raiz / "marca.json", {})
    logo, est = sitio().raiz / str(marca.get("logo") or "-"), estilos.resuelve(m.get("estilo"), marca)
    quien = [marca.get("nombre"), marca.get("usuario"), marca.get("web"), huella_archivo(logo) if logo.is_file() else marca.get("logo")] if tipos_de(m) & {"cierre", "logo", "marca_agua", "perfil"} else []
    return huella(est["vars"], est["voz"] if any(p.get("narra") for p in m.get("planos") or []) else None, quien)


def fresco(video: str, rapido: bool = False) -> bool:
    """Si el vídeo que hay hecho salió del montaje, los archivos y la marca de ahora."""
    codigo = codigo_de(video)
    obra, m = sitio().obra(codigo), lee(carpeta(codigo) / "montaje.json")
    d, l = (lee(obra / x, {}) for x in ("rapido.json" if rapido else "final.json", "linea.json"))
    return ((obra / f"{codigo}{'_rapido' if rapido else ''}.mp4").exists() and all(vale(x.get("de"), m, codigo) for x in (d, l)) and d.get("marca") in (None, sello_marca(m))
            and all((d.get("pesan") or {}).get(k, v) == v for k, v in pesan(m, codigo).items()))


def _fresca(u: str) -> str:
    """Lo hecho a medida lleva su versión en la dirección: si cambia, la vista previa lo vuelve a pedir."""
    f = de_url(u) if u.startswith("/_c/") else None
    return f"{u}?v={f.stat().st_mtime_ns // 1_000_000}" if f else u


def valida(e: dict, donde: str, propias: str = "") -> None:
    """Un campo mal escrito no se ignora: se dice cuál, y cuáles hay. `propias`: el código de las piezas hechas a medida."""
    cat = _catalogo()
    f, tipo = cat.get(e.get("tipo")), str(e.get("tipo"))
    if not f:
        if re.search(rf"\b{re.escape(tipo)}\b['\"]?\s*[(:,}}]", propias):
            return
        piezas = {k: x for k, x in cat.items() if k[0] != "_"}
        cerca = dict.fromkeys([*difflib.get_close_matches(tipo, piezas, 3, 0.6), *[k for k, x in piezas.items() if len(tipo) > 3 and tipo.lower()[:6] in _plana(json.dumps([x["nombre"], x["que"]], ensure_ascii=False))]])
        cuales = " o ".join(f"«{k}» ({piezas[k]['que']['es']})" for k in list(cerca)[:3])
        raise Fallo(f"{donde}: no existe la pieza «{tipo}»." + (f" ¿Será {cuales}?" if cerca else f" Hay: {', '.join(piezas)}"))
    libres = set(cat["_comunes"]) | {"tipo", "o", "al"}
    if e.get("sigue", "cara") not in ("cara", False, None):
        raise Fallo(f"{donde}: `sigue` solo puede ser «cara»")
    for k, x in e.items():
        if k in libres and not (k == "color" and x is not None):
            continue
        d = f["campos"].get(k) or (cat["_comunes"]["color"] if k == "color" else None)
        if d is None:
            raise Fallo(f"{donde}: la pieza «{e['tipo']}» no tiene «{k}».{_parecido(k, [*f['campos'], *cat['_comunes']])} Tiene: {', '.join(f['campos']) or 'nada que tocar'}")
        clase, _, texto = d.partition(" ")
        if "|" in clase and isinstance(x, str) and x not in (hay := clase.rstrip("!").split("|")):
            raise Fallo(f"{donde}: en «{e['tipo']}», «{k}» no puede ser «{x}».{_parecido(x, hay)} Hay: {', '.join(hay)}")
        if clase.rstrip('!') == "c" and isinstance(x, str) and not re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})|acento2?|tinta|papel|fondo", x):
            raise Fallo(f"{donde}: en «{e['tipo']}», «{k}» es un color como «#ff5a36» o uno del estilo: acento, acento2, tinta, papel, fondo. No «{x}»")
        dentro = re.search(r"\{([^}]*)\}", texto)
        if clase[0] == "L" and dentro:
            hay = {q.strip() for q in dentro[1].split(",")} | {"al_decir"}
            for y in x if isinstance(x, list) else [x]:
                if isinstance(y, dict) and (mal := next((q for q in y if q not in hay), None)):
                    raise Fallo(f"{donde}: en «{e['tipo']}», cada uno de «{k}» no tiene «{mal}».{_parecido(mal, hay)} Tiene: {', '.join(sorted(hay))}")
    for k, d in f["campos"].items():
        if e.get("sigue") and k in ("x", "y"):  # el sitio lo pone la cara
            continue
        otros = [q for q, z in f["campos"].items() if f"Igual que `{k}`" in z]
        if d.partition(" ")[0].endswith("!") and e.get(k) in (None, "", []) and not any(e.get(q) not in (None, "") for q in otros):
            raise Fallo(f"{donde}: a la pieza «{e['tipo']}» le falta «{k}»: {d.partition(' ')[2]}")


def _interior(e: dict, ws: list[dict]) -> dict:
    """Los puntos de una lista también pueden aparecer cuando se dicen: `al_decir` dentro de cada uno."""
    for k, x in e.items():
        if isinstance(x, list) and any(isinstance(y, dict) and "al_decir" in y for y in x):
            e[k] = [dict({q: z for q, z in y.items() if q != "al_decir"}, en=round(max(0.0, cuando(y["al_decir"], ws, e["en"])["en"] - 0.08 - e["en"]), 3)) if isinstance(y, dict) and "al_decir" in y else y for y in x]
    return e


def compone(video: str, m: dict | None = None, formato: str | None = None) -> dict:
    """Todo lo que se sabe del vídeo sin renderizar nada: planos, textos, subtítulos y voces. Lo usan el montaje y el Estudio."""
    codigo, dir_ = codigo_de(video), carpeta(video)
    m = m if m is not None else lee(dir_ / "montaje.json")
    if m is None:
        raise Fallo(f"Falta {nombra(dir_)}/montaje.json. Empieza con: vc borrador {codigo}")
    otro = formato and formato != m.get("formato", "9:16")
    if otro:  # el mismo montaje en otro formato: se hace aparte, sin pisar el bueno
        m = {**m, "formato": formato}
    fmt = m.get("formato", "9:16")
    if fmt not in FORMATOS:
        raise Fallo(f"No existe el formato «{fmt}». Hay: {', '.join(FORMATOS)}")
    ext, marca = extension(), lee(sitio().raiz / "marca.json", {})
    est, firma = estilos.resuelve(m.get("estilo"), marca), sello(m, codigo)  # el sello, del montaje como está escrito: la voz y el pulso le ponen luego sus duraciones
    m = voz.prepara(codigo, m, est["voz"])  # con «narra», cada plano dura lo que se tarda en decirlo
    m = _al_pulso(codigo, m, est)
    planos = linea(codigo, m)
    for p in planos:
        if p.get("tapa"):
            _tapa(codigo, p)
        if ab := p.get("abajo"):
            ab = {"clip": ab} if isinstance(ab, str) else ab
            if not isinstance(ab, dict) or not (n := ab.get("clip") or ab.get("imagen")):
                raise Fallo(f'Plano {p["n"]}: «abajo» se escribe {{"clip": "otro.mp4", "de": 2}} o {{"imagen": "foto.jpg"}}')
            o, r = p.get("oye") or p, medios.derecha(busca(codigo, n))
            p["partida"] = True
            p["abajo"] = {"de": max(0.0, juntos.pasa(o["ruta"], r, o["de"]) or 0.0) if "de" not in ab and "clip" in o and not medios.es_foto(r) else 0.0, **ab, "clip": n, "ruta": r}
    _franjas(planos)
    for i, p in enumerate(planos):
        if m.get("micro") and "clip" in p and p.get("audio") is not False and not p.get("congela"):
            _micro(codigo, p, m["micro"])
        if "clip" in p:
            p.setdefault("look", m.get("look", est["look"]))
        if "imagen" in p or p.get("congela"):
            _foto(p, est, FORMATOS[fmt])
        if t := p.pop("entra", None):
            t = {"tipo": t} if isinstance(t, str) else dict(t) if isinstance(t, dict) else {}
            elige = "tipo" not in t or t["tipo"] in est["transicion"]  # «normal», «fuerte» y «suave» son las del estilo
            t["tipo"] = est["transicion"].get(t.get("tipo", "normal"), t.get("tipo", "fundido"))
            if t["tipo"] not in TRANSICIONES and t["tipo"] != "corte":
                raise Fallo(f"Plano {p['n']}: no existe la transición «{t['tipo']}». Hay: {', '.join(TRANSICIONES)}")
            de = planos[i - 1].get("persona") if i else None  # de una persona recortada se sale a corte: al irse ya no hay a quién recortar
            if i and t["tipo"] != "corte" and (de.get("fondo") if isinstance(de, dict) else de) != "fuera":
                p["entra"] = t | {"nf": min(max(2, round(t.pop("dura", TRANSICIONES[t["tipo"]]) * FPS)), p["nf"])} | ({"elige": True} if elige else {})
                x, y = ((q.get("escena") or {}).get("tipo") for q in (planos[i - 1], p))
                if t["tipo"] == "fundido" and x and y and x not in DIBUJOS and (y == "fondo" or y not in DIBUJOS):
                    p["entra"]["turnos"] = True  # dos textos a la vez, uno encima de otro, no se leen: primero se va el uno y luego llega el otro
    total = planos[-1]["fin"]
    dichos = ext.dichos_de(codigo, m, planos, total) if hasattr(ext, "dichos_de") else []
    voces = mezcla.voces(codigo, m, planos, total)
    ws = dicho(planos, voces, dichos)
    # las voces pueden estar puestas con «al_decir» de otra: por eso las piezas van al final
    usados: list[Path] = []
    insertos: list[dict] = []
    _sigue_el_producto(planos)
    # Cada pieza recuerda dónde está escrita (`o`): así el Estudio cambia la que es
    sueltas = [dict(e, o=[-1, j]) for j, e in enumerate(m.get("elementos", []))] + [dict(e, plano=p["n"], o=[p["n"] - 1, j]) for p in planos for j, e in enumerate(p.get("piezas", []))]
    # Lo que el estilo lleva todo el rato (bandas de cine, visor…), salvo que se diga que no: "estilo": {"id": "cine", "siempre": false}
    sueltas = [{"en": 0, "dura": total, **e, "o": None, "encima": True} for e in est["siempre"]] + sueltas
    elementos, propias = [], codigo_propio(dir_, est)
    for e in sueltas:
        if o := e.get("o"):
            valida(e, f"Plano {o[0] + 1}, pieza {o[1] + 1}" if o[0] >= 0 else f"Pieza {o[1] + 1}", propias)
        e = _interior(situa(e, planos, total, ws), ws)
        if e.get("tipo") in SUELTAS and (p := next((p for p in planos if (p.get("entra") or {}).get("turnos") and -0.02 < e["en"] - p["en"] < p["entra"]["nf"] * 0.4 / FPS), None)):
            tarda = p["en"] + round(p["entra"]["nf"] * 0.4) / FPS - e["en"]  # tampoco una letra encima de la que se está yendo
            if e["dura"] - tarda > 0.5:
                e |= {"en": round(e["en"] + tarda, 4), "dura": round(e["dura"] - tarda, 4)}
        if e["dura"] > 0:
            elementos.append(_archivos(e, codigo, usados, insertos, (e["en"], e["dura"])))
    for p, sig in zip(planos, [*planos[1:], {}]):
        if "escena" in p:
            valida(p["escena"], f"Plano {p['n']}", propias)
            e = _interior({"en": p["en"], **p["escena"]}, ws)
            nf = p["nf"] + (sig.get("entra") or {"nf": 0})["nf"]  # sus vídeos siguen mientras el plano siguiente la tapa
            p["escena_"] = _archivos({k: v for k, v in e.items() if k != "en" or "en" in p["escena"]}, codigo, usados, insertos, (p["en"], nf / FPS))
    if hasattr(ext, "elementos"):
        ext.elementos(codigo, m, planos, elementos, dichos)
    obra = sitio().obra(codigo) / f"f{fmt.replace(':', 'x')}" if otro else sitio().obra(codigo) / m["_obra"] if m.get("_obra") else sitio().obra(codigo)
    c = {"codigo": codigo, "dir": dir_, "obra": obra, "m": m, "formato": fmt, "planos": planos, "total": total, "dichos": dichos, "voces": voces, "ws": ws, "elementos": elementos, "estilo": est, "marca": marca, "usados": usados, "insertos": insertos, "sello": firma}
    c["grupos"] = subtitulos({**m, "_elementos": elementos}, planos, ws, voces, dichos, est)
    _compuestos(c)
    c["sonidos"] = mezcla.sonidos(c)
    return c


def _sigue_el_producto(planos: list[dict]) -> None:
    """El mismo producto en 3D en dos planos seguidos, ya llene la pantalla o acompañe a un dato: está ahí, así que ni se apaga ni vuelve a entrar."""
    def suyo(p: dict, empieza: bool) -> tuple | None:
        xs = [(k, e) for k, e in enumerate([p.get("escena") or {}, *p.get("piezas", [])], -1) if e.get("tipo") == "producto3d"]
        if len(xs) != 1:  # varios a la vez son otra cosa: una gama, una comparación
            return None
        k, e = xs[0]
        en = e.get("en", 0)
        entero = en < 0.15 and "al_decir" not in e if empieza else "hasta_decir" not in e and ("dura" not in e or en + e["dura"] > p["fin"] - p["en"] - 0.1)
        return (k, e) if k < 0 or entero else None

    def pon(p: dict, k: int, **mas) -> None:
        if k < 0:
            p["escena"] = {**mas, **p["escena"]}
        else:
            p["piezas"] = [{**mas, **e} if j == k else e for j, e in enumerate(p["piezas"])]

    for a, p in zip(planos, planos[1:]):
        x, y = suyo(a, False), suyo(p, True)
        if x and y and x[1].get("modelo") == y[1].get("modelo"):
            pon(a, x[0], queda=True)
            pon(p, y[0], ya=True)


def _franjas(planos: list[dict]) -> None:
    """De cada clip se usa solo la parte con imagen: hay vídeos que traen franjas negras (cine, un vertical dentro de un horizontal…)."""
    ds = [d for p in planos for d in ((p, p["abajo"]) if p.get("abajo") else (p,)) if "clip" in d]

    def mira(d: dict):
        a = d.get("a", d["de"] + d.get("nf", 60) / FPS)
        return medios.util(d["ruta"], d["de"], max(a, d["de"] + 0.1))
    with ThreadPoolExecutor(4) as ex:
        for d, u in zip(ds, ex.map(mira, ds)):
            if u:
                d["util"] = u


def _lleno(marco) -> bool:
    return not marco or marco == "lleno" or (isinstance(marco, dict) and marco.get("tipo", "lleno") == "lleno" and not marco.get("acerca"))


def _compuestos(c: dict) -> None:
    """Qué fotogramas del vídeo hacen falta dentro de la página, y en cuáles hay que recortar a la persona."""
    planos = c["planos"]
    F = FORMATOS[c["formato"]]
    for i, p in enumerate(planos):
        a, dom = planos[i - 1] if i else None, []
        if "escena" in p:
            p.update(clase="escena", dom=[], masc=[], sigue=0)
            continue
        p["clase"] = "toma"
        per = p.get("persona") or {}
        if isinstance(per, str):
            per = p["persona"] = {"fondo": per}
        if per and (mal := set(per) - {"fondo", "borde", "color", "baja"} or {x for x in [per.get("fondo")] if x and x not in FONDOS}):
            raise Fallo(f"Plano {p['n']}: en «persona» no conozco {', '.join(sorted(map(str, mal)))}. Es {', '.join(FONDOS)}, o {{\"fondo\": …, \"borde\": 14, \"color\": \"#ffffff\", \"baja\": 0.2}}")
        if not _lleno(p.get("marco")) or per.get("fondo"):
            dom.append([p["f0"], p["f0"] + p["nf"]])
        elif a and "escena" not in a and not p.get("entra") and not _lleno(a.get("marco")):  # vuelve de un marco a pantalla llena
            dom.append([p["f0"], p["f0"] + min(p["nf"], round(0.9 * FPS))])
        if t := p.get("entra"):
            dom.append([p["f0"], p["f0"] + t["nf"]])
        p["dom"] = dom
        # La persona se recorta si algo va detrás o si se le cambia el fondo
        masc = [[p["f0"], p["f0"] + p["nf"]]] if per else []
        if isinstance(p.get("marco"), dict) and p["marco"].get("salta"):
            masc = [[p["f0"], p["f0"] + p["nf"]]]
        for e in c["elementos"]:
            if e.get("detras"):
                x, y = max(p["f0"], round(e["en"] * FPS)), min(p["f0"] + p["nf"], math.ceil((e["en"] + e["dura"]) * FPS - 0.05))
                if y > x:
                    masc.append([x, y])
        p["masc"] = _junta(masc)
        _encuadra(p, F)
        if "clip" in p and _lleno(p.get("marco")) and not p.get("abajo") and p["encuadre"].get("modo") != "encajar":  # para la revisión
            if veces := _bordes(p, F["ancho"], F["alto"]):
                p["corta"] = round(sum(bool(((q[:, 2] > 0.07) & (_se_ve(q) > 0.1) & (_se_ve(q) < 0.85)).any()) for q in veces) / len(veces), 2)
        p["cara"] = _cara(p, F["ancho"], F["alto"])
        if p["cara"] and not per and _lleno(p.get("marco")) and any(e.get("detras") and e.get("texto") and e["en"] < p["fin"] - 0.3 and e["en"] + e["dura"] > p["en"] + 0.3 for e in c["elementos"]):
            _con_techo(p, F["ancho"], F["alto"], 0.4 if c["m"].get("_portada") else 0.33)  # en una portada, que se ve en pequeño, manda la letra
        p["caras"] = _caras(p, F["ancho"], F["alto"])
        if any(e["tipo"] in SUELTAS and not e.get("detras") and e["en"] < p["fin"] and e["en"] + e["dura"] > p["en"] for e in c["elementos"]) and (cosa := _cosa(p, F["ancho"], F["alto"])):
            p["cosa"] = cosa
        if not p["cara"] and not p.get("abajo") and (cs := p["caras"] or _caras({**p, "marco": None}, F["ancho"], F["alto"])):  # con marco, para centrarlo en quien se ve
            p["cara"] = max(cs, key=lambda c: c[2])
    for e in c["elementos"]:
        if e.get("sigue"):
            _pega(e, planos, F["ancho"], F["alto"])
    for a, b in zip(planos, planos[1:]):
        if (t := b.get("entra")) and t.pop("elige", False) and t["tipo"] in PARTEN and a.get("caras") and b.get("caras"):
            suyas = (c["estilo"]["transicion"].get(x) for x in ("normal", "fuerte", "suave"))
            b["entra"] = {"tipo": next((x for x in suyas if x and x not in PARTEN), "fundido"), "nf": t["nf"]}
    for a, b in zip(planos, [*planos[1:], None]):
        a["sigue"] = b["entra"]["nf"] if b and b.get("entra") and a["clase"] == "toma" else 0


def _junta(tramos: list) -> list:
    sale = []
    for a, b in sorted(tramos):
        if sale and a <= sale[-1][1]:
            sale[-1][1] = max(sale[-1][1], b)
        else:
            sale.append([a, b])
    return sale


def _encuadra(p: dict, F: dict) -> None:
    """Lo que un cámara hace sin que se lo pidan: no acercarse más de lo que aguanta el clip, buscar a la persona si el vídeo no cabe a lo
    ancho y no cortar a nadie por la mitad de la cara."""
    enc = dict(p.get("encuadre") or {})
    if enc.get("modo") == "encajar" or medios.es_foto(p["ruta"]) and _suelta(p):
        return
    d, W, H = _medida(p), F["ancho"], F["alto"] // (2 if p.get("abajo") else 1)
    p["tope"] = tope = medios.tope(p["ruta"], W, H, p.get("util"))
    z = enc.get("zoom", 1)
    if (quiere := max([*(z if isinstance(z, list) else [z]), *(q[1] for q in enc.get("puntos", []))])) > tope + 0.02:
        p["pedia"] = [round(quiere, 2), tope]
        enc |= {"zoom": [min(x, tope) for x in z] if isinstance(z, list) else min(z, tope)} | ({"puntos": [[q[0], min(q[1], tope), *q[2:]] for q in enc["puntos"]]} if "puntos" in enc else {})
    p["encuadre"] = enc
    if ("clip" in p or medios.es_foto(p["ruta"])) and not {"sigue", "puntos"} & set(enc) and d["ancho"] * H > d["alto"] * W * 1.03:
        if "x" in enc:
            enc["x"] = _sin_cortar(p, W, H)
        elif "clip" in p:
            a, b = sorted(fuente(p, np.array([0, p["nf"] / FPS])))
            veces = [bool(cs) for t, cs in vision.caras(p["ruta"]) if a - 0.15 <= t <= b + 0.15]
            if veces and np.mean(veces) > 0.4:
                enc["sigue"] = "cara"
    if s := _aparta(p, W, H):
        enc["desvia"] = s
    if (ab := p.get("abajo")) and (s := _aparta(_de_abajo(p), W, H)):
        p["abajo"] = {**ab, "encuadre": {**ab["encuadre"], "desvia": s}}


def _bordes(p: dict, W: int, H: int) -> list[np.ndarray]:
    """Las caras del plano ya encuadrado, cada vez que se miró el clip: (x, medio ancho, alto) de cada una."""
    d, veces = _medida(p), []
    pasa, ts, _ = _lente(p, W, H)
    for t, cs in _veces(p):
        if ts.min() - 0.1 <= t <= ts.max() + 0.1 and (c := np.array([q[:5] for q in cs if q[4] > 0.4], float)).size:
            q = pasa(np.full(len(c), int(np.argmin(np.abs(ts - t)))), *c[:, :3].T)
            veces.append(np.stack([q[:, 0], q[:, 2] * H / W * c[:, 3] * d["ancho"] / (c[:, 2] * d["alto"]) * 0.58, q[:, 2]], 1))
    return veces


def _se_ve(q: np.ndarray, s: float = 0) -> np.ndarray:
    """Qué parte de cada cara queda dentro de la pantalla, corriendo el encuadre `s`."""
    return np.clip(np.minimum(q[:, 0] - s + q[:, 1], 1) - np.maximum(q[:, 0] - s - q[:, 1], 0), 0, None) / (2 * q[:, 1])


def _sin_cortar(p: dict, W: int, H: int) -> float:
    """Con el trozo ya elegido: si el borde corta una cara, se corre lo justo para que se vea entera o para que no se vea."""
    enc, d, veces, se_ve = p["encuadre"], _medida(p), _bordes(p, W, H), _se_ve
    if not veces:
        return enc["x"]
    manda = [int(np.argmax(se_ve(q) * q[:, 2])) if (se_ve(q) > 0.5).any() else None for q in veces]

    def coste(s: float) -> float:
        mal = 0.0
        for q, m in zip(veces, manda):
            v = se_ve(q, s)
            mal += float((((v > 0.06) & (v < 0.98)) * np.minimum(1, q[:, 2] / 0.12)).sum()) * 1.5 + (3 if m is not None and v[m] < 0.98 else 0)
        return mal / len(veces) + abs(s)
    s = min(np.arange(-0.5, 0.51, 0.02), key=coste)
    if coste(s) > coste(0) - 0.15:
        return enc["x"]
    z, sobra = enc.get("zoom", 1), d["ancho"] * max(W / d["ancho"], H / d["alto"])
    w = W / (float(np.mean(z)) if isinstance(z, list) else z)
    return round(float(np.clip(enc["x"] + s * w / max(1, sobra - w), 0, 1)), 3)


def _aparta(p: dict, W: int, H: int) -> float:
    """Siguiendo a alguien, el borde puede cortar la cara de quien tiene al lado: la cámara se corre lo justo para que no asome, o para que se
    vea entera. En anchos de pantalla."""
    if not p["encuadre"].get("sigue") or "clip" not in p or max((len(cs) for _, cs in vision.caras(p["ruta"])), default=0) < 2:
        return 0.0
    veces = _bordes(p, W, H)
    if not veces or max(map(len, veces)) < 2:
        return 0.0
    libre = _lente(p, W, H)[0].libre

    def coste(s: float) -> float:
        mal = 0.0
        for q in veces:
            v, yo = _se_ve(q, s), int(np.argmin(np.abs(q[:, 0] - 0.5)))
            corta = ((v > 0.04) & (v < 0.98)) * np.minimum(1, q[:, 2] / 0.12)
            corta[yo] = 0
            mal += float(corta.sum()) * 1.5 + (3 if v[yo] < 0.98 else 0) + max(0.0, abs(q[yo, 0] - s - 0.5) - 0.17) * 8
        return mal / len(veces) + abs(s) * 0.6
    s = min((x for x in np.arange(-0.3, 0.301, 0.02) if libre[0] <= x <= libre[1]), key=coste, default=0.0)
    return round(float(s), 2) if coste(s) < coste(0) - 0.1 else 0.0


def _cosa(p: dict, W: int, H: int) -> list | None:
    """En una foto sin gente, lo que ocupa en la pantalla lo que destaca (un producto, un plato): [izq, arriba, der, abajo], de 0 a 1. Es
    donde no van las letras."""
    if "imagen" not in p or p.get("caras") or p.get("abajo") or not _lleno(p.get("marco")) or _suelta(p) or p["encuadre"].get("modo") == "encajar":
        return None
    try:
        c = vision.capas(p["ruta"])
    except (Fallo, OSError):
        return None
    if not c or not c["una"]:
        return None
    a, b, x, y = c["caja"]
    pasa, i = _lente(p, W, H)[0], np.array([0, 0, p["nf"] - 1, p["nf"] - 1])
    q = pasa(i, np.array([a, x] * 2), np.array([b, y] * 2), np.zeros(4))
    return [round(float(v), 3) for v in np.clip([q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()], 0, 1)]


def _con_techo(p: dict, W: int, H: int, hasta: float = 0.33) -> None:
    """Un título detrás de alguien pegado al borde de arriba no tiene dónde ponerse: se le añade techo hasta que quepa."""
    enc = p.get("encuadre", {})
    if not enc.get("sigue") or "aire" in enc or "puntos" in enc or p["cara"][1] - p["cara"][2] * 0.95 < 0.01:
        return
    for aire in np.arange(0, 0.29, 0.02):
        q = dict(p, encuadre={**enc, "aire": round(float(aire), 2)})
        q["cara"] = _cara(q, W, H)
        if not q["cara"] or q["cara"][1] >= min(hasta, enc.get("altura_cara", 1)):
            break
    if aire and q["cara"]:
        p.update(encuadre=q["encuadre"], cara=q["cara"])


def _de_abajo(p: dict) -> dict:
    """La mitad de abajo de una pantalla partida, como si fuera otro plano."""
    ab = p["abajo"]
    return {**p, "velocidad": 1, "rampa_": None, "reves": None, "congela": None, "encuadre": {}, "util": None, **ab, "a": ab["de"] + p["nf"] / FPS, "abajo": None}


def _lente(p: dict, W: int, H: int):
    """Por dónde pasa el clip en la pantalla: una función que lleva (fotograma, x, y, alto) del clip al plano ya encuadrado, todo de 0 a 1."""
    enc, d = {k: x for k, x in p.get("encuadre", {}).items() if k not in ("modo", "sigue", "recorta")}, _medida(p)
    ts = fuente(p, np.arange(p["nf"]) / FPS)
    q = camara.sigue(_pista(p), ts)
    _, alto, q2 = camara.techo(enc, d["ancho"], d["alto"], q)
    esc = max(W / d["ancho"], H / alto)
    Ws, Hs, pon = d["ancho"] * esc, alto * esc, alto - d["alto"]
    c = camara.camino({k: x for k, x in enc.items() if k != "aire"}, p["nf"], W, H, Ws, Hs, q2 if p.get("encuadre", {}).get("sigue") else None)

    def pasa(i, x, y, h):
        if pon:
            y, h = (y * d["alto"] + pon) / alto, h * d["alto"] / alto
        return np.stack([(x * Ws - c["cx"][i]) * c["z"][i] / W + 0.5, (y * Hs - c["cy"][i]) * c["z"][i] / H + 0.5, h * Hs * c["z"][i] / H], 1)
    w = W / c["z"].min()
    pasa.libre = (float((w / 2 - c["cx"].min()) / w), float((Ws - w / 2 - c["cx"].max()) / w))  # lo que se puede correr sin salirse, en anchos de pantalla
    return pasa, ts, q


def _en_pantalla(p: dict, W: int, H: int, pegado: bool = False) -> np.ndarray | None:
    """(x, y, alto) de la cara principal en cada fotograma del plano ya encuadrado, de 0 a 1."""
    if "ruta" not in p or p.get("abajo") or p.get("encuadre", {}).get("modo") == "encajar":
        return None
    pista = _pista(p)
    if medios.es_foto(p["ruta"]):
        if not pista or _suelta(p):
            return None
    elif len([t for t, *_ in pista if p["de"] - 0.3 <= t <= max(p["a"], p["de"]) + 0.3]) < min(2, (p["a"] - p["de"]) * 2):
        return None
    pasa, ts, q = _lente(p, W, H)
    if q is None:
        return None
    v = pasa(np.arange(p["nf"]), *(camara.sigue(pista, ts, True) if pegado else q).T)
    return v if 0 < np.median(v[:, 0]) < 1 else None


def _cara(p: dict, W: int, H: int) -> list | None:
    """[x, y, alto] de la cara en el plano, para no taparla y para centrar los marcos."""
    q = _en_pantalla(p, W, H)
    return None if q is None else [round(float(x), 3) for x in np.median(q, 0)]


def _caras(p: dict, W: int, H: int) -> list:
    """Todas las que se ven en el plano, no solo la principal: [[x, y, alto], …] contando lo que se mueven. Con la pantalla partida, las de
    las dos mitades. Es lo que no se puede tapar con letras."""
    if not _lleno(p.get("marco")) or "ruta" not in p or medios.es_foto(p["ruta"]) and _suelta(p):
        return []
    if p.get("abajo"):
        return [[x, round((y + k) / 2, 3), round(h / 2, 3)] for k, q in enumerate(({**p, "abajo": None}, _de_abajo(p))) for x, y, h in _caras(q, W, H // 2)]
    if p.get("encuadre", {}).get("modo") == "encajar":
        return []
    pasa, ts, _ = _lente(p, W, H)
    veces = [(t, cs) for t, cs in _veces(p) if ts.min() - 0.1 <= t <= ts.max() + 0.1]
    if not veces:  # un plano más corto que lo que va de una mirada a otra
        veces = sorted(_veces(p), key=lambda v: abs(v[0] - ts[0]))[:1]
    grupos = []
    for t, cs in veces:
        i = np.full(len(cs), int(np.argmin(np.abs(ts - t))))
        for x, y, h in pasa(i, *np.array([c[:3] for c in cs], float).T) if cs else []:
            if not (0.02 < x < 0.98 and 0.02 < y < 0.98 and h > 0.04):
                continue
            g = min(grupos, key=lambda g: abs(g[-1][0] - x) + abs(g[-1][1] - y), default=None)
            if g and abs(g[-1][0] - x) * W < h * H * 1.1 and abs(g[-1][1] - y) < h * 1.1:
                g.append((x, y, h))
            else:
                grupos.append([(x, y, h)])
    salen = []
    for g in grupos:
        if len(g) >= max(1, len(veces) * 0.25):
            x, h = np.median([c[0] for c in g]), np.median([c[2] for c in g])
            a, b = np.percentile([c[1] for c in g], (10, 90))
            salen.append([round(float(x), 3), round(float((a + b) / 2), 3), round(float(h + (b - a) / 1.1), 3)])
    # dentro de una cara grande a veces cree ver otra pequeña
    return [c for c in salen if not any(o[2] > c[2] * 1.5 and abs(o[0] - c[0]) * W < o[2] * H * 0.62 and abs(o[1] - c[1]) < o[2] * 0.7 for o in salen)]


def _altura_subs(c: dict, y: float) -> tuple[float, dict]:
    """Los subtítulos no tapan caras. Se busca la altura más cercana a la del estilo que las deje libres a todas, para que no anden
    saltando de un sitio a otro; si no la hay, se mueven solo en los planos que haga falta."""
    F = FORMATOS[c["formato"]]
    H, z, alto, lado = F["alto"], zona_libre(c), 170 if F["alto"] > F["ancho"] else 130, 0.5 if F["alto"] > F["ancho"] else 0.26
    con = [p for p in c["planos"] if p.get("caras") and any(g["en"] < p["fin"] and g["fin"] > p["en"] for g in c["grupos"])]
    tapa = lambda p, v: any(abs(x - 0.5) < lado and v < (cy + h * 0.62) * H and v + alto > (cy - h * 0.5) * H for x, cy, h in p["caras"])
    # En una pantalla partida, su sitio es la costura: no pisa a ninguno de los dos y se lee mirando a cualquiera
    medio = round(H / 2 - alto * 0.42)
    costura = {p["n"]: medio for p in con if p.get("abajo") and H > F["ancho"] and not tapa(p, medio) and not tapa(p, medio - 70)}
    for p in con:
        p["costura"] = medio if p["n"] in costura else None
    con = [p for p in con if p["n"] not in costura]
    if not any(tapa(p, y) for p in con):
        return y, costura
    sitios = sorted(range(z["arriba"] + 60, z["abajo"] - alto + 1, 10), key=lambda v: abs(v - y))
    if (v := next((v for v in sitios if not any(tapa(p, v) for p in con)), None)) is not None and abs(v - y) < H * 0.16:
        return v, costura
    return y, costura | {p["n"]: v for p in con if tapa(p, y) and (v := next((v for v in sitios if not tapa(p, v)), None)) is not None}


def _pega(e: dict, planos: list[dict], W: int, H: int) -> None:
    """Una pieza con `sigue: "cara"` lleva por dónde va la cara: [[segundo, x, y, alto], …], contado desde que sale la pieza."""
    p = next((p for p in planos if e["en"] + min(e["dura"], 1) / 2 < p["fin"]), planos[-1])
    q = _en_pantalla(p, W, H, True) if p["clase"] == "toma" else None
    if q is None:
        raise Fallo(f"Plano {p['n']}: la pieza «{e['tipo']}» no puede seguir a nadie: ahí no se ve ninguna cara. Quita `sigue` o cambia el encuadre")
    en = max(e["en"], p["en"])
    e.update(en=round(en, 3), dura=round(min(e["dura"] - (en - e["en"]), p["fin"] - en), 3))
    e["pista"] = [[round(p["en"] + i / FPS - en, 3), *(round(float(x), 4) for x in q[i])] for i in sorted({*range(0, p["nf"], 3), p["nf"] - 1})]


def zona_libre(c: dict) -> dict:
    """La zona segura del formato, sin lo que tapen las bandas negras del estilo (el mismo alto que en `estilos/cine/piezas.js`)."""
    F = FORMATOS[c["formato"]]
    z, H, W = F["zona"], F["alto"], F["ancho"]
    if c["m"].get("_portada"):  # en una portada no salen los botones de las redes: el título va centrado de verdad
        z = {**z, "der": W - z["izq"]}
    if not (b := next((e for e in c["elementos"] if e["tipo"] == "bandas"), None)):
        return z
    alto = b.get("alto") or round(H * 0.062 if H >= W else (H - W / 2.35) / 2)
    return {**z, "arriba": max(z["arriba"], alto + 20), "abajo": min(z["abajo"], H - alto - 20)}


def datos_capa(c: dict, W: int, H: int) -> dict:
    """Lo que necesita la página para pintar todo lo que no es vídeo en bruto."""
    F, s, z = FORMATOS[c["formato"]], c["estilo"]["subtitulos"], zona_libre(c)
    cfg = c["m"].get("subtitulos")
    cfg = {**s, **(cfg if isinstance(cfg, dict) else {})}
    y = cfg.get("y", s.get("y"))
    if cfg.get("modo") == "franja" and s.get("modo") != "franja" and "y" not in (c["m"]["subtitulos"] if isinstance(c["m"].get("subtitulos"), dict) else {}) and isinstance(y, (int, float)):
        y = max(y, 1310)  # abajo, donde se busca una frase entera
    if not isinstance(y, (int, float)) or F["alto"] != 1920:
        y = z["arriba"] + (z["abajo"] - z["arriba"]) * {"arriba": 0.03, "centro": 0.42, "abajo": 0.84 if F["alto"] < 1920 else 0.76}.get(y if isinstance(y, str) else "abajo", 0.8)
    y, subs = (y, {}) if isinstance(cfg.get("y"), (int, float)) and isinstance(c["m"].get("subtitulos"), dict) and "y" in c["m"]["subtitulos"] else _altura_subs(c, y)

    def firma(e, extra=""):
        s = json.dumps({k: v for k, v in e.items() if k != "o"} if isinstance(e, dict) else e, ensure_ascii=False, sort_keys=True, default=str)
        clips_ = [(huella_archivo(x["ruta"]), x["de"], x["v"], x["f0"]) for x in c["insertos"] if f'"k": {x["k"]}, "w"' in s]
        return huella(s, [huella_archivo(p) for p in c["usados"] if url(p) in s], clips_, extra)

    propios, ext = a_medida(c["codigo"]), getattr(extension(), "MODULOS", [])
    planos = [{"n": p["n"], "f0": p["f0"], "nf": p["nf"], "en": p["en"], "clase": p["clase"], "dom": p["dom"], "marco": p.get("marco"), "persona": p.get("persona"), "cara": p.get("cara"),
               **({k: p[k] for k in ("caras", "cosa") if p.get(k)}), **({"sub": subs[p["n"]]} if p["n"] in subs else {}), **({"costura": p["costura"]} if p.get("costura") else {}), **({"entra": p["entra"]} if p.get("entra") else {}), **({"e": p["escena_"]} if p["clase"] == "escena" else {}), "h": firma(p.get("escena_"), "") if p["clase"] == "escena" else clave(p, W, H, p["sigue"]) + firma([p.get("marco"), not _lleno(p.get("marco")) and p.get("cara")])} for p in c["planos"]]
    est = {k: v for k, v in c["estilo"].items() if k in ("id", "clase", "vars", "mov")} | {k: [*map(_fresca, c["estilo"].get(k, []))] for k in ("hojas", "modulos")}
    sobra = max(0, round((F["alto"] - F["ancho"] * 4 / 3) / 2))  # en el perfil, las portadas verticales se ven en 3:4
    return {"ancho": W, "alto": H, "W": F["ancho"], "H": F["alto"], "zona": z, **({"cuadricula": [30, sobra + 30, F["ancho"] - 30, F["alto"] - sobra - 30]} if c["m"].get("_portada") else {}), "fps": FPS, "fotogramas": round(c["total"] * FPS), "hilos": vision.hilos(), "idioma": c["m"].get("idioma", c["marca"].get("idioma", "es")),
            "estilo": est, "marca": _archivos({k: v for k, v in c["marca"].items() if k in ("nombre", "usuario", "web", "logo", "color", "color2")}, c["codigo"], []), "modulos": [*ext, *(_fresca(url(p)) for p in propios)], "capas": capas(c),
            "mascara": [t for p in c["planos"] for t in p["masc"]], "planos": planos, "insertos": [{k: x[k] for k in ("k", "f0", "nf", "url") if k in x} for x in c["insertos"]],
            "usa_base": _usa_base(c), "elementos": [dict(e, firma_=firma(e)) for e in c["elementos"]],
            "subtitulos": {"grupos": c["grupos"], "y": round(y), "modo": cfg.get("modo", "palabras"), **({"ancho": cfg["ancho"]} if cfg.get("ancho") else {}), **({"tam": tam_subs(cfg)} if tam_subs(cfg) != 1 else {}), **({"nombres": False} if cfg.get("nombres") is False else {})}}


def capas(c: dict) -> list[str]:
    return ["base", *(["rastro"] if any(p["sigue"] for p in c["planos"]) else []), *(["mascara"] if any(p["masc"] for p in c["planos"]) else [])]


def _usa_base(c: dict) -> list:
    return _junta([[round(e["en"] * FPS), round((e["en"] + e["dura"]) * FPS) + 1] for e in c["elementos"] if e["tipo"] in USAN_BASE or e.get("usa_base")])


def _inserto(x: dict, salen: str, *sale) -> None:
    """Los fotogramas de un clip que va dentro de una pieza, a su velocidad. `salen`: con qué colores se guardan."""
    v, d, u = x["v"], medios.datos(x["ruta"]), x.get("util")
    m = _medida(x)
    corta = f"crop={m['ancho']}:{m['alto']}:{round(d['ancho'] * u[0] / 2) * 2}:{round(d['alto'] * u[1] / 2) * 2}," if u else ""
    dura = x["nf"] / FPS
    ffmpeg("-ss", f"{x['de']:.3f}", "-t", f"{dura * v + 0.2:.3f}", "-i", x["ruta"], "-vf",
           f"{','.join(medios.colores(x['ruta']))},{corta}setpts=(PTS-STARTPTS)/{v},fps={FPS},scale={x['w']}:{x['h']}:{salen},tpad=stop_mode=clone:stop_duration={dura:.2f},trim=end_frame={x['nf']}", "-an", "-frames:v", x["nf"], *sale)


def _une(trozos: list[Path], sale: Path) -> Path:
    lista = a_medias(sale).with_suffix(".txt")
    lista.write_text("".join(en_lista(t) for t in trozos), "utf-8")
    ffmpeg("-f", "concat", "-safe", 0, "-i", lista, "-c", "copy", sale)
    lista.unlink()
    return sale


def _planos(c: dict, W: int, H: int) -> list[tuple[Path, Path | None]]:
    cache = c["obra"] / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        return list(ex.map(lambda p: plano(p, W, H, cache, p["sigue"]), c["planos"]))


def _mascaras(c: dict, trozos: list, fino: bool, ya: bool = False) -> dict[int, Path]:
    """n de plano → vídeo en gris con la silueta, del mismo largo que el plano. Con `ya`, si falta la de un plano recién recortado, la de antes."""
    salen = {}
    for p, (s, _) in zip(c["planos"], trozos):
        if p["masc"]:
            t = [(a - p["f0"], b - p["f0"]) for a, b in p["masc"]]
            sale = s.with_name(_nombre_mascara(p, s.stem[2:], fino))
            if ya and not sale.exists() and (g := _mascara_prima(p, s.parent, fino)):
                de, f = g
                x = sale.with_name(f"mm_{huella(sale.name, de, f.name)}.mp4")
                if not x.exists():
                    tmp, antes = a_medias(x), f"tpad=start={-de}:start_mode=clone," if de < 0 else f"trim=start_frame={de},setpts=PTS-STARTPTS," if de else ""
                    ffmpeg("-i", f, "-vf", f"{antes}tpad=stop_mode=clone:stop_duration=20,trim=end_frame={p['nf']}", "-frames:v", p["nf"], "-c:v", "libx264", "-preset", "ultrafast", "-crf", 14, "-pix_fmt", "yuv420p", *medios.EN_HD, tmp)
                    acaba(tmp, x)
                salen[p["n"]] = x
                continue
            foto_, capas_ = medios.es_foto(p["ruta"]), p.get("capas_")
            quieta = capas_["figura"] if capas_ else vision.silueta_parada(p["ruta"], p.get("de", 0)) if (not medios.transparente(p["ruta"]) if foto_ else p.get("congela")) and not p.get("abajo") and not sale.exists() else None
            if quieta and not sale.exists():  # la misma cámara, pero sobre la silueta
                W, H = medios.datos(s)["ancho"], medios.datos(s)["alto"]
                k, tmp, enc = min(1, 540 / min(W, H)), a_medias(sale), p.get("encuadre", {})
                enc = enc if not foto_ or enc.get("modo") == "encajar" else {q: x for q, x in enc.items() if q != "modo"}
                ffmpeg("-i", quieta, "-vf", f"{'format=rgba,alphaextract,format=yuv444p,' if capas_ else ''}{_ventana(p['ruta'], p, W, H, enc, p['nf'], True, {**capas_, 'delante': True} if capas_ else None)},scale={round(W * k / 2) * 2}:{round(H * k / 2) * 2},scale=out_range=tv,format=yuv420p",
                       "-frames:v", p["nf"], "-r", FPS, "-g", 15, "-c:v", "libx264", "-preset", "veryfast", "-crf", 12, *medios.EN_HD, "-video_track_timescale", 30000, tmp)
                acaba(tmp, sale)
            salen[p["n"]] = vision.mascara(s, t, sale, fino)
            escribe(sale.with_suffix(".json"), {"es": _es_mascara(p, fino), "de": p.get("de", 0), "a": p.get("a", 0)})
    return salen


REJA = 36  # columnas de la rejilla con la que la página sabe dónde está la persona (`capa.js` usa la misma)
DIBUJOS = {"fondo", "foto", "fotos", "mapa", "producto3d", "logo", "marca", "icono", "vitrina", "antes_despues", "lupa", "confeti", "estallido"}  # escenas que son una imagen, sin texto que leer
SUELTAS = {"titular", "gancho", "palabra", "dato", "cita", "fecha", "nombre", "texto", "numeral", "cuenta_atras", "precio"}  # piezas de letra sin fondo: tienen que leerse sobre lo que haya


@lru_cache(512)
def _rejilla(video: Path, de: float, dura: float, filas: int, fps: int = 6, menos: bool = False) -> np.ndarray:
    """La luz media de cada casilla mientras dura; con `menos`, la de su peor momento."""
    crudo = corre(["ffmpeg", "-v", "error", "-ss", de, "-t", dura, "-i", video, "-vf", f"fps={fps},scale={REJA}:{filas}:flags=area:in_range=tv:out_range=pc,format=gray", "-f", "rawvideo", "-"]).stdout
    x = np.frombuffer(crudo, np.uint8)
    if len(x) < REJA * filas:
        return np.zeros((filas, REJA))
    x = x[: len(x) // (REJA * filas) * REJA * filas].reshape(-1, filas, REJA)
    return (np.percentile(x, 12, axis=0) if menos else x.mean(0)) / 255


@lru_cache(256)
def _luces(video: Path, filas: int) -> np.ndarray:
    """La luz de un plano en una rejilla, tres veces por segundo."""
    x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=3,scale={REJA}:{filas}:flags=area:in_range=tv:out_range=pc,format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8)
    return x[: len(x) // (REJA * filas) * REJA * filas].reshape(-1, filas, REJA) / 255


def _luz_subs(c: dict, trozos: list) -> None:
    """Cuánta luz hay detrás de cada subtítulo, fila a fila de la pantalla: la letra clara sobre algo blanco lleva más contorno."""
    F = FORMATOS[c["formato"]]
    filas, lado = round(REJA * F["alto"] / F["ancho"]), REJA // 6
    tomas = [(p, s) for p, (s, _) in zip(c["planos"], trozos) if p["clase"] == "toma" and _lleno(p.get("marco"))]
    with ThreadPoolExecutor(3) as ex:
        luces = list(ex.map(lambda x: _luces(x[1], filas), tomas))
    for g in c["grupos"]:
        g.pop("luz", None)
        ve = [x[max(0, int((g["en"] - p["en"]) * 3)):int((g["fin"] - p["en"]) * 3) + 1, :, lado:-lado] for (p, _), x in zip(tomas, luces) if g["en"] < p["fin"] - 0.05 and g["fin"] > p["en"] + 0.05]
        if ve := [np.percentile(x, 80, axis=(0, 2)) for x in ve if len(x)]:
            luz = np.max(ve, 0)
            if luz.max() > 0.55:
                g["luz"] = "".join(map(str, np.clip(luz * 9.99, 0, 9).astype(int)))


def _ocupacion(c: dict, mask: dict[int, Path], trozos: list) -> None:
    """Qué zona de la pantalla tapa la persona mientras se ve cada cosa que va detrás de ella y cuánta luz hay: la página coloca el
    texto donde se lea y, si el fondo es del mismo tono que las letras, lo oscurece. De la letra suelta de delante, solo la luz."""
    F = FORMATOS[c["formato"]]
    filas = round(REJA * F["alto"] / F["ancho"])

    def mira(e):
        tapa, luz, dura, baja = 0.0, 0.0, 0.0, np.ones((filas, REJA))
        for p, (s, _) in zip(c["planos"], trozos) if e.get("detras") or e["tipo"] in SUELTAS else ():
            a, b = max(e["en"] + 0.2, p["en"]), min(e["en"] + e["dura"] - 0.1, p["en"] + p["nf"] / FPS)
            if b - a > 0.1 and (p["n"] in mask if e.get("detras") else p["clase"] == "toma" and _lleno(p.get("marco"))):
                de, d = round(a - p["en"], 2), round(b - a, 2)
                tapa, luz, dura = tapa + (_rejilla(mask[p["n"]], de, d, filas) * d if e.get("detras") else 0), luz + _rejilla(s, de, d, filas, 6 if e.get("detras") else 2) * d, dura + d
                baja = baja if e.get("detras") else np.minimum(baja, _rejilla(s, de, d, filas, 2, True))
        if dura:
            en_letras = lambda x: "".join(map(str, np.clip(x / dura * 9.99, 0, 9).astype(int).flatten()))
            e.update({"claro": en_letras(luz)}, **({"ocupa": en_letras(tapa)} if e.get("detras") else {"oscuro": en_letras(baja * dura)}))
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(mira, c["elementos"]))
    _luz_subs(c, trozos)


def _nombre_mascara(p: dict, clave_: str, fino: bool) -> str:
    return f"m_{clave_}_{huella(5, [(a - p['f0'], b - p['f0']) for a, b in p['masc']], fino)}.mp4"


def _es_mascara(p: dict, fino: bool) -> str:
    return huella(fino, str(p.get("ruta")), {k: p.get(k) for k in ("velocidad", "encuadre", "estabilizar", "fondo", "abajo", "congela", "util")})


def _mascara_prima(p: dict, cache: Path, fino: bool) -> tuple[int, Path] | None:
    """La silueta ya hecha del mismo clip con otros cortes que más se parezca, y en qué fotograma suyo empieza este plano."""
    es, mejor = _es_mascara(p, fino), (0.3, None)
    for f in cache.glob("m_*.json"):
        d = lee(f, {})
        if d.get("es") == es and (g := f.with_suffix(".mp4")).exists():
            comun_ = min(d["a"], p["a"]) - max(d["de"], p["de"])
            if comun_ > mejor[0]:
                mejor = (comun_, (round((p["de"] - d["de"]) / p.get("velocidad", 1) * FPS), g))
    return mejor[1]


def monta(video: str, rapido: bool = False, hasta: float | None = None, avance=lambda x, que: None, formato: str | None = None) -> Path:
    with solo_uno(sitio().obra(codigo_de(video)) / "montar"):  # dos a la vez del mismo vídeo se pisarían
        return _monta(video, rapido, hasta, avance, formato)


def _monta(video: str, rapido: bool, hasta: float | None, avance, formato: str | None) -> Path:
    # Primero lo rápido: si algo del JSON está mal, que falle antes de renderizar
    c = compone(video, formato=formato)
    codigo, planos, total, F = c["codigo"], c["planos"], c["total"], FORMATOS[c["formato"]]
    W, H = mitad(F) if rapido else (F["ancho"], F["alto"])
    obra = c["obra"]
    obra.mkdir(parents=True, exist_ok=True)
    avance(0.02, "planos")
    with ThreadPoolExecutor(1) as ex:
        suena = ex.submit(mezcla.sonoriza, c, obra / "sonido.wav")
        trozos = _planos(c, W, H)
        base = _une([s for s, _ in trozos], obra / "base.mp4")
        avance(0.3, "capa")
        capa, r = pinta(c, W, H, trozos, base, avance)
        suena.result()
    fuera, avisos = r["fuera"], r.get("avisos", {})
    for que, caja in fuera.items():
        aviso(f"{que} se sale de la zona segura: {caja} (izq, arriba, der, abajo)")
    avance(0.86, "final")
    final = obra / f"{codigo}{'_rapido' if rapido else ''}.mp4"
    grano = c["m"].get("look", {}).get("grano") if isinstance(c["m"].get("look"), dict) else None
    grano = c["estilo"]["grano"] if grano is None else grano
    # Sin `accurate_rnd`, ffmpeg oscurece un poco lo que pasa por la página y se nota el salto al acabar una transición
    fino = medios.JUSTO
    graf, extra = f"[1:v]scale=out_color_matrix=bt709:out_range=tv:{fino},format=yuva420p[t];[0:v][t]overlay=format=yuv420:eof_action=pass", []
    if op := r.get("opacos"):  # los fotogramas dibujados enteros van en JPEG y aparte: cada tramo, a su sitio
        lista = obra / "opacos.txt"
        lista.write_text("".join(en_lista(capa / "o" / f"{i:05d}.jpg", 1 / FPS) for a, b in op for i in range(a, b)), "utf-8")
        pts, n = "N", 0
        sitios = []
        for a, b in op:
            sitios.append((n, a - n))
            n += b - a
        def arbol(i, j):
            return f"{sitios[i][1]}" if j - i == 1 else f"if(lt(N,{sitios[(i + j) // 2][0]}),{arbol(i, (i + j) // 2)},{arbol((i + j) // 2, j)})"
        ve = "+".join(f"between(t,{(a - 0.5) / FPS:.4f},{(b - 0.5) / FPS:.4f})" for a, b in op)  # por tiempo: contando fotogramas, algunos ffmpeg se adelantan y pierden los tres últimos
        extra = ["-f", "concat", "-safe", 0, "-i", lista]
        graf = (f"[3:v]settb=1/{FPS},setpts='{pts}+{arbol(0, len(sitios))}',scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv:{fino},format=yuv420p[o];" + graf
                + f"[q];[q][o]overlay=format=yuv420:eof_action=repeat:enable='{ve}'")
    graf += f"{f',noise=c0s={grano}:c0f=t+u' if grano else ''},format=yuv420p,{medios.SON_709}[v]"
    ffmpeg("-i", base, "-framerate", FPS, "-i", capa / "%05d.png", "-i", obra / "sonido.wav", *extra, "-filter_complex", graf, "-map", "[v]", "-map", "2:a", *(["-t", hasta] if hasta else []),
           "-c:v", "libx264", "-preset", "veryfast" if rapido else "fast", "-crf", 24 if rapido else 17, "-maxrate", "16M", "-bufsize", "32M", "-profile:v", "high", *medios.EN_HD, "-g", 60, "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", tmp := a_medias(final))
    acaba(tmp, final, igual=False)  # hasta que no está entero no pisa al anterior
    escribe(obra / "linea.json", {"total": total, "formato": c["formato"], "planos": [{k: (str(v) if isinstance(v, Path) else v) for k, v in p.items() if k not in ("abajo", "escena_", "capas_", "oye")} for p in planos], "subtitulos": c["grupos"],
                                  "elementos": [{k: v for k, v in e.items() if k != "boca"} for e in c["elementos"]], "fuera": fuera, "avisos": avisos, "letra": r.get("letra", {}), "dicho": [{k: w[k] for k in ("t", "en", "fin", "raro", "suena", "mudo", "duda") if k in w} for w in c["ws"]], "de": c["sello"]})
    if not hasta:
        escribe(obra / ("rapido.json" if rapido else "final.json"), {"de": c["sello"], "marca": sello_marca(c["m"]), "pesan": pesan(c["m"], codigo)})  # de qué salió: así no se entrega ni se revisa uno viejo
    avance(1, "hecho")
    di(f"{nombra(final)} · {total:.1f} s · {len(planos)} planos · {final.stat().st_size / 1e6:.1f} MB")
    return final


def _sal(datos: dict) -> str:
    """Si cambia el estilo o el propio dibujante, lo ya dibujado no vale."""
    capa = APP / "editor/capa"
    ajenos = [vision_ for vision_ in (sitio().extension.glob("*.js") if sitio().extension else [])]
    return huella(VERSION, [huella_archivo(f) for f in sorted([*capa.glob("*.*"), *capa.glob("piezas/*.js"), *ajenos])], datos["estilo"], datos["marca"], datos["ancho"], datos["W"], datos["idioma"], *([datos["subtitulos"].get(k) for k in ("modo", "y", "ancho", "tam")]))


def pinta(c: dict, W: int, H: int, trozos: list, base: Path, avance=lambda x, que: None, solo: list[int] | None = None) -> tuple[Path, dict]:
    """Dibuja la capa: un PNG por fotograma, transparente donde se ve el vídeo tal cual. Con `solo`, unos pocos y al lado de `base`."""
    obra, mask = c["obra"], _mascaras(c, trozos, c["m"].get("persona_fina", False))
    _ocupacion(c, mask, trozos)
    datos = datos_capa(c, W, H)
    capa, almacen = base.with_name("capa") if solo else obra / f"capa_{W}", obra / f"dibujos_{W}"
    ests = [huella_archivo(f) for f in c["estilo"]["archivos"]] + [huella_archivo(de) for u in datos["modulos"] if (de := _de(u))]
    sal = huella(_sal(datos), ests)
    marca = huella(sal, datos)
    if not solo and lee(capa / "hecha.json", {}).get("huella") == marca:
        return capa, lee(capa / "hecha.json")
    cuadros = base.with_name("cuadros") if solo else obra / f"cuadros_{W}"
    shutil.rmtree(cuadros, ignore_errors=True)
    en = (lambda a, b: [[i, i + 1] for i in solo if a <= i < b]) if solo else (lambda a, b: [[a, b]] if b > a else [])
    tareas = []
    dentro = _junta([t for a, b in [*(t for p in c["planos"] for t in [*p["dom"], *p["masc"]]), *_usa_base(c)] for t in en(a, b)])
    dentro = [[a, min(b, datos["fotogramas"])] for a, b in dentro]
    if dentro:
        tareas.append((base, dentro, cuadros / "base", "", 2, 0))
    for p, q, (_, r) in zip(c["planos"], c["planos"][1:], trozos):
        if r and (t := en(q["f0"], q["f0"] + p["sigue"])):
            tareas.append((r, [[a - q["f0"], b - q["f0"]] for a, b in t], cuadros / "rastro", "", 2, q["f0"]))
    for p in c["planos"]:
        if p["n"] in mask and (t := _junta([x for a, b in p["masc"] for x in en(a, b)])):
            tareas.append((mask[p["n"]], [[a - p["f0"], b - p["f0"]] for a, b in t], cuadros / "mascara", "", 3, p["f0"]))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda t: vision.cuadros(*t), tareas))
        list(ex.map(lambda x: _fotos_inserto(x, cuadros / f"x{x['k']}", solo), c["insertos"]))
    encargo = a_medias(obra / "capa.json")
    escribe(encargo, {"datos": datos, "salida": str(capa), "almacen": str(almacen), "cuadros": str(cuadros), "mapa": {"/_c/": str(sitio().raiz), "/_t/": str(sitio().trabajo)}, "resto": str(sitio().raiz), "sal": sal, "solo": solo})
    va = Path(f"{encargo}.avance")
    try:
        with ThreadPoolExecutor(1) as ex:
            f = ex.submit(corre, ["node", APP / "editor/capa/render.mjs", encargo])
            while not wait([f], 0.5).done:  # es lo que más tarda: que se vea por dónde va
                try:
                    avance(0.3 + 0.55 * float(va.read_text()), "capa")
                except (OSError, ValueError):  # todavía no ha dicho nada, o lo está escribiendo
                    pass
            r = json.loads(f.result().stdout.decode("utf-8").strip().splitlines()[-1])
    finally:
        encargo.unlink(missing_ok=True)
        va.unlink(missing_ok=True)
        shutil.rmtree(cuadros, ignore_errors=True)
    if not solo:
        escribe(capa / "hecha.json", {"huella": marca, **r})
        ocupa = 0
        for f in sorted((x for x in almacen.iterdir() if x.suffix in (".png", ".jpg")), key=lambda f: -f.stat().st_mtime):  # lo usado hace más tiempo se borra
            ocupa += f.stat().st_size
            if ocupa > 2.5e9:
                f.unlink(missing_ok=True)
    return capa, r


def _fotos_inserto(x: dict, d: Path, solo: list[int] | None) -> None:
    if solo and not any(x["f0"] <= i < x["f0"] + x["nf"] for i in solo):
        return
    d.mkdir(parents=True, exist_ok=True)
    _inserto(x, f"in_color_matrix=bt709:in_range=tv:{medios.EN_JPG}", "-q:v", 2, "-start_number", x["f0"], d / "%05d.jpg")


def _de(u: str) -> Path | None:
    from .comun import de_url
    return de_url(u)


def mitad(F: dict) -> tuple[int, int]:
    """La mitad de tamaño, en pares: el vídeo no admite otra cosa (1350 / 2 es impar)."""
    return F["ancho"] // 2, round(F["alto"] / 4) * 2


def foto(video: str, tiempos: list[float], ancho: int = 540, m: dict | None = None, donde: str = "fotos") -> list[Path]:
    """Fotogramas sueltos ya montados, sin renderizar el vídeo: para mirar cómo queda algo en unos segundos. Cada uno que pide tiene su
    carpeta, porque la IA y la app miran a la vez; lo que devuelve dura hasta que ese mismo vuelva a pedir."""
    from PIL import Image
    c = compone(video, m)
    F = FORMATOS[c["formato"]]
    W, H = ancho, round(ancho * F["alto"] / F["ancho"] / 2) * 2
    if (W, H) not in ((F["ancho"], F["alto"]), mitad(F)):
        W, H = mitad(F)
    trozos = _planos(c, W, H)
    d = c["obra"] / donde / f"{os.getpid()}-{threading.get_ident()}"
    for x in d.parent.glob("*"):
        try:
            if x == d or time.time() - x.stat().st_mtime > 7200:
                shutil.rmtree(x) if x.is_dir() else x.unlink()
        except OSError:  # la está mirando otro
            pass
    d.mkdir(parents=True, exist_ok=True)
    base = _une([s for s, _ in trozos], d / "base.mp4")
    fs = sorted({min(round(c["total"] * FPS) - 1, max(0, round(t * FPS))) for t in tiempos})
    capa, r = pinta(c, W, H, trozos, base, solo=fs)
    vision.cuadros(base, [[f, f + 1] for f in fs], d)
    salen = []
    for f in fs:
        o = capa / "o" / f"{f:05d}.jpg"
        im = Image.open(o if o.exists() else d / f"{f:05d}.jpg").convert("RGBA")
        if not o.exists():
            im.alpha_composite(Image.open(capa / f"{f:05d}.png").convert("RGBA"))
        im.convert("RGB").save(d / f"{f / FPS:07.2f}.jpg", quality=92)
        (d / f"{f:05d}.jpg").unlink()
        salen.append(d / f"{f / FPS:07.2f}.jpg")
    shutil.rmtree(capa, ignore_errors=True)
    base.unlink(missing_ok=True)
    for que in (*(() if m and m.get("_portada") else r["fuera"]), *r["avisos"]):  # en una portada no hay botones encima
        aviso(que if que in r["avisos"] else f"{que} se sale de la zona segura: {r['fuera'][que]}")
    return salen


def adelanta(video: str, m: dict | None = None) -> None:
    """Deja hecho lo más lento de la vista previa (música y siluetas), que puede ir preparándose mientras se sigue tocando."""
    c = compone(video, m)
    F = FORMATOS[c["formato"]]
    with ThreadPoolExecutor(1) as ex:
        va = ex.submit(lambda: _mascaras(c, _planos(c, *mitad(F)), False)) if any(p["masc"] for p in c["planos"]) else None
        if mu := mezcla.musica_de(c):
            mezcla._musica(c, mu, c["total"] - mu.get("en", 0))
        if va:
            va.result()


def vista(video: str, m: dict | None = None, ya: bool = False) -> dict:
    """La vista previa del Estudio: los planos y el sonido en un solo archivo pequeño. Lo demás lo pinta el navegador encima con
    el mismo código, así que se ve igual que el final sin esperar a renderizar. Con `ya`, si la música o las siluetas de esta
    versión no están todavía, se ponen las de antes (`provisional`)."""
    c = compone(video, m)
    F, cs = FORMATOS[c["formato"]], capas(c)
    W, H = mitad(F)
    obra = c["obra"] / "vista"
    obra.mkdir(parents=True, exist_ok=True)
    cache = c["obra"] / "cache"
    ya_im = ya and any(p["masc"] and not (cache / _nombre_mascara(p, clave(p, W, H, p["sigue"]), False)).exists() and _mascara_prima(p, cache, False) for p in c["planos"])
    ya_so = ya and not mezcla.lista(c)
    h_im = huella(VERSION, W, H, cs, [(clave(p, W, H, p["sigue"]), p["masc"]) for p in c["planos"]], bool(ya_im))
    h_so = huella(mezcla.huella_sonido(c), "previa", ya_so)
    im, so, junto = obra / f"i_{h_im}.mp4", obra / f"s_{h_so}.wav", obra / f"v_{huella(h_im, h_so)}.mp4"

    def imagen():
        trozos = _planos(c, W, H)
        if len(cs) > 1:
            trozos = _apila(c, trozos, _mascaras(c, trozos, False, bool(ya_im)), cs, W, H)
        tmp = a_medias(im)
        _une([s for s, _ in trozos], tmp)
        acaba(tmp, im)

    if not junto.exists():
        with ThreadPoolExecutor(2) as ex:
            for x in [ex.submit(imagen)] * (not im.exists()) + [ex.submit(mezcla.sonoriza, c, so, previa=True, ya=ya_so)] * (not so.exists()):
                x.result()
        tmp = a_medias(junto)
        ffmpeg("-i", im, "-i", so, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp)
        acaba(tmp, junto)
        for viejo in sorted(obra.glob("*.*"), key=lambda f: -f.stat().st_mtime)[24:]:
            viejo.unlink(missing_ok=True)
    ps = _planos(c, W, H)  # ya están hechos: solo hay que saber dónde hay sitio y cuánta luz
    _ocupacion(c, _mascaras(c, ps, False, bool(ya_im)) if "mascara" in cs else {}, ps)
    for x in c["insertos"]:
        f = obra / f"x_{huella(huella_archivo(x['ruta']), x['de'], x['v'], x['nf'])}.mp4"
        if not f.exists():
            tmp = a_medias(f)
            _inserto(dict(x, w=x["w"] // 4 * 2, h=x["h"] // 4 * 2), "flags=bicubic", "-c:v", "libx264", "-preset", "veryfast", "-crf", 22, "-g", 10, "-pix_fmt", "yuv420p", *medios.EN_HD, "-movflags", "+faststart", tmp)
            acaba(tmp, f)
        x["url"] = url(f)
    limpio = lambda x: {k: (v.name if isinstance(v, Path) else dict(v, ruta=v["ruta"].name) if k == "oye" else v) for k, v in x.items() if k not in ("abajo", "x", "palabras", "escena_", "capas_", "masc", "dom", "cara", "caras", "piezas")}
    return {"video": c["codigo"], "archivo": url(junto), "total": c["total"], "formato": c["formato"], "capa": datos_capa(c, F["ancho"], F["alto"]), "planos": [limpio(p) for p in c["planos"]],
            "dichos": [limpio(d) for d in c["dichos"]], "voces": [limpio(v) for v in c["voces"]], "sonidos": c["sonidos"], "elementos": [{k: v for k, v in e.items() if k not in ("ocupa", "claro")} for e in c["elementos"]], "dicho": [{k: w[k] for k in ("t", "en", "fin", "de", "duda") if k in w} for w in c["ws"]],
            "estilo": c["estilo"]["id"], "musica": mezcla.musica_de(c), "provisional": bool(ya_im or ya_so)}


def _apila(c: dict, trozos: list, mask: dict, cs: list[str], W: int, H: int) -> list:
    """Cada plano con sus capas una debajo de otra: [imagen][lo que se va][silueta]."""
    def uno(x):
        i, p = x
        s, r = trozos[i][0], trozos[i - 1][1] if i else None
        sale = s.with_name(f"a_{huella(s.name, r.name if r else '', mask[p['n']].name if p['n'] in mask else '', cs, p.get('entra'))}.mp4")
        if not sale.exists():
            nf, tmp = p["nf"], a_medias(sale)
            ent = ["-i", s, "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}"]
            graf, pilas, k = "", ["[0:v]"], 2
            for q in cs[1:]:
                f = r if q == "rastro" and p.get("entra") else mask.get(p["n"]) if q == "mascara" else None
                if f:
                    ent += ["-i", f]
                    graf += f"[{k}:v]scale={W}:{H},tpad=stop=-1:color=black,trim=end_frame={nf}[{q}];"
                    k += 1
                else:
                    graf += f"[1:v]trim=end_frame={nf}[{q}];"
                pilas.append(f"[{q}]")
            if graf.count("[1:v]") > 1:
                graf = graf.replace("[1:v]", "[n1]", 1).replace("[1:v]", "[n2]", 1)
                graf = "[1:v]split[n1][n2];" + graf
            ffmpeg(*ent, "-filter_complex", f"{graf}{''.join(pilas)}vstack={len(cs)},setsar=1,{medios.SON_709}[v]", "-map", "[v]", "-frames:v", nf, "-r", FPS, "-g", 15, "-c:v", "libx264", "-preset", "ultrafast", "-crf", 18, "-pix_fmt", "yuv420p",
                   *medios.EN_HD, "-video_track_timescale", 30000, tmp)
            acaba(tmp, sale)
        return sale, None
    with ThreadPoolExecutor(4) as ex:
        return list(ex.map(uno, enumerate(c["planos"])))
