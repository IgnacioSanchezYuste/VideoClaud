"""Fotos y vídeos de archivo que se pueden usar: buscar, bajar y dejar apuntado de quién son.

Sin clave: Openverse y Wikimedia Commons (también cuadros, mapas y fotos históricas). Con clave gratuita: Pexels y Pixabay.
Solo sale lo que permite uso comercial y cambios. Lo que obliga a citar al autor queda apuntado y se cita solo.
"""
from __future__ import annotations

import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .comun import APP, CASA, FOTO, VIDEO, Fallo, ajustes_ordenador, carpeta, di, dos, escribe, ffmpeg, huella, lee, limpia_nombre, sitio

# Wikimedia deja buscar más a los programas que dicen cómo escribirles: «contacto» en producto.json (una web o un correo)
AGENTE = "video-studio/1 (" + (lee(APP / "editor/producto.json", {}).get("contacto") or "desktop video editor") + ")"
FUENTES = {"openverse": "Openverse", "commons": "Wikimedia Commons", "pexels": "Pexels", "pixabay": "Pixabay"}
CON_CLAVE = {"pexels": "https://www.pexels.com/api/", "pixabay": "https://pixabay.com/api/docs/"}
BASES = {"openverse": "https://api.openverse.org", "commons": "https://commons.wikimedia.org", "pexels": "https://api.pexels.com", "pixabay": "https://pixabay.com"}


# Lo hecho con IA no es archivo: en un documental colaría como si hubiera pasado
DE_IA = re.compile(r"openai|midjourney|dall[- ·]e\b|dalle ?[23]\b|stable.?diffusion|\bai[- ]generated|generated (by|with|using) (an? )?(ai|artificial)|generad[oa] (con|por) (ia|inteligencia)|hech[oa] con ia\b", re.I)


def _base(f: str) -> str:
    return os.environ.get(f"VC_{f.upper()}") or BASES[f]


def clave(f: str) -> str | None:
    return os.environ.get(f"{f.upper()}_API_KEY") or ajustes_ordenador().get(f)


class Espera(Fallo):
    """La web pide un respiro: `s` segundos."""

    def __init__(self, s: float, bajando: bool = False):
        self.s = s
        cuanto = f"{round(s)} s" if s < 100 else f"{round(s / 60)} min" if s < 5400 else f"{round(s / 3600)} h"
        super().__init__(dos(f"Esa web no deja bajar más por ahora: prueba otra vez en {cuanto}, o elige otra", f"That site won't allow more downloads for now: try again in {cuanto}, or pick another one") if bajando else
                         dos(f"pide esperar {cuanto}", f"asks to wait {cuanto}") if s < 600 else dos(f"ya no deja buscar más por hoy sin registrarse: vuelve en {cuanto}", f"no more searches today without an account: back in {cuanto}"))


def _pide(url: str, cabeceras: dict | None = None) -> dict:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "application/json", **(cabeceras or {})}), timeout=25) as r:
            d = json.loads(r.read())
        if isinstance(d, dict) and isinstance(mal := d.get("error"), dict):  # Wikimedia contesta que todo va bien y dentro dice que no
            if "busy" in str(mal.get("code")) or mal.get("code") == "ratelimited":
                raise Espera(6)
            raise Fallo(_texto(mal.get("info")) or dos("responde con un error", "answers with an error"))
        return d
    except urllib.error.HTTPError as e:
        if e.code == 429:
            s = e.headers.get("retry-after") or ""
            raise Espera(int(s) if s.isdigit() else 60) from e
        if e.code in (401, 403) and cabeceras:
            raise Fallo(dos("no acepta la clave", "the key is not accepted")) from e
        raise Fallo(dos(f"responde con un error {e.code}", f"answers with error {e.code}")) from e
    except (OSError, ValueError) as e:
        raise Fallo(dos(f"no contesta ({e})", f"does not answer ({e})")) from e


def _texto(x) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(x or "")))).strip()[:160]


def _licencia(s: str) -> tuple[bool, bool]:
    """(se puede usar en un vídeo comercial, hay que citar)"""
    s = s.lower()
    if re.search(r"\bnc\b|noncommercial|\bnd\b|noderiv|gfdl|fair use|\bsa\b|sharealike|share-alike", s):  # «compartir igual» obligaría a soltar el vídeo entero con esa licencia
        return False, True
    if re.search(r"cc0|public domain|pdm|\bpd\b|no restrictions|cc-zero|dominio p", s):
        return True, False
    return bool(re.search(r"\bby\b|attribution", s)), True


def _openverse(que: str, tipo: str, forma: str | None, n: int) -> list[dict]:
    if tipo == "video":
        return []
    q = {"q": que, "page_size": min(20, n), "license": "by,cc0,pdm", "mature": "false"}
    if forma:
        q["aspect_ratio"] = {"vertical": "tall", "horizontal": "wide", "cuadrado": "square"}[forma]
    return [{"fuente": "openverse", "id": x["id"], "tipo": "foto", "titulo": _texto(x.get("title")), "autor": _texto(x.get("creator")), "licencia": f"CC {x['license'].upper()} {x.get('license_version') or ''}".strip() if x["license"] not in ("pdm", "cc0") else {"pdm": "Dominio público", "cc0": "CC0"}[x["license"]],
             "obliga": x["license"] == "by", "ancho": x.get("width"), "alto": x.get("height"), "mini": x.get("thumbnail") or x["url"], "url": x["url"], "pagina": x.get("foreign_landing_url")} for x in _pide(f"{_base('openverse')}/v1/images/?{urllib.parse.urlencode(q)}").get("results", [])]


def _commons(que: str, tipo: str, forma: str | None, n: int) -> list[dict]:
    clase = "filetype:video" if tipo == "video" else "filetype:bitmap"
    q = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"{clase} {que}", "gsrnamespace": 6, "gsrlimit": min(40, n * 2), "prop": "imageinfo|videoinfo" if tipo == "video" else "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 480 if tipo == "video" else 330,
         **({"viprop": "derivatives|url|size", "viurlwidth": 480} if tipo == "video" else {})}
    salen = []
    ps = (_pide(f"{_base('commons')}/w/api.php?{urllib.parse.urlencode(q)}").get("query") or {}).get("pages", {})
    for p in sorted(ps.values(), key=lambda p: p.get("index", 99)):
        i = (p.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata") or {}
        lic = _texto((m.get("LicenseShortName") or {}).get("value"))
        vale, cita = _licencia(lic)
        if not vale or not i.get("url"):
            continue
        url, w, h, otra = i["url"], i.get("width"), i.get("height"), None
        if tipo == "video":  # una versión que quepa: los originales pueden ser enormes
            ds = [d for d in (p.get("videoinfo") or [{}])[0].get("derivatives", []) if d.get("src") and d.get("height") and str(d.get("type", "video/")).startswith("video/")]  # también vienen listas para emitir a trozos (.mpd)
            if ds:
                d = min(ds, key=lambda d: (d["height"] < 720, abs(d["height"] - 1080)))
                url, w, h = d["src"], d.get("width", w), d["height"]
        elif w and (ancho := next((a for a in (3840, 1920, 1280, 960) if a < w), None)):  # reducida: solo la dan en estas medidas, y a menudo la dan cuando el original no
            otra, puesto = re.subn(r"/((?:loss\w+-)?(?:page\d+-)?)\d+px-(?=[^/]+$)", rf"/\g<1>{ancho}px-", i.get("thumburl") or "")
            otra = otra if puesto else None
            if otra and max(w, h or 0) > 4200:
                url, otra = otra, url
        if forma and w and h and {"vertical": h <= w, "horizontal": w <= h, "cuadrado": abs(w / h - 1) > 0.2}[forma]:
            continue
        salen.append({"fuente": "commons", "id": str(p["pageid"]), "tipo": tipo, "titulo": _texto(p["title"].partition(":")[2].rpartition(".")[0]), "autor": _texto((m.get("Artist") or {}).get("value")), "licencia": lic, "obliga": cita and str((m.get("AttributionRequired") or {}).get("value", "true")).lower() != "false",
                      "ancho": w, "alto": h, **({"dura": round(i["duration"], 1)} if i.get("duration") else {}), "mini": i.get("thumburl") or i["url"], "url": url, **({"otra": otra} if otra else {}), "pagina": i.get("descriptionurl")})
    return salen[:n]


def _pexels(que: str, tipo: str, forma: str | None, n: int) -> list[dict]:
    o = {"vertical": "portrait", "horizontal": "landscape", "cuadrado": "square"}.get(forma or "")
    q = urllib.parse.urlencode({"query": que, "per_page": min(40, n), **({"orientation": o} if o else {})})
    d = _pide(f"{_base('pexels')}/{'videos/search' if tipo == 'video' else 'v1/search'}?{q}", {"Authorization": clave("pexels")})
    if tipo == "video":
        salen = []
        for x in d.get("videos", []):
            fs = [f for f in x.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
            if fs:
                f = min(fs, key=lambda f: (min(f["width"], f["height"]) < 1000, abs(min(f["width"], f["height"]) - 1080)))
                salen.append({"fuente": "pexels", "id": str(x["id"]), "tipo": "video", "titulo": _texto(x.get("url", "").rstrip("/").rpartition("/")[2].replace("-", " ")), "autor": _texto((x.get("user") or {}).get("name")), "licencia": "Pexels", "obliga": False, "ancho": f["width"], "alto": f["height"], "dura": x.get("duration"), "mini": x.get("image"), "url": f["link"], "pagina": x.get("url")})
        return salen
    return [{"fuente": "pexels", "id": str(x["id"]), "tipo": "foto", "titulo": _texto(x.get("alt")), "autor": _texto(x.get("photographer")), "licencia": "Pexels", "obliga": False, "ancho": x["width"], "alto": x["height"], "mini": x["src"]["medium"], "url": x["src"]["large2x"], "pagina": x.get("url")} for x in d.get("photos", [])]


def _pixabay(que: str, tipo: str, forma: str | None, n: int) -> list[dict]:
    q = urllib.parse.urlencode({"key": clave("pixabay"), "q": que, "per_page": max(3, min(40, n)), "safesearch": "true", **({"orientation": forma} if forma in ("vertical", "horizontal") and tipo == "foto" else {})})
    salen = []
    for x in _pide(f"{_base('pixabay')}/api/{'videos/' if tipo == 'video' else ''}?{q}", {}).get("hits", []):
        c = {"fuente": "pixabay", "id": str(x["id"]), "tipo": tipo, "titulo": _texto(x.get("tags")), "autor": _texto(x.get("user")), "licencia": "Pixabay", "obliga": False, "pagina": x.get("pageURL")}
        if tipo == "video":
            v = next((x["videos"][k] for k in ("large", "medium", "small") if x.get("videos", {}).get(k, {}).get("url")), None)
            if v:
                salen.append(c | {"ancho": v["width"], "alto": v["height"], "dura": x.get("duration"), "mini": v.get("thumbnail"), "url": v["url"]})
        else:
            salen.append(c | {"ancho": x["imageWidth"], "alto": x["imageHeight"], "mini": x["webformatURL"], "url": x["largeImageURL"]})
    return salen


def chica(x: dict) -> bool:
    """A pantalla completa se vería borrosa."""
    return x["tipo"] == "foto" and min(x.get("ancho") or 9999, x.get("alto") or 9999) < 700


def busca(que: str, tipo: str = "foto", forma: str | None = None, n: int = 24, fuente: str | None = None, paciencia: float = 0) -> dict:
    """{resultados, fallos}: lo que hay, mezclado por fuentes para que no mande una sola. `paciencia`: los segundos que se puede esperar a una
    web que pide un respiro cuando las otras no traen bastante; si no llega, `espera` dice cuándo volver a preguntar."""
    if tipo not in ("foto", "video"):
        raise Fallo(dos("Se buscan fotos o vídeos: «foto» o «video»", "Search for photos or videos: “foto” or “video”"))
    if forma and forma not in ("vertical", "horizontal", "cuadrado"):
        raise Fallo("La forma es vertical, horizontal o cuadrado")
    if len(que.strip()) < 2:
        raise Fallo(dos("Escribe qué buscas", "Type what you are looking for"))
    usan = [f for f in ([fuente] if fuente else ["pexels", "commons", "openverse", "pixabay"]) if f in FUENTES and (f not in CON_CLAVE or clave(f))]
    if not usan:
        raise Fallo(dos(f"Para buscar en {FUENTES.get(fuente, fuente)} hace falta su clave gratuita: Ajustes → Claves", f"{FUENTES.get(fuente, fuente)} needs its free key: Settings → Keys"))
    fallos, esperas, guarda = {}, {}, CASA / "archivo"

    def una(f, paciente=0.0):
        """Lo ya buscado no se vuelve a pedir en dos semanas, y si una web ha dicho que esperemos, se espera."""
        mia = guarda / f"{huella(f, ' '.join(que.lower().split()), tipo, forma, n)}.json"
        if (ya := lee(mia)) and time.time() - ya["cuando"] < 14 * 86400:
            return ya["hay"]
        if (falta := lee(guarda / f"espera_{f}.json", {}).get("hasta", 0) - time.time()) > max(paciente, 2):
            fallos[FUENTES[f]], esperas[f] = str(Espera(falta)), falta
            return []
        if falta > 0:
            time.sleep(falta + 0.3)
            paciente -= falta
        fallos.pop(FUENTES[f], None)
        esperas.pop(f, None)
        while True:
            try:
                hay = {"openverse": _openverse, "commons": _commons, "pexels": _pexels, "pixabay": _pixabay}[f](que, tipo, forma, n)
                escribe(mia, {"cuando": time.time(), "hay": hay})
                return hay
            except Espera as e:
                escribe(guarda / f"espera_{f}.json", {"hasta": time.time() + e.s})
                if e.s > paciente:
                    fallos[FUENTES[f]] = str(e)
                    esperas[f] = e.s
                    return []
                paciente -= e.s + 1
                time.sleep(e.s + 0.3)
            except Fallo as e:
                fallos[FUENTES[f]] = str(e)
                return []
    with ThreadPoolExecutor(4) as ex:
        listas = list(ex.map(una, usan))
        if sum(map(len, listas)) < min(n, 8) and (pronto := [f for f in esperas if esperas[f] <= paciencia]):  # solo si hace falta: con lo de las otras suele haber de sobra
            di(dos(f"{' y '.join(FUENTES[f] for f in pronto)}: pide un respiro. Espero {round(max(esperas[f] for f in pronto))} s y le vuelvo a preguntar.",
                   f"{' and '.join(FUENTES[f] for f in pronto)} asked for a pause. Trying again in {round(max(esperas[f] for f in pronto))} s."))
            listas += ex.map(lambda f: una(f, paciencia), pronto)
    salen, vistos = [], set()
    for x in (x for fila in range(max(map(len, listas), default=0)) for l in listas for x in l[fila : fila + 1]):
        quien = urllib.parse.unquote(str(x["url"]).split("?")[0]).rpartition("/")[2].lower()  # Openverse también enseña lo de Commons
        minuscula = x["tipo"] == "foto" and max(x.get("ancho") or 9999, x.get("alto") or 9999) < 500
        if quien not in vistos and not minuscula and not DE_IA.search(f"{x['titulo']} {x['autor']}"):
            vistos.add(quien)
            salen.append(x)
    salen.sort(key=chica)
    for x in salen:
        x["clave"] = huella(x["fuente"], x["id"], x["tipo"])
    escribe(sitio().trabajo / "archivo.json", {**lee(sitio().trabajo / "archivo.json", {}), **{x["clave"]: x for x in salen}})
    return {"resultados": salen[: n * 2], "fallos": fallos, **({"espera": round(min(esperas.values())) + 1} if esperas and min(esperas.values()) < 90 else {})}


def abre(*urls: str, paciencia: float = 75):
    """Para bajar. Si una dirección no deja, se prueba la siguiente; si la web dice que esperemos un momento, se espera."""
    while True:
        espera, fallo = None, None
        for u in urls:
            try:
                return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENTE}), timeout=60)
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    fallo = e
                    continue
                s = e.headers.get("retry-after") or ""
                espera = min(int(s) if s.isdigit() else 60, 9e9 if espera is None else espera)
        if espera is None:
            raise fallo
        if espera + 1 > paciencia:
            raise Espera(espera, True)
        paciencia -= espera + 1
        time.sleep(espera + 0.3)


def baja(video: str, x: dict | str) -> Path:
    """Baja uno a los clips del vídeo y apunta de quién es."""
    if isinstance(x, str):
        x = lee(sitio().trabajo / "archivo.json", {}).get(x) or None
        if not x:
            raise Fallo(dos("Ese resultado ya no está: vuelve a buscar", "That result is gone: search again"))
    d = carpeta(video) / "clips"
    d.mkdir(exist_ok=True)
    base = f"archivo-{limpia_nombre(x['titulo'])[:40] or x['tipo']}-{x['id'][:8]}"
    f = next((d / a for a in lee(d / "creditos.json", {}) if a.startswith(base + ".") and (d / a).exists()), None)
    if not f:
        tmp = d / f".{base}.parte"
        try:
            with abre(*(u for u in (x["url"], x.get("otra")) if u)) as r, tmp.open("wb") as s:
                ext = Path(urllib.parse.urlparse(r.url).path).suffix.lower()
                f = d / f"{base}{ext if ext in FOTO | VIDEO | {'.webm', '.ogv', '.tif', '.tiff'} else '.mp4' if x['tipo'] == 'video' else '.jpg'}"
                lleva, pesa = 0, int(r.headers.get("content-length") or 0)
                while b := r.read(1 << 20):
                    s.write(b)
                    lleva += len(b)
                    if lleva > 600 << 20:
                        raise Fallo(dos("Es demasiado grande", "It is too large"))
                if lleva < pesa:
                    raise Fallo(dos("Se ha cortado la bajada: prueba otra vez", "The download was cut off: try again"))
            if f.suffix in (".webm", ".ogv"):  # se pasa a MP4: así lo abre cualquier programa
                m = f.with_suffix(".mp4")
                ffmpeg("-i", tmp, "-c:v", "libx264", "-preset", "veryfast", "-crf", 17, "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:a", "aac", m)
                f = m
            elif f.suffix in (".tif", ".tiff"):
                from PIL import Image
                f = f.with_suffix(".jpg")
                Image.open(tmp).convert("RGB").save(f, quality=94)
            else:
                tmp.replace(f)
        except OSError as e:
            raise Fallo(dos(f"No se ha podido bajar: {e}", f"Download failed: {e}")) from e
        finally:
            tmp.unlink(missing_ok=True)
    c = d / "creditos.json"
    escribe(c, {**lee(c, {}), f.name: {k: x.get(k) for k in ("titulo", "autor", "licencia", "obliga", "pagina", "fuente")}})
    return f


def creditos(video: str) -> list[str]:
    """Las líneas de crédito de lo que obliga a citar."""
    return [f"{x['titulo']}{', ' + x['autor'] if x['autor'] else ''} ({x['licencia']}, {FUENTES.get(x['fuente'], x['fuente'])})" for x in lee(carpeta(video) / "clips/creditos.json", {}).values() if x.get("obliga")]
