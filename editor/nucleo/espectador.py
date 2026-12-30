"""Alguien que no sabe nada del vídeo, lo ve una vez y cuenta lo que ha entendido. Quien edita ya sabe la historia y no nota lo que falta;
este Claude no ha visto ni el encargo ni el montaje: solo lo que vería cualquiera en el móvil. Gasta muy poco: unas imágenes y una respuesta."""
from __future__ import annotations

import base64
import io
import json
import os
import re
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw

from . import comun
from .comun import ajustes_ordenador, aviso, claude, dos, escribe, huella, lee, sello

VERSION = 1
BASTA = 8  # de 0 a 10: con menos, la IA no lo da por terminado
COLS, FILAS, TOPE = 5, 3, 45

ES = """Eres una persona cualquiera que va pasando vídeos en el móvil. No conoces a quien ha hecho este ni sabes qué quería contar. Te lo enseño fotograma a fotograma, en orden y con su segundo, y te digo lo que se oye.

Cuenta solo lo que has entendido viéndolo. No completes con lo que sepas de otra parte ni busques la intención: si te lo tienes que imaginar, es que no se entiende. No seas amable: a un vídeo nadie le hace el favor de esforzarse.

Fíjate en esto:
- Quién sale, qué pasa y de qué va. En qué segundo lo has sabido.
- Por qué está ahí cada imagen. Si una no tiene que ver con lo que se oye en ese momento, o no sabes qué es, apúntala.
- Zooms, efectos, textos o cortes que marean, distraen o tapan lo que quieres ver.
- Lo que se ve borroso, cortado por el borde o no da tiempo a leer.

No busques fallos por buscarlos: apunta solo lo que te haya hecho perderte o apartar la vista. Si no hay nada, deja la lista vacía.

Contesta únicamente con este JSON, en español:
{"cuenta": "en una o dos frases, qué has visto y de qué va", "quien": "quién sale, o null si no sale nadie", "lo_supe": segundo en el que supiste de qué iba (null si nunca), "confunde": [{"t": segundo, "que": "qué no se entiende o molesta, en una frase"}], "sobra": [{"t": segundo, "que": "qué quitarías sin perder nada"}], "me_iria": segundo en el que habrías pasado al siguiente (null si lo verías entero), "mejor": "lo que mejor funciona, en una frase", "nota": de 0 a 10, cuánto se entiende}

La nota: 10, lo entiende cualquiera a la primera; 8, se entiende con alguna duda pequeña; 6, me he perdido en algún momento; 4, sé más o menos el tema y poco más; 2, no sé qué he visto."""

EN = """You are an ordinary person scrolling through videos on your phone. You don't know who made this one or what they were trying to say. I'll show it to you frame by frame, in order, with timestamps, and tell you what is heard.

Say only what you understood from watching. Don't fill gaps with outside knowledge or look for the intention: if you have to imagine it, it isn't clear. Don't be nice: nobody does a video the favour of making an effort.

Look at this:
- Who is in it, what happens and what it's about. At which second you knew.
- Why each picture is there. If one has nothing to do with what is being heard at that moment, or you can't tell what it is, note it.
- Zooms, effects, texts or cuts that are dizzying, distracting or cover what you want to see.
- Anything blurry, cut off by the edge, or gone before you can read it.

Don't hunt for faults: note only what made you get lost or look away. If there's nothing, leave the list empty.

Answer only with this JSON, in English:
{"cuenta": "in one or two sentences, what you saw and what it's about", "quien": "who is in it, or null if nobody is", "lo_supe": second at which you knew what it was about (null if never), "confunde": [{"t": second, "que": "what is unclear or annoying, in one sentence"}], "sobra": [{"t": second, "que": "what you would remove without losing anything"}], "me_iria": second at which you'd have scrolled away (null if you'd watch it all), "mejor": "what works best, in one sentence", "nota": from 0 to 10, how clear it is}

The score: 10, anyone gets it first time; 8, clear with some small doubt; 6, I got lost at some point; 4, I roughly know the topic and little else; 2, I don't know what I saw."""


def puede() -> bool:
    return bool(claude())


def toca() -> bool:
    """Lo mira él solo cuando quien edita es una IA. A una persona se le ofrece un botón."""
    return bool(os.environ.get("VC_IA") or os.environ.get("CLAUDECODE")) and ajustes_ordenador().get("espectador", True)


def _tiempos(l: dict) -> list[float]:
    """Un fotograma por segundo, y al menos uno de cada plano, que uno corto también se ve."""
    paso, total = 1.0, l["total"]
    while True:
        ts = []
        for p in l["planos"]:
            d = p["fin"] - p["en"]
            n = max(1, round(d / paso))
            ts += [p["en"] + d * (k + 0.5) / n for k in range(n)]
        if len(ts) <= TOPE or paso > total:
            return [round(min(t, total - 0.08), 2) for t in ts[:TOPE]]
        paso *= 1.15


def _hojas(v: Path, l: dict) -> list[str]:
    """Los fotogramas con su segundo, en hojas que se leen bien."""
    from .vistas import foto, letra
    ts, salen = _tiempos(l), []
    alto = 512 if l.get("formato", "9:16") in ("9:16", "4:5") else 300
    for k in range(0, len(ts), COLS * FILAS):
        ims = [foto(v, t, alto) for t in ts[k : k + COLS * FILAS]]
        w, h = ims[0].size
        hoja = Image.new("RGB", (COLS * (w + 6), -(-len(ims) // COLS) * (h + 28)), (16, 16, 18))
        d = ImageDraw.Draw(hoja)
        for i, (im, t) in enumerate(zip(ims, ts[k:])):
            x, y = i % COLS * (w + 6), i // COLS * (h + 28)
            hoja.paste(im, (x, y + 24))
            d.text((x + 3, y + 2), f"{t:.1f} s", font=letra(18), fill=(255, 255, 255))
        b = io.BytesIO()
        hoja.save(b, "JPEG", quality=86)
        salen.append(base64.b64encode(b.getvalue()).decode())
    return salen


def _oye(l: dict) -> str:
    from .habla import frases
    ws = l.get("dicho", [])
    if not ws:
        return dos("No habla nadie: solo hay música y efectos.", "Nobody talks: there's only music and effects.")
    return "\n".join(f"{f['en']:.1f}–{f['fin']:.1f} s: {f['t']}" for f in frases(ws))


def _pregunta(sistema: str, texto: str, imagenes: list[str]) -> str:
    """Una pregunta suelta al Claude de la persona, sin herramientas ni memoria de nada."""
    casa = comun.CASA / "espectador"
    casa.mkdir(parents=True, exist_ok=True)
    entorno = {k: x for k, x in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT")} | {"DISABLE_AUTOUPDATER": "1"}
    msg = {"type": "user", "message": {"role": "user", "content": [*({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": x}} for x in imagenes), {"type": "text", "text": texto}]}}
    p = subprocess.run([claude(), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--strict-mcp-config", "--tools", "", "--no-session-persistence", "--model", ajustes_ordenador().get("modelo") or "sonnet", "--system-prompt", sistema],
                       input=(json.dumps(msg) + "\n").encode(), capture_output=True, timeout=180, cwd=casa, env=entorno, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for x in reversed(p.stdout.decode("utf-8", "replace").splitlines()):
        try:
            e = json.loads(x)
        except ValueError:
            continue
        if e.get("type") == "result":
            if e.get("is_error"):
                raise ValueError(str(e.get("result"))[:300])
            return str(e.get("result") or "")
    raise ValueError((p.stderr or p.stdout).decode("utf-8", "replace")[-300:])


def mira(v: Path, l: dict, m: dict | None, obra: Path, pregunta: bool = True) -> dict | None:
    """{cuenta, quien, lo_supe, confunde, sobra, me_iria, mejor, nota, veces}, o None si no se ha podido. De un mismo montaje se pregunta una vez;
    con `pregunta` a falso, solo lo que ya dijo de este."""
    f, de = obra / "espectador.json", huella(VERSION, sello(m), l.get("formato"), dos("es", "en"))
    antes = lee(f, {})
    if antes.get("de") == de:
        return antes
    # Cuántas veces seguidas no le ha convencido: a la tercera se deja de insistir. Si ya valía, o fue hace rato, es otro trabajo
    seguidas = 0 if antes.get("nota", 0) >= BASTA or not f.exists() or time.time() - f.stat().st_mtime > 2400 else antes.get("veces", 0)
    if not pregunta or not puede():
        return None
    try:
        t = _pregunta(dos(ES, EN), dos(f"El vídeo dura {l['total']:.0f} s. Lo que se oye:\n{_oye(l)}", f"The video lasts {l['total']:.0f} s. What is heard:\n{_oye(l)}"), _hojas(v, l))
        r = json.loads(t[t.index("{") : t.rindex("}") + 1])
        num = lambda x, a, b: min(b, max(a, float(x))) if isinstance(x, (int, float)) and not isinstance(x, bool) else None  # noqa: E731
        cosas = lambda k: [{"t": num(x.get("t"), 0, l["total"]), "que": re.sub(r"\s+", " ", str(x["que"]))[:220]} for x in r.get(k) or [] if isinstance(x, dict) and x.get("que")][:6]  # noqa: E731
        if (nota := num(r.get("nota"), 0, 10)) is None:
            raise ValueError("sin nota")
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        aviso(dos(f"No lo ha podido mirar nadie de fuera ({str(e)[:160]}). El resto de la revisión sí está hecho.", f"Nobody from outside could watch it ({str(e)[:160]}). The rest of the check is done."))
        return None
    sale = {"de": de, "cuenta": str(r.get("cuenta") or ""), "quien": r.get("quien") or None, "lo_supe": num(r.get("lo_supe"), 0, l["total"]), "me_iria": num(r.get("me_iria"), 0, l["total"]), "confunde": cosas("confunde"), "sobra": cosas("sobra"),
            "mejor": str(r.get("mejor") or ""), "nota": round(nota, 1), "veces": seguidas + 1}
    escribe(f, sale)
    return sale
