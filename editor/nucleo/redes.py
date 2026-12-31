"""Publicar y traer los números. Se habla con las redes a través de Zernio, que ya tiene hechos los permisos con TikTok,
Instagram, YouTube y las demás (pedirlos por tu cuenta son semanas). Sin clave, todo se puede hacer a mano.

Formato de la API: paquete oficial `@zernio/node` de npm.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import mimetypes
import os
import re
import statistics
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import canal, entrega, medios
from .comun import Fallo, ajustes_ordenador, carpeta, codigo_de, di, dos, escribe, huella, lee, nombra, sitio

API = os.environ.get("VC_ZERNIO") or "https://zernio.com/api"
REDES = {k: v for k, v in canal.REDES.items() if k != "pinterest"}
SUBIR = {"tiktok": "https://www.tiktok.com/tiktokstudio/upload", "instagram": "https://www.instagram.com/", "youtube": "https://studio.youtube.com/", "facebook": "https://www.facebook.com/reels/create", "linkedin": "https://www.linkedin.com/feed/",
         "twitter": "https://x.com/compose/post", "threads": "https://www.threads.net/", "pinterest": "https://www.pinterest.com/pin-creation-tool/"}
publicados = lambda: sitio().raiz / "datos/publicados.json"
_metricas = lambda: sitio().raiz / "datos/metricas.csv"
_ahora = lambda: sitio().raiz / "datos/ahora.json"
COLUMNAS = "video,red,cuando,publicado,visitas,entero_pct,se_quedan_pct,tiempo_medio_s,me_gusta,comentarios,compartidos,guardados,seguidores,lista,notas".split(",")
MOMENTOS = [("24h", 20, 60), ("72h", 60, 150), ("7d", 150, 24 * 21)]  # horas desde que se publicó


def publicado_a_mano(video: str, red: str, url: str | None = None, cuando: str | None = None) -> dict:
    """La persona lo ha subido ella misma."""
    if red not in canal.REDES:
        raise Fallo(f"No existe la red «{red}». Hay: {', '.join(canal.REDES)}")
    return apunta(codigo_de(video), {red: {"estado": "publicado", "cuando": cuando or ahora().isoformat(timespec="seconds"), "url": url}})


_DE_QUIEN = {"tiktok.com": "tiktok", "instagram.com": "instagram", "youtube.com": "youtube", "youtu.be": "youtube", "facebook.com": "facebook", "fb.watch": "facebook", "linkedin.com": "linkedin", "x.com": "twitter", "twitter.com": "twitter",
             "threads.net": "threads", "threads.com": "threads", "pinterest.com": "pinterest", "pinterest.es": "pinterest", "pin.it": "pinterest"}


def red_de(url: str) -> str | None:
    """De qué red es un enlace."""
    d = (urllib.parse.urlsplit(url).hostname or "").lower()
    return next((r for k, r in _DE_QUIEN.items() if d == k or d.endswith("." + k)), None)


def publicado_en(video: str, donde: list[str]) -> list[str]:
    """Cada cosa de `donde` es una red («tiktok») o el enlace del vídeo ya publicado."""
    salen = []
    for x in donde:
        red = red_de(x) if x.startswith("https://") else x.lower()
        if not red:
            raise Fallo(f"No sé de qué red es {x}")
        publicado_a_mano(video, red, x if x.startswith("https://") else None)
        salen.append(REDES.get(red) or canal.REDES[red])
    return salen


def ahora() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def fecha(s: str) -> dt.datetime:
    d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.astimezone()


def clave() -> str | None:
    d = ajustes_ordenador()
    return os.environ.get("ZERNIO_API_KEY") or d.get(f"zernio_{sitio().canal}") or d.get("zernio")


def _pide(metodo: str, ruta: str, cuerpo: dict | None = None, con: str | None = None, **q) -> dict:
    k = con or clave()
    if not k:
        raise Fallo(dos("Las redes no están conectadas. Se conectan en Ajustes → Redes.", "Your accounts are not connected yet. Connect them in Settings → Accounts."))
    url = API + ruta + ("?" + urllib.parse.urlencode({a: b for a, b in q.items() if b is not None}) if q else "")
    cab = {"Authorization": f"Bearer {k}", "Accept": "application/json", "User-Agent": "video-studio/1"}
    if cuerpo is not None:
        cab["Content-Type"] = "application/json"
        if metodo == "POST" and ruta == "/v1/posts":  # si se corta la conexión y se repite, no se publica dos veces
            cab["Idempotency-Key"] = huella(cuerpo)
    r = urllib.request.Request(url, json.dumps(cuerpo).encode() if cuerpo is not None else None, cab, method=metodo)
    try:
        with urllib.request.urlopen(r, timeout=300 if metodo == "POST" else 60) as s:
            return json.loads(s.read() or b"{}")
    except urllib.error.HTTPError as e:
        t = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(t)
            t = j.get("error") or j.get("message") or t
        except ValueError:
            pass
        if e.code == 401:
            raise Fallo(dos("Zernio no acepta la clave. Cópiala otra vez desde su web.", "Zernio rejects the key. Copy it again from their site.")) from e
        raise Fallo(f"Zernio ({e.code}): {str(t)[:300]}") from e
    except OSError as e:
        raise Fallo(dos(f"No se puede hablar con Zernio: {e}", f"Can't reach Zernio: {e}")) from e


def cuentas(con: str | None = None) -> dict[str, dict]:
    """{«tiktok»: {id, usuario, activa}} de lo que hay conectado. Si hay varias en una red, la que has puesto en el canal."""
    mias, salen = canal.perfil()["redes"], {}
    for a in _pide("GET", "/v1/accounts", con=con).get("accounts", []):
        red = a.get("platform")
        if red not in REDES:
            continue
        x = {"id": a["_id"], "usuario": (a.get("username") or a.get("displayName") or "").lstrip("@"), "activa": a.get("isActive", True), "enlace": a.get("profileUrl")}
        if red not in salen or x["usuario"].lower() == mias.get(red, "").lower().lstrip("@") != "":
            salen[red] = x
    return salen


# ---------------------------------------------------------------- publicar
def _sube(f: Path) -> str:
    tipo = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    r = _pide("POST", "/v1/media/presign", {"filename": f.name, "contentType": tipo, "size": f.stat().st_size})
    with f.open("rb") as s:
        q = urllib.request.Request(r["uploadUrl"], s, {"Content-Type": tipo, "Content-Length": str(f.stat().st_size)}, method="PUT")
        try:
            urllib.request.urlopen(q, timeout=900).read()
        except OSError as e:
            raise Fallo(f"No se ha podido subir {f.name}: {e}") from e
    return r["publicUrl"]


def programa(video: str, redes: list[str], cuando: str | None, promocion: bool = False, zona: str | None = None) -> dict:
    """Programa (o publica ya, si `cuando` es None). Solo lo llama la app cuando la persona pulsa el botón: no hay orden para la IA."""
    codigo, d, s = codigo_de(video), carpeta(video), sitio()
    p, t = s.publicar / d.name, entrega.textos(video)
    mp4, tapa = p / f"{codigo}.mp4", p / "portada.jpg"
    if not mp4.exists():
        raise Fallo(dos(f"{codigo} no está terminado: falta el vídeo en publicar/", f"{codigo} is not finished: the video is missing from publicar/"))
    if entrega.al_dia(codigo) is False:
        raise Fallo(dos("Has cambiado el montaje después de hacer este vídeo. Haz el final otra vez, y míralo.", "The edit changed after this video was made. Render the final again, and watch it."))
    hay = cuentas()
    if mal := [REDES[r] for r in redes if r not in hay]:
        raise Fallo(dos(f"No está conectada: {', '.join(mal)}", f"Not connected: {', '.join(mal)}"))
    if mal := [REDES[r] for r in redes if not entrega.texto_para(video, r)]:
        raise Fallo(dos(f"Falta el texto para {', '.join(mal)}", f"The text for {', '.join(mal)} is missing"))
    ya = lee(publicados(), {}).get(codigo, {}).get("redes", {})
    if mal := [REDES[r] for r in redes if ya.get(r, {}).get("estado") in ("programado", "publicado")]:
        raise Fallo(dos(f"{codigo} ya está en {', '.join(mal)}", f"{codigo} is already on {', '.join(mal)}"))
    v, tapa = _sube(mp4), _sube(tapa) if tapa.exists() else None
    destinos = []
    for r in redes:
        extra, idioma = {}, canal.ficha(codigo)["encargo"].get("idioma") or canal.perfil()["idioma"]
        if r == "tiktok":
            extra = {"privacyLevel": "PUBLIC_TO_EVERYONE", "allowComment": True, "allowDuet": True, "allowStitch": True, "contentPreviewConfirmed": True, "expressConsentGiven": True,
                     "commercialContentType": "brand_organic" if promocion else "none", "videoCoverTimestampMs": int((lee(d / "montaje.json", {}).get("portada", {}).get("en", 0.5)) * 1000)}
        elif r == "instagram":
            extra = {"shareToFeed": True, "firstComment": t.get("comentario") or None, "instagramThumbnail": tapa}
        elif r == "youtube":
            extra = {"title": entrega.titulo_youtube(video), "visibility": "public", "madeForKids": False, "categoryId": str(t.get("categoria") or "22"), "firstComment": t.get("comentario") or None, "defaultLanguage": idioma, "defaultAudioLanguage": idioma}
        destinos.append({"platform": r, "accountId": hay[r]["id"], "customContent": entrega.texto_para(video, r), "platformSpecificData": {a: b for a, b in extra.items() if b is not None}})
    cuerpo = {"content": entrega.texto_para(video, redes[0]), "externalId": f"{s.canal}-{codigo}", "mediaItems": [{"type": "video", "url": v}], "platforms": destinos, "timezone": zona or "UTC"}
    cuerpo |= {"scheduledFor": cuando} if cuando else {"publishNow": True}
    post = _pide("POST", "/v1/posts", cuerpo).get("post", {})
    apunta(codigo, {r: {"estado": "programado", "cuando": cuando or ahora().isoformat(timespec="seconds")} for r in redes}, post.get("_id"))
    return repasa(codigo, post)


def apunta(codigo: str, redes: dict, post: str | None = None) -> dict:
    """Deja escrito dónde está cada vídeo. Lo que se publica a mano también pasa por aquí."""
    todo = lee(publicados(), {})
    x = todo.setdefault(codigo, {"redes": {}})
    for r, d in redes.items():
        antes = {k: v for k, v in x["redes"].get(r, {}).items() if k != "error" or d.get("estado") == "fallo"}  # si se ha vuelto a intentar, el fallo de antes ya no cuenta
        x["redes"][r] = {**antes, **{k: v for k, v in d.items() if v}, **({"post": post} if post else {})}
    escribe(publicados(), todo)
    return x


def repasa(codigo: str, post: dict | None = None) -> dict:
    """Mira en Zernio cómo ha ido lo programado."""
    x = lee(publicados(), {}).get(codigo, {"redes": {}})
    for pid in {d["post"] for d in x["redes"].values() if d.get("post")}:
        p = post if post and post.get("_id") == pid else _pide("GET", f"/v1/posts/{pid}").get("post", {})
        nuevos = {}
        for t in p.get("platforms", []):
            r, e = t.get("platform"), t.get("status")
            if r in x["redes"]:
                nuevos[r] = {"estado": {"published": "publicado", "failed": "fallo", "cancelled": "fallo"}.get(e, "programado"), "url": t.get("platformPostUrl"),
                             "cuando": t.get("publishedAt"), "error": t.get("errorMessage") if e in ("failed", "cancelled") else None}
        x = apunta(codigo, nuevos)
    return x


# ---------------------------------------------------------------- números
def _dura(video: str | None) -> float:
    """Lo que dura el vídeo que se publicó, aunque se hiciera en otro ordenador."""
    f = next(sitio().publicar.glob(f"{video}*/{video}.mp4"), None) if video else None
    return medios.datos(f)["dura"] if f and medios.sirve(f) else 0.0


def _fila(a: dict, dura: float) -> dict:
    n = lambda k: a.get(k) or 0
    f = {"visitas": n("views") or n("impressions"), "me_gusta": n("likes"), "comentarios": n("comments"), "compartidos": n("shares"), "guardados": n("saves")}
    if a.get("follows") is not None:
        f["seguidores"] = a["follows"]
    if a.get("completionRate"):
        f["entero_pct"] = round(a["completionRate"] * 100, 1)
    if a.get("igReelsAvgWatchTime"):
        f["tiempo_medio_s"] = round(a["igReelsAvgWatchTime"] / 1000, 1)
        if dura and "entero_pct" not in f:
            f["entero_pct"] = round(min(100, f["tiempo_medio_s"] / dura * 100), 1)
    if a.get("reelsSkipRate"):
        f["se_quedan_pct"] = round(100 - a["reelsSkipRate"], 1)
    return f


def numeros() -> dict:
    """Trae las estadísticas de todo lo publicado y apunta en metricas.csv lo que toque (24 h, 72 h, 7 días)."""
    pub = lee(publicados(), {})
    for c, x in pub.items():
        if any(d.get("estado") == "programado" and d.get("post") for d in x["redes"].values()):
            repasa(c)
    pub, salen, pagina = lee(publicados(), {}), {}, 1
    limpia = lambda u: re.sub(r"^https?://(www\.|m\.)?|[?#].*$|/+$", "", u or "").lower()
    por_url = {limpia(d["url"]): (c, r) for c, x in pub.items() for r, d in x["redes"].items() if d.get("url")}
    por_post = {d["post"]: c for c, x in pub.items() for d in x["redes"].values() if d.get("post")}
    desde = (ahora() - dt.timedelta(days=90)).date().isoformat()
    while True:
        r = _pide("GET", "/v1/analytics", fromDate=desde, limit=100, page=pagina, source="all")
        for p in r.get("posts", []):
            trozos = p.get("platforms") or [{"platform": p.get("platform"), "platformPostUrl": p.get("platformPostUrl"), "analytics": p.get("analytics")}]
            for t in trozos:
                red, url = t.get("platform") or p.get("platform"), t.get("platformPostUrl") or p.get("platformPostUrl")
                if red not in REDES:
                    continue
                c = por_post.get(p.get("latePostId")) or por_url.get(limpia(url), (None,))[0]
                salen[f"{c or '?'}·{red}·{limpia(url) or p.get('_id')}"] = {"video": c, "red": red, "url": url, "publicado": t.get("publishedAt") or p.get("publishedAt"), "titulo": (p.get("content") or "")[:80], "a": t.get("analytics") or p.get("analytics") or {}}
        if pagina >= (r.get("pagination") or {}).get("pages", 1):
            break
        pagina += 1
    filas = []
    for x in salen.values():
        filas.append({k: x[k] for k in ("video", "red", "url", "publicado", "titulo")} | _fila(x["a"], _dura(x["video"])))
    escribe(_ahora(), {"cuando": ahora().isoformat(timespec="seconds"), "filas": sorted(filas, key=lambda f: f["publicado"] or "", reverse=True)})
    nuevos = [f for f in filas if f["video"] and f["publicado"] and _al_csv(f)]
    return {"filas": len(filas), "apuntadas": len(nuevos)}


def _csv() -> list[dict]:
    if not _metricas().exists():
        return []
    with _metricas().open(encoding="utf-8", newline="") as s:
        return list(csv.DictReader(s))


def _al_csv(f: dict) -> bool:
    h = (ahora() - fecha(f["publicado"])).total_seconds() / 3600
    cuando = next((n for n, a, b in MOMENTOS if a <= h < b), None)
    filas = _csv()
    if not cuando or any((x["video"], x["red"], x["cuando"]) == (f["video"], f["red"], cuando) for x in filas):
        return False
    filas.append({c: f.get(c, "") for c in COLUMNAS} | {"cuando": cuando, "publicado": f["publicado"][:16]})
    _metricas().parent.mkdir(parents=True, exist_ok=True)
    with _metricas().open("w", encoding="utf-8", newline="") as s:
        w = csv.DictWriter(s, COLUMNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    return True


def resumen() -> dict:
    """Los números tal como los enseña el Estudio: cada vídeo comparado con la mediana del canal en esa red."""
    vivos = lee(_ahora(), {"cuando": None, "filas": []})
    filas = [dict(f) for f in vivos["filas"]]
    tengo = {(f["video"], f["red"]) for f in filas}
    ultimas = {}
    for x in _csv():  # lo apuntado a mano
        ultimas[(x["video"], x["red"])] = x
    for k, x in ultimas.items():
        if k not in tengo:
            filas.append({c: (float(x[c]) if c in COLUMNAS[4:13] and x.get(c) not in ("", None) else x.get(c) or None) for c in COLUMNAS})
    for red in REDES:
        suyas = [f for f in filas if f["red"] == red and f.get("visitas")]
        m = statistics.median([f["visitas"] for f in suyas]) if suyas else 0
        for f in suyas:
            f["veces"] = round(f["visitas"] / m, 2) if m else None
            f["pronto"] = len(suyas) < 5
    return {"cuando": vivos["cuando"], "filas": sorted(filas, key=lambda f: f.get("publicado") or "", reverse=True), "publicados": lee(publicados(), {}), "hora": mejor_hora(filas)}


def mejor_hora(filas: list[dict]) -> dict | None:
    """La hora a la que mejor nos va, si hay bastante para decirlo: doce publicaciones, tres a esa hora y un 20 % mejor que lo normal."""
    por: dict[int, list[float]] = {}
    for f in filas:
        if f.get("veces") and f.get("publicado"):
            try:
                por.setdefault(fecha(f["publicado"]).astimezone().hour, []).append(f["veces"])
            except ValueError:
                continue
    if sum(map(len, por.values())) < 12:
        return None
    n, h, v = max(((statistics.median(x), h, x) for h, x in por.items() if len(x) >= 3), default=(0, 0, []))
    return {"hora": f"{h:02d}:00", "veces": round(n, 2), "n": len(v)} if n >= 1.2 else None


def ordena() -> None:
    r = numeros()
    di(f"Números al día: {r['filas']} publicaciones, {r['apuntadas']} filas nuevas en {nombra(_metricas())}")
