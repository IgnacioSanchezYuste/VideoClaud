"""La marca, sacada de su propia web: nombre, frase, logo y colores. Es una propuesta: decide la persona."""
from __future__ import annotations

import colorsys
import html
import io
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from .comun import Fallo, dos, sitio

AGENTE = "Mozilla/5.0 (compatible; video-studio/1)"


def _trae(url: str, tope: int = 4 << 20) -> tuple[bytes, str, str]:
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise Fallo(dos("Eso no es la dirección de una web", "That is not a web address"))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"}), timeout=20) as r:
            return r.read(tope), r.headers.get("Content-Type", ""), r.geturl()
    except urllib.error.HTTPError as e:
        raise Fallo(dos(f"La web responde con un error {e.code}", f"The site answers with error {e.code}")) from e
    except (OSError, ValueError) as e:
        que = str(getattr(e, "reason", e))
        por = (dos("su certificado ha caducado o no es suyo", "its certificate has expired or isn't its own") if "expired" in que or "ostname mismatch" in que or "self-signed" in que or "self signed" in que
               else dos("tarda demasiado en contestar", "it takes too long to answer") if "timed out" in que else dos("mira si la dirección está bien escrita y si hay internet", "check the address and your internet connection"))
        raise Fallo(dos(f"No se puede abrir esa web: {por}", f"Can't open that site: {por}")) from e


def _atributos(t: str) -> dict:
    return {k.lower(): html.unescape(a or b or c) for k, a, b, c in re.findall(r"""([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", t)}


def _hex(c: str) -> str | None:
    c = c.strip().lower()
    if m := re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", c):
        x = m[1]
        return "#" + ("".join(q * 2 for q in x) if len(x) == 3 else x)
    if m := re.match(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)", c):
        return "#" + "".join(f"{min(255, int(v)):02x}" for v in m.groups())
    return None


def viveza(c: str) -> float:
    """Cuánto de «color de marca» tiene: ni gris ni casi blanco ni casi negro."""
    r, g, b = (int(c[i : i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return s * (1 - abs(2 * l - 1)) if 0.12 < l < 0.92 else 0


def de_imagen(p: Path) -> list[str]:
    """Los colores vivos de un logo, del que más ocupa al que menos."""
    from PIL import Image
    if p.suffix.lower() == ".svg":
        n = Counter(filter(None, (_hex(x) for x in re.findall(r"#[0-9a-fA-F]{3,6}\b|rgba?\([^)]*\)", p.read_text("utf-8", "replace")))))
        return [c for c, _ in n.most_common() if viveza(c) > 0.18][:4]
    im = Image.open(p).convert("RGBA")
    im.thumbnail((160, 160))
    n: Counter = Counter()
    for r, g, b, a in im.getdata():
        if a > 120:
            n["#" + "".join(f"{min(255, round(v / 24) * 24):02x}" for v in (r, g, b))] += 1
    vivos = [(c, k * (0.3 + viveza(c))) for c, k in n.items() if viveza(c) > 0.2]
    return [c for c, _ in sorted(vivos, key=lambda x: -x[1])][:4]


def mira(url: str) -> dict:
    """{nombre, lema, web, logos: [archivo], colores: [#…], redes: {…}}"""
    from .canal import REDES
    if not re.match(r"https?://", url):
        url = "https://" + url.strip().lstrip("/")
    cuerpo, _, final = _trae(url)
    s = cuerpo.decode("utf-8", "replace")
    junta = lambda u: urllib.parse.urljoin(final, html.unescape(u))
    meta = {}
    for t in re.findall(r"<meta\b[^>]*>", s, re.I):
        a = _atributos(t)
        if k := a.get("property") or a.get("name"):
            meta.setdefault(k.lower(), a.get("content", ""))
    titulo = html.unescape(re.sub(r"\s+", " ", (re.search(r"<title[^>]*>(.*?)</title>", s, re.I | re.S) or [0, ""])[1])).strip()
    # El nombre: el trozo del título que se parece a su dirección; si no, el último
    llano, trozos = lambda x: re.sub(r"[^a-z0-9]", "", x.lower()), re.split(r"\s+[|–—·-]\s+|:\s+", titulo)
    casa = llano(urllib.parse.urlparse(final).netloc.removeprefix("www.").rpartition(".")[0])
    nombre = meta.get("og:site_name") or next((x for x in trozos if len(llano(x)) > 2 and (llano(x) in casa or casa in llano(x) and len(x) < 30)), trozos[-1 if len(trozos) > 1 else 0])
    # Logos: los que lo dicen, el SVG de la cabecera y los iconos grandes
    cand: list[tuple[float, str]] = []
    for t in re.findall(r"<img\b[^>]*>", s, re.I):
        a = _atributos(t)
        u = a.get("src") or a.get("data-src")
        if u and re.search(r"logo|brand|marca", " ".join([u, a.get("class", ""), a.get("alt", ""), a.get("id", "")]), re.I):
            cand.append((3 + (1 if ".svg" in u else 0), junta(u)))
    for t in re.findall(r"<link\b[^>]*>", s, re.I):
        a = _atributos(t)
        rel = a.get("rel", "").lower()
        if "icon" in rel and a.get("href"):
            lado = int((re.search(r"(\d+)x", a.get("sizes", "")) or [0, 0])[1])
            cand.append((2.5 if "apple" in rel else 2.6 if a["href"].endswith(".svg") else 1 + min(1, lado / 200), junta(a["href"])))
    colores: Counter = Counter()
    if c := _hex(meta.get("theme-color", "")):
        colores[c] += 12
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", s, re.I | re.S))
    for t in re.findall(r"<link\b[^>]*>", s, re.I)[:30]:
        a = _atributos(t)
        if "stylesheet" in a.get("rel", "").lower() and a.get("href") and len(css) < 2_000_000:
            try:
                css += _trae(junta(a["href"]), 1 << 20)[0].decode("utf-8", "replace")
            except Fallo:
                continue
    for k, v in re.findall(r"(--[\w-]*(?:primary|brand|accent|principal|marca|acento)[\w-]*)\s*:\s*([^;}]+)", css, re.I):
        if c := _hex(v):
            colores[c] += 8
    for x in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\(\s*\d+[\s,]+\d+[\s,]+\d+", css):
        if c := _hex(x):
            colores[c] += 1
    d = sitio().trabajo / "marca"
    d.mkdir(parents=True, exist_ok=True)
    for viejo in d.glob("logo*"):
        viejo.unlink()
    logos: list[Path] = []
    for _, u in sorted(dict.fromkeys(cand), reverse=True)[:6]:
        try:
            b, tipo, _ = _trae(u)
        except Fallo:
            continue
        ext = ".svg" if "svg" in tipo or u.split("?")[0].endswith(".svg") else ".png"
        f = d / f"logo{len(logos) + 1}{ext}"
        try:
            if ext == ".svg":
                if re.search(rb"<script|on\w+\s*=|javascript:", b, re.I):  # un SVG puede llevar programa dentro
                    continue
                f.write_bytes(b)
            else:
                from PIL import Image
                im = Image.open(io.BytesIO(b)).convert("RGBA")
                if min(im.size) < 48:
                    continue
                im.save(f)
        except (OSError, ValueError):
            continue
        logos.append(f)
        if len(logos) >= 4:
            break
    for i, f in enumerate(logos[:2]):
        for k, c in enumerate(de_imagen(f)):
            colores[c] += 10 - 3 * k - 4 * i
    vivos = sorted((c for c in colores if viveza(c) > 0.22), key=lambda c: -colores[c] * (0.4 + viveza(c)))
    elegidos: list[str] = []
    for c in vivos:  # que no salgan cuatro naranjas casi iguales
        if all(sum(abs(int(c[i : i + 2], 16) - int(o[i : i + 2], 16)) for i in (1, 3, 5)) > 90 for o in elegidos):
            elegidos.append(c)
        if len(elegidos) >= 4:
            break
    redes = {}
    for r, patron in {"tiktok": r"tiktok\.com/@([\w.-]+)", "instagram": r"instagram\.com/([\w.]+)", "youtube": r"youtube\.com/(@[\w.-]+|c/[\w.-]+|channel/[\w-]+)", "facebook": r"facebook\.com/([\w.-]+)", "linkedin": r"linkedin\.com/(?:company|in)/([\w%-]+)", "twitter": r"(?:twitter|x)\.com/(\w+)"}.items():
        for m in re.finditer(r"(?<![\w-])(?:" + patron + ")", s):  # que «luckfox.com/…» no cuente como «x.com/…»
            if m[1].lower() not in ("p", "reel", "share", "sharer", "sharer.php", "share.php", "profile.php", "intent", "explore", "watch", "tr", "home", "embed", "plugins", "hashtag", "search", "login", "dialog", "groups", "events", "pages"):
                redes[r] = m[1].rpartition("/")[2].lstrip("@")
                break
    return {"nombre": nombre.strip()[:60], "lema": (meta.get("og:description") or meta.get("description") or "").strip()[:200], "web": urllib.parse.urlparse(final).netloc.removeprefix("www."), "logos": [str(f) for f in logos], "colores": elegidos, "redes": {k: v for k, v in redes.items() if k in REDES}}
