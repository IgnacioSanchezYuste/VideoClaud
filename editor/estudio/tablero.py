"""Lo que la app sabe de cada vídeo: su sitio en el tablero, sus clips, su vista previa y las versiones del montaje."""
from __future__ import annotations

import copy
import difflib
import json
import queue
import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np

from nucleo import canal, charla, entrega, habla, medios, montar, texto, toques, vistas
from nucleo.comun import AUDIO, FIGURA, FORMATOS, Fallo, a_medias, abrevia, acaba, calla, carpeta, carpetas, clips, codigo_de, de_url, di, dos, escribe, ffmpeg, figuras, huella, huella_archivo, lee, sitio, solo_uno, url, vale

pesado = threading.RLock()  # ffmpeg, la transcripción y las caras, de uno en uno
PLANO = re.compile(r"p(\d+)_")


def web(p: Path) -> str | None:
    return f"{url(p)}?{int(p.stat().st_mtime)}" if p.exists() else None


def de_que_plano(f: Path) -> int | None:
    m = PLANO.match(f.name)
    return int(m[1]) if m else None


# ---------------------------------------------------------------- el tablero
def tablero() -> list[dict]:
    s, salen = sitio(), []
    pub = lee(s.raiz / "datos/publicados.json", {})
    for d in carpetas():
        f = canal.ficha(d.name)
        c, g = f["id"], lee(d / "guion.json", {})
        pide, mios = canal.por_grabar(g), clips(c)
        se_ven = [x for x in mios if x.suffix.lower() not in AUDIO]
        hechos = {de_que_plano(x) for x in mios} - {None}
        final = s.publicar / d.name / f"{c}.mp4"
        portada = next((p for p in (final.with_name("portada.jpg"), s.obra(c) / "asoma.jpg") if p.exists()), None)
        salen.append({"id": c, "titulo": f["titulo"], "tipo": f["tipo"], "estado": canal.estado(c, pub), "creado": f.get("creado", ""), "version_de": f.get("version_de"), "sale_de": (f.get("sale_de") or {}).get("video"), "que": f.get("que"), "dia": f.get("dia"), "clips": len(mios),
                      "mini": f"/api/mini?ruta={quote(url(se_ven[0]))}" if se_ven and not portada else None, "planos": len(pide), "hechos": len(hechos & set(pide)), "espera": f.get("espera"), "gancho": str(g.get("gancho") or f["encargo"].get("gancho") or "").replace("*", "")[:90], "montaje": (d / "montaje.json").exists(),
                      "propuestas": (d / "propuestas.json").exists() and not f["encargo"].get("propuesta"), "portada": web(portada) if portada else None, "final": web(final), "estilo": f["encargo"].get("estilo"), "formato": f["encargo"].get("formato"),
                      "redes": pub.get(c, {}).get("redes", {}), "notas": len([n for n in lee(d / "notas.json", []) if not n.get("hecha")])})
    return salen


def listo_para_montar(c: str) -> bool:
    """Cada plano del guion tiene su clip, no hay montaje y lleva un rato sin llegar nada nuevo."""
    d, mios = carpeta(c), clips(c)
    if (d / "montaje.json").exists() or canal.ficha(c).get("estado") == "descartado" or not mios:
        return False
    pide = set(canal.por_grabar(lee(d / "guion.json", {})))
    return bool(pide) and pide <= {de_que_plano(x) for x in mios} and time.time() - max(x.stat().st_mtime for x in mios) > 60


# ---------------------------------------------------------------- clips
def ruta_clip(u: str) -> Path:
    from nucleo.comun import de_url
    p = de_url(u)
    if not p or not u.startswith(("/_c/", "/_t/")):
        raise Fallo(dos("No encuentro ese clip", "Can't find that clip"))
    return p


def lista_figuras(c: str) -> list[dict]:
    propia = (carpeta(c) / "clips").resolve()
    return [{"nombre": f.name, "ruta": url(f), "mio": f.resolve().is_relative_to(propia), **vistas.ficha_figura(f)} for f in figuras(c)]


def lista_clips(c: str) -> list[dict]:
    salen, propia = [], (carpeta(c) / "clips").resolve()
    creditos = lee(carpeta(c) / "clips/creditos.json", {})
    for f in clips(c):
        try:
            d = medios.datos(f) if not medios.es_foto(f) else {"dura": 0, "video": True}
        except Fallo:
            d = {"dura": 0, "roto": True}
        x = lee(texto.guardado(f))
        salen.append({"nombre": f.name, "ruta": url(f), "dura": d.get("dura", 0), "foto": medios.es_foto(f), "sonido": not d.get("video", True) and not medios.es_foto(f), "roto": d.get("roto", False), "plano": de_que_plano(f), "tam": f.stat().st_size,
                      "ancho": d.get("ancho"), "alto": d.get("alto"), "mio": f.resolve().is_relative_to(propia), "oido": x is not None, "dice": " ".join(w["t"] for w in (x or {}).get("palabras", []))[:220], "credito": (creditos.get(f.name) or {}).get("credito")})
    return salen


def mini(p: Path, t: float | None = None, ancho: int = 280) -> Path:
    s = sitio().trabajo / "minis" / f"{huella(huella_archivo(p), str(p), t, *([ancho] if ancho != 280 else []))}.jpg"
    if not s.exists():
        s.parent.mkdir(parents=True, exist_ok=True)
        antes = [] if medios.es_foto(p) else ["-ss", t if t is not None else min(1.0, medios.datos(p)["dura"] / 3)]
        tmp = a_medias(s)
        ffmpeg(*antes, "-i", medios.derecha(p), "-frames:v", 1, "-vf", ",".join([f"scale={ancho}:-2", *medios.colores(p), f"scale=in_color_matrix=bt709:in_range=tv:{medios.EN_JPG}"]), tmp)
        acaba(tmp, s)
    return s


def ligero(p: Path, de: float | None = None, a: float | None = None) -> Path:
    """Una copia pequeña que cualquier navegador sabe abrir (los móviles graban en formatos que Windows no trae). Con `de` y `a`, solo ese rato.
    Uno muy largo que ya se abre tal cual no se copia: serían minutos esperando."""
    d = medios.datos(p)
    if de is None and d["dura"] > 600 and (d.get("codec") in ("h264", "vp8", "vp9", "av1") and d.get("pix") in ("yuv420p", "yuvj420p") and p.suffix.lower() in (".mp4", ".m4v", ".webm") if d.get("video") else p.suffix.lower() in (".mp3", ".m4a", ".wav", ".ogg")):
        return p
    s = sitio().trabajo / "minis" / f"{huella(huella_archivo(p), str(p), *([] if de is None else [round(de, 2), round(a, 2)]))}.mp4"
    if not s.exists():
        s.parent.mkdir(parents=True, exist_ok=True)
        with solo_uno(s):
            if not s.exists():
                _ligero(p, d, s, ["-ss", f"{de:.3f}", "-t", f"{a - de:.3f}"] if de is not None else [])
    return s


def _ligero(p: Path, d: dict, s: Path, rato: list) -> None:
    tmp = a_medias(s)
    if not d.get("video"):
        ffmpeg(*rato, "-i", p, "-vn", "-af", medios.EN_HORA, "-c:a", "aac", "-b:a", "128k", tmp)
    else:
        ffmpeg(*rato, "-i", p, *(["-af", medios.EN_HORA] if d["audio"] else []), "-vf", f"{','.join(medios.colores(p))},scale=w='if(gt(iw,ih),-2,480)':h='if(gt(iw,ih),480,-2)',format=yuv420p", "-r", 30, "-c:v", "libx264", "-preset", "veryfast", "-crf", 26, "-g", 15,
               *medios.EN_HD, "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", tmp)
    acaba(tmp, s)


class Ayudante:
    """Un hilo que va por delante: en cuanto llega un clip lo mira y lo escucha, para que luego no haya que esperar."""

    def __init__(self, avisa):
        self.avisa, self.cola, self.vistos, self.estado = avisa, queue.Queue(), set(), {}
        threading.Thread(target=self._trabaja, daemon=True).start()

    def pon(self, c: str, f: Path) -> None:
        if f.suffix.lower() in FIGURA:  # un modelo en 3D no se oye ni se corta
            return
        k = huella_archivo(f)
        if k not in self.vistos:
            self.vistos.add(k)
            self.cola.put((c, f))
            self.junta(c)

    def junta(self, c: str) -> None:
        """Con todos los clips ya mirados: qué se grabó a la vez y quién habla."""
        k = (c, *sorted(huella_archivo(f) for f in clips(c)))
        if k not in self.vistos and k[1:]:
            self.vistos.add(k)
            self.cola.put((c, None))

    def todo(self, c: str) -> None:
        for f in clips(c):
            self.pon(c, f)
        self.junta(c)

    def _dice(self, c: str, f: Path | None, paso: str | None) -> None:
        self.estado = {"video": c, "clip": f and f.name, "paso": paso, "quedan": self.cola.qsize()} if paso else {}
        self.avisa("clip", {"video": c, "clip": f and f.name, "paso": paso, "quedan": self.cola.qsize()})

    def _trabaja(self) -> None:
        while True:
            c, f = self.cola.get()
            try:
                if f is None:
                    k = (c, *sorted(huella_archivo(x) for x in clips(c)))
                    if k in self.vistos and texto_listo() and not charla.resumen(c, False):  # si mientras tanto ha llegado otro clip, ya se mirará al final
                        self._dice(c, f, "junta")
                        charla.resumen(c)
                    continue
                if not f.exists():
                    continue
                d = medios.datos(f) if not medios.es_foto(f) else {"video": True}
                if d.get("video"):
                    self._dice(c, f, "mira")
                    mini(f)
                if d.get("audio") and (texto_listo() or not self.cola.qsize()):
                    self._dice(c, f, "escucha")
                    texto.transcribe(f)
                if d.get("video") and not medios.es_foto(f) and not (canal.ficha(c)["tipo"] == "largo" and d["dura"] > 300):  # de uno largo se eligen los trozos por lo que se dice; cada corto se mira luego
                    self._dice(c, f, "analiza")
                    vistas.analiza(f)
                    ligero(f)
            except Exception as e:  # noqa: BLE001 - un clip raro no para a los demás
                di(f"{f.name if f else c}: {e}")
            finally:
                self._dice(c, f, None)


def texto_listo() -> bool:
    from nucleo.comun import modelos
    return (modelos() / texto.NOMBRE / "tokens.txt").exists()


# ---------------------------------------------------------------- vista previa
_adelanta = threading.Lock()


def vista(c: str, m: dict | None = None, ya: bool = False) -> dict:
    """Con `ya`, cuanto antes: si falta la música o la silueta nuevas, con las de la versión anterior (`provisional`)."""
    if not ya:
        with _adelanta:  # sin `pesado`: mientras se prepara, quien edita puede seguir
            montar.adelanta(c, m)
    with pesado:
        v = montar.vista(c, m, ya)
        f = de_url(v["archivo"])
        tira, onda = f.with_suffix(".jpg"), f.with_suffix(".json")
        n, capas, F = max(1, round(v["total"] * 2)), len(v["capa"]["capas"]), FORMATOS[v["formato"]]
        w = round(64 * F["ancho"] / F["alto"] / 2) * 2
        filas = -(-n // 100)

        def hojas():
            tmp = a_medias(tira)
            ffmpeg("-skip_frame", "nokey", "-i", f, "-vf", f"fps=2,crop=iw:ih/{capas}:0:0,scale={w}:64:{medios.EN_JPG},tile=100x{filas}", "-frames:v", 1, "-q:v", 4, tmp)  # hay un fotograma clave cada medio segundo
            acaba(tmp, tira)

        def asoma():
            ffmpeg("-ss", min(1.2, v["total"] / 3), "-i", f, "-frames:v", 1, "-vf", f"crop=iw:ih/{capas}:0:0,scale=360:-2:{medios.EN_JPG}", "-q:v", 4, sitio().obra(c) / "asoma.jpg")
        if not tira.exists():
            with ThreadPoolExecutor(2) as ex:
                for x in (ex.submit(hojas), ex.submit(asoma)):
                    x.result()
        if not onda.exists():
            x = np.abs(medios.sonido(f, 0, None, 6000, 1)[:, 0])
            x = x[: len(x) // 200 * 200].reshape(-1, 200).max(1)  # 30 por segundo
            escribe(onda, [round(float(k), 2) for k in np.clip(x, 0, 1)])
    s, d = sitio(), carpeta(c)
    return {**v, "tira": web(tira), "tira_n": n, "tira_w": w, "onda": lee(onda), "final": web(s.publicar / d.name / f"{codigo_de(c)}.mp4"), "al_dia": entrega.al_dia(c)}


def dibujos(c: str, haz: bool = True, de_una: int = 5) -> dict:
    """Los planos dibujados (mapas, cifras, 3D) no salen en la tira de los clips. Se pintan aparte, unos pocos cada vez y solo los que cambian:
    {planos: {número: [[segundo, imagen], …]}, faltan}. El primero sirve además de foto del vídeo en las tarjetas."""
    from PIL import Image
    m = montar.compone(c)
    d, salen, faltan = sitio().obra(c) / "dibujos", {}, []
    for p in m["planos"]:
        if not p.get("escena"):
            continue
        dura = p["fin"] - p["en"]
        n = max(1, min(6, round(dura / 1.4)))
        f = huella(montar.VERSION, m["formato"], m.get("idioma"), m["estilo"], m["marca"], p["escena"], dura, [{**e, "en": e["en"] - p["en"]} for e in m["elementos"] if e["en"] < p["fin"] and e["en"] + e["dura"] > p["en"]])[:14]
        salen[p["n"]] = [[round(p["en"] + dura * (k + 0.66) / n, 2), d / f"{f}_{n}{k}.jpg"] for k in range(n)]
        faltan += [x for x in salen[p["n"]] if not x[1].exists()]
    if faltan and haz:
        van, faltan = sorted(faltan)[:de_una], sorted(faltan)[de_una:]
        d.mkdir(parents=True, exist_ok=True)
        with pesado:
            for (_, s), x in zip(van, montar.foto(c, [t for t, _ in van], donde="dibujos_")):
                im = Image.open(x)
                if s == next(iter(salen.values()))[0][1] and m["planos"][0].get("escena"):
                    im.resize((360, round(im.height * 360 / im.width))).save(sitio().obra(c) / "asoma.jpg", quality=86)
                im.resize((round(im.width * 128 / im.height), 128), Image.LANCZOS).save(s, quality=84)
        if not faltan:
            usa = {x for l in salen.values() for _, x in l}
            for f in d.glob("*.jpg"):
                if f not in usa and time.time() - f.stat().st_mtime > 3600:  # los de antes se guardan un rato, por si se deshace
                    f.unlink(missing_ok=True)
    return {"planos": {n: [[t, web(x)] for t, x in l if x.exists()] for n, l in salen.items()}, "faltan": len(faltan)}


# ---------------------------------------------------------------- versiones del montaje
def _texto(x: dict) -> str:
    for k in ("texto", "titulo", "narra", "motivo", "dice", "clip", "imagen", "sonido", "archivo", "nombre", "hasta", "tipo"):
        if isinstance(x.get(k), (str, int, float)) and x[k] != "":
            return "«" + abrevia(re.sub(r"[*\n]+", " ", str(x[k])), 42) + "»"
    return f"«{(x.get('escena') or {}).get('tipo', '')}»" if x.get("escena") else ""


def _dura(p: dict) -> float:
    return p["dura"] if "dura" in p and "clip" not in p else ((p.get("a") or 0) - (p.get("de") or 0)) / (p.get("velocidad") if isinstance(p.get("velocidad"), (int, float)) else 1)


def _pares(a: list, b: list):
    """Qué se ha quitado, puesto o cambiado entre dos listas: (antes, después, sitio en la nueva)."""
    fa, fb = ([json.dumps(k, sort_keys=True) for k in l] for l in (a, b))
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, fa, fb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        par = min(i1 - i0, j1 - j0)
        yield from ((a[i0 + k], b[j0 + k], j0 + k) for k in range(par))
        yield from ((None, b[j], j) for j in range(j0 + par, j1))
        yield from ((a[i], None, None) for i in range(i0 + par, i1))


def _piezas(a: list, b: list, plano: int) -> list[dict]:
    salen = []
    for x, y, j in _pares(a, b):
        o = [plano, j] if j is not None else None
        if x is None:
            salen.append({"pista": "piezas", "o": o, "que": "nuevo", "texto": dos(f"Añade {_texto(y)}", f"Adds {_texto(y)}")})
        elif y is None:
            salen.append({"pista": "piezas", "o": None, "que": "quita", "texto": dos(f"Quita {_texto(x)}", f"Removes {_texto(x)}")})
        else:
            t = dos(f"Ahora dice {_texto(y)}", f"Now says {_texto(y)}") if _texto(x) != _texto(y) else dos(f"Mueve {_texto(y)}", f"Moves {_texto(y)}") if (x.get("en"), x.get("al_decir"), x.get("pos")) != (y.get("en"), y.get("al_decir"), y.get("pos")) else dos(f"Retoca {_texto(y)}", f"Tweaks {_texto(y)}")
            salen.append({"pista": "piezas", "o": o, "que": "cambia", "texto": t})
    return salen


def cambios(a: dict, b: dict) -> list[dict]:
    """Qué ha cambiado entre dos montajes, para contarlo y para que se ilumine en la línea de tiempo."""
    salen = []
    sin = lambda p: {k: v for k, v in p.items() if k != "piezas"}
    pa, pb = a.get("planos") or [], b.get("planos") or []
    for x, y, j in _pares([sin(p) for p in pa], [sin(p) for p in pb]):
        if x is None:
            t, q = dos(f"Añade un plano {_texto(y)}", f"Adds a shot {_texto(y)}"), "nuevo"
        elif y is None:
            t, q = dos(f"Quita un plano {_texto(x)}", f"Removes a shot {_texto(x)}"), "quita"
        else:
            d0, d1, q, n = _dura(x), _dura(y), "cambia", j + 1
            if abs(d0 - d1) > 0.02 and not y.get("narra"):
                t = dos(f"Plano {n}: {'más corto' if d1 < d0 else 'más largo'} ({d0:.1f} → {d1:.1f} s)".replace(".", ","), f"Shot {n}: {'shorter' if d1 < d0 else 'longer'} ({d0:.1f} → {d1:.1f} s)")
            elif x.get("narra") != y.get("narra"):
                t = dos(f"Plano {n}: otro texto", f"Shot {n}: new words")
            elif x.get("clip") != y.get("clip") or x.get("de") != y.get("de"):
                t = dos(f"Plano {n}: otra toma", f"Shot {n}: another take")
            elif x.get("encuadre") != y.get("encuadre"):
                t = dos(f"Plano {n}: otro encuadre", f"Shot {n}: new framing")
            elif x.get("escena") != y.get("escena"):
                t = dos(f"Plano {n}: cambia {_texto(y)}", f"Shot {n}: changes {_texto(y)}")
            else:
                t = dos(f"Plano {n}: retocado", f"Shot {n}: tweaked")
        salen.append({"pista": "planos", "i": j, "que": q, "texto": t})
    if len(pa) == len(pb):
        for i, (x, y) in enumerate(zip(pa, pb)):
            salen += _piezas(x.get("piezas") or [], y.get("piezas") or [], i)
    salen += _piezas(a.get("elementos") or [], b.get("elementos") or [], -1)
    for k, es, en in (("sonidos", "sonido", "sound"), ("voces", "voz", "voice")):
        for x, y, j in _pares(a.get(k) or [], b.get(k) or []):
            q = "nuevo" if x is None else "quita" if y is None else "cambia"
            salen.append({"pista": k, "i": j, "que": q, "texto": dos({"nuevo": "Añade ", "quita": "Quita ", "cambia": "Cambia "}[q] + es + " " + _texto(y or x), {"nuevo": "Adds ", "quita": "Removes ", "cambia": "Changes "}[q] + en + " " + _texto(y or x))})
    for k, es, en in (("musica", "Cambia la música", "Changes the music"), ("subtitulos", "Cambia los subtítulos", "Changes the subtitles"), ("estilo", "Cambia el estilo", "Changes the style"), ("formato", "Cambia el formato", "Changes the format"), ("portada", "Cambia la portada", "Changes the cover")):
        if a.get(k) != b.get(k):
            salen.append({"pista": k, "i": None, "que": "cambia", "texto": dos(es, en)})
    return salen


def junta(base, mio, suyo):
    """Los dos han tocado a la vez: se queda lo de cada uno, y si es lo mismo, gana la persona."""
    if mio == base:
        return suyo
    if suyo == base or mio == suyo:
        return mio
    if isinstance(base, dict) and isinstance(mio, dict) and isinstance(suyo, dict):
        r = {}
        for k in dict.fromkeys([*suyo, *mio]):
            if k in base and (k not in mio or k not in suyo):  # uno de los dos lo ha quitado
                if (k in mio and mio[k] != base[k]) or (k in suyo and suyo[k] != base[k]):
                    r[k] = mio.get(k, suyo.get(k))
                continue
            r[k] = junta(base.get(k), mio[k], suyo[k]) if k in mio and k in suyo else mio.get(k, suyo.get(k))
        return r
    if isinstance(base, list) and isinstance(mio, list) and isinstance(suyo, list) and len(base) == len(mio) == len(suyo):
        return [junta(*x) for x in zip(base, mio, suyo)]
    return mio


class Versiones:
    """Cada cambio del montaje, con quién lo hizo. Sirve para deshacer lo de la IA y para juntar lo de los dos."""

    def __init__(self, avisa=lambda c, v: None):
        self.cerrojo, self.memo, self.avisa = threading.RLock(), {}, avisa  # `avisa`: a quién contarle lo que ha cambiado la IA, lo vea quien lo vea primero

    def _archivo(self, c: str) -> Path:
        return sitio().obra(c) / "versiones.json"

    def lista(self, c: str) -> list[dict]:
        k = (sitio().canal, c)
        if k not in self.memo:
            self.memo[k] = lee(self._archivo(c), [])
        return self.memo[k]

    def _pon(self, c: str, l: list) -> None:
        self.memo[(sitio().canal, c)] = l
        escribe(self._archivo(c), l)

    def mira(self, c: str, quien: str) -> dict | None:
        """Si el archivo ha cambiado, lo apunta como versión nueva."""
        with self.cerrojo:
            try:
                m = lee(carpeta(c) / "montaje.json")
            except Fallo:
                return None  # a medio escribir
            l = self.lista(c)
            if m is None or (l and l[-1]["montaje"] == m):
                return None
            que = cambios(l[-1]["montaje"], m) if l else []
            v = {"n": (l[-1]["n"] + 1) if l else 1, "id": huella(m), "cuando": time.time(), "quien": quien if l else "inicio", "cambios": abrevia(que, 60), "montaje": copy.deepcopy(m)}
            self._pon(c, [*l, v][-80:])
            if quien == "ia":
                self.avisa(c, v)
            return v

    def _guarda(self, c: str, m: dict, quien: str) -> dict:
        montar.compone(c, m)  # que se pueda montar, antes de guardar nada
        escribe(carpeta(c) / "montaje.json", m)
        return self.mira(c, quien) or self.lista(c)[-1]

    def guarda(self, c: str, m: dict, base: str | None, quien: str = "tú") -> dict:
        with self.cerrojo:
            self.mira(c, "ia")  # por si la IA acaba de guardar
            l = self.lista(c)
            if l and base and base != l[-1]["id"] and (vieja := next((v for v in reversed(l) if v["id"] == base), None)):
                m = junta(vieja["montaje"], m, l[-1]["montaje"])
            return self._guarda(c, m, quien)

    def toca(self, c: str, ops: list[dict], base: str | None) -> tuple[dict, object]:
        """Una o varias operaciones de la línea de tiempo sobre lo que esa pantalla tenía delante."""
        with self.cerrojo:
            self.mira(c, "ia")
            l = self.lista(c)
            m = next((v["montaje"] for v in reversed(l) if v["id"] == base), None) or l[-1]["montaje"]
            m, marca = copy.deepcopy(m), None
            for op in ops:
                m, marca = toques.haz(c, m, op)
            return self.guarda(c, m, base), marca


def video(c: str, versiones: Versiones) -> dict:
    c = codigo_de(c)
    d, s = carpeta(c), sitio()
    versiones.mira(c, "ia")
    l, m = versiones.lista(c), lee(d / "montaje.json")
    final = s.publicar / d.name / f"{c}.mp4"
    otros = sorted(p.name for p in final.parent.glob(f"{c}_*.mp4")) if final.exists() else []
    r = lee(s.obra(c) / "revision.json")
    if r:
        r["hojas"] = [web(Path(h)) for h in r.get("hojas", []) if Path(h).exists() and Path(h).is_relative_to(s.trabajo)]
        r["vale"] = bool(m) and vale(r.get("de"), m, c)
        for x in [*r.get("mal", []), *r.get("ojo", [])]:
            x["que"] = x.get(dos("es", "en")) or x["que"]
    return {**canal.ficha(c), "carpeta": d.name, "estado": canal.estado(c), "guion": canal.guion(c), "propuestas": lee(d / "propuestas.json", []), "clips": lista_clips(c), "figuras": lista_figuras(c), "juntos": charla.resumen(c, False), "montaje": m, "version": huella(m) if m else None,
            "versiones": [{k: v[k] for k in ("n", "id", "cuando", "quien", "cambios")} for v in l[-30:]], "textos": entrega.textos(c), "notas": lee(d / "notas.json", []), "redes": lee(s.raiz / "datos/publicados.json", {}).get(c, {}).get("redes", {}),
            "final": web(final), "otros": [{"nombre": n, "url": web(final.with_name(n))} for n in otros], "portada": web(final.with_name("portada.jpg")), "titulo_portada": entrega.titulo_portada(c, m) if m else "", "carrusel": {**{k: x for k, x in lee(d / "carrusel.json", {}).items() if k in ("formato", "texto")}, "laminas": [web(p) for p in sorted((final.parent / "carrusel").glob("*.jpg"))]}, "revision": r, "al_dia": entrega.al_dia(c), "otra_marca": entrega.otra_marca(c), "hermanos": [f["id"] for x in carpetas() for f in [canal.ficha(x.name)] if f.get("version_de") == c]}


# ---------------------------------------------------------------- limpiar y sitio en el disco
def limpieza(c: str, silencio: float = 0.35) -> dict:
    return habla.limpieza(montar.compone(c), silencio)


def ocupa() -> dict:
    """Cuánto ocupa lo que se puede borrar sin perder nada."""
    t = sitio().trabajo
    tam = lambda d: sum(f.stat().st_size for f in d.rglob("*") if f.is_file()) if d.exists() else 0
    todo = tam(t) - tam(t / "papelera")
    return {"cache": todo, "papelera": tam(t / "papelera"), "libre": shutil.disk_usage(t if t.exists() else sitio().taller if sitio().taller.exists() else Path.home()).free}


GUARDA = {"versiones.json", "revision.json", "asoma.jpg", "linea.json"}


def libera(papelera: bool = False) -> int:
    """Borra lo intermedio: se vuelve a hacer solo cuando haga falta. Las versiones y lo que se ha oído se quedan."""
    t, antes = sitio().trabajo, ocupa()
    with pesado:
        for d in t.glob("V*"):
            for f in d.rglob("*"):
                if f.is_file() and f.name not in GUARDA:
                    f.unlink(missing_ok=True)
        for x in ("minis", "vistas", "tmp"):
            if (t / x).exists():
                shutil.rmtree(t / x, ignore_errors=True)
        if papelera:
            shutil.rmtree(t / "papelera", ignore_errors=True)
    ahora = ocupa()
    return antes["cache"] + antes["papelera"] - ahora["cache"] - ahora["papelera"]


def convierte(tmp: Path, sale: Path) -> Path:
    """Lo que graba el navegador (webm, con los fotogramas a su aire) a un mp4 normal y corriente."""
    v = medios.datos(tmp).get("video")
    orden = ["ffmpeg", "-v", "error", "-y", "-i", tmp]
    orden += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15"] if v else ["-vn"]
    medio = a_medias(sale)
    p = calla([*orden, "-af", medios.EN_HORA, "-c:a", "aac", "-b:a", "256k", medio])
    if p.returncode:
        raise Fallo(dos("La grabación no se ha podido leer", "The recording could not be read"))
    acaba(medio, sale)
    tmp.unlink(missing_ok=True)
    return sale
