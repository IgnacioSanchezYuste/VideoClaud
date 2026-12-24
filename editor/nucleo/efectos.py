"""Efectos de sonido: 320 de dominio público (editor/banco/efectos), y cuáles pone solo cada estilo."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from . import medios
from .comun import APP, SR, Fallo, extension, lee

BANCO = APP / "editor/banco/efectos"
# Nombres cortos para no tener que saberse los 320
ALIAS = {
    "pop": "pop-medium-in", "clic": "click-snap-medium", "golpe": "boom-hit-medium", "golpe_suave": "boom-hit-soft", "golpe_fuerte": "boom-drop-medium", "barrido": "whoosh-fast-medium", "barrido_baja": "whoosh-medium-medium",
    "latigo": "whoosh-fast-hard", "subida": "riser-2s-soft", "subida_corta": "riser-1s-soft", "subida_larga": "riser-4s-soft", "caida": "faller-1s-soft", "disco": "digital-signal-drop", "camara": "mechanical-shutter-heavy",
    "tecla": "keyboard-letter-medium", "teclado": "keyboard-typing-quick-medium", "rotulador": "writing-marker-draw", "lapiz": "writing-pencil-write", "papel": "foley-paper-slide", "pagina": "props-page-turn", "sello": "impact-heavy-firm",
    "brillo": "shimmer-medium-soft", "campana": "tone-ding-mid", "caja": "money-register", "moneda": "money-coin-drop", "error": "notification-error-soft", "bien": "notification-success-clear", "aviso": "notification-attention-soft",
    "mensaje": "notification-message-in-soft", "glitch": "digital-glitch-clear", "contador": "data-countup-medium", "tictac": "time-clock", "aplauso": "celebration-applause-small", "confeti": "celebration-confetti", "grave": "bass-sub-drop-medium",
    "bajo": "bass-808-medium", "tension": "bass-rumble-medium", "metal": "cinematic-metal-big", "tambor": "cinematic-drum-big", "portazo": "cinematic-slam-big", "proyector": "mechanical-slider-heavy", "cinta": "props-tape", "tijeras": "props-scissors",
}
# Lo que suena con cada transición y cada pieza si el estilo no dice otra cosa: [sonido, volumen respecto a la voz, segundos desde que empieza]
TRANSICION = {"latigo": ["whoosh-fast-medium", -6], "zoom": ["whoosh-medium-medium", -7], "golpe": ["boom-hit-soft", -5], "empuja": ["swipe-medium-firm", -9], "lamina": ["swipe-slow-firm", -9], "papel": ["foley-paper-slide", -4],
              "brocha": ["writing-wipe", -6], "tinta": ["whoosh-slow-soft", -8], "circulo": ["whoosh-medium-soft", -9], "bloques": ["digital-blip-subtle", -10], "persiana": ["swipe-medium-soft", -10], "diagonal": ["whoosh-fast-soft", -9],
              "glitch": ["digital-glitch-clear", -7], "luz": ["shimmer-medium-soft", -12], "parpadeo": ["mechanical-shutter-light", -7], "carrusel": ["mechanical-slider-heavy", -6], "blanco": ["mechanical-shutter-heavy", -9], "desenfoque": ["whoosh-slow-soft", -11]}
PIEZA = {"titular": ["impact-deep-soft", -8], "gancho": ["pop-medium-in", -9], "palabra": ["impact-medium-soft", -9], "dato": ["data-countup-medium", -12], "lista": ["pop-small-in", -11, "paso"], "cita": ["foley-paper-touch", -10],
         "flecha": ["writing-marker-draw", -9], "marca": ["writing-marker-draw", -9], "subraya": ["writing-highlighter", -8], "chat": ["notification-message-in-soft", -12, "paso"], "comentario": ["notification-message-in-soft", -11],
         "mapa": ["writing-pencil-draw", -12], "documento": ["props-page-turn", -7], "foto": ["mechanical-shutter-light", -9], "fotos": ["foley-card-slide", -8, "paso"], "sello": ["impact-heavy-firm", -5], "fecha": ["keyboard-typing-quick-short", -12],
         "icono": ["pop-small-bubble", -11], "captura": ["whoosh-fast-soft", -11], "telefono": ["whoosh-medium-soft", -10], "comparativa": ["swish-medium", -10], "barras": ["data-chart-reveal", -11], "linea": ["data-chart-reveal", -11],
         "cronologia": ["click-snap-soft", -10, "paso"], "producto3d": ["whoosh-slow-soft", -9], "bento": ["pop-small-in", -12, "paso"], "precio": ["tone-ding-mid", -12], "cierre": ["sting-minimal-short", -9], "nombre": ["swipe-fast-soft", -12],
         "pegatina": ["pop-large-bubble", -9], "cuenta_atras": ["time-countdown", -12], "pregunta": ["pop-large-in", -9], "terminal": ["keyboard-typing-quick-medium", -11]}


def catalogo() -> dict:
    return lee(BANCO / "efectos.json")["sonidos"]


@lru_cache(maxsize=256)
def _banco(id_: str) -> np.ndarray:
    return medios.sonido(BANCO / f"{id_}.opus")


def ficha(nombre: str) -> dict:
    """{x: muestras en estéreo, pto: el segundo que tiene que caer en el momento justo, lufs}."""
    propios = getattr(extension(), "EFECTOS", {})
    if nombre in propios:
        x = propios[nombre]().astype(np.float32)
        return {"x": np.repeat(x[:, None], 2, 1), "pto": 0.0, "lufs": None}
    id_ = ALIAS.get(nombre, nombre)
    d = catalogo().get(id_)
    if not d:
        parecidos = [k for k in (*ALIAS, *catalogo()) if nombre.split("-")[0].split("_")[0] in k][:14]
        raise Fallo(f"No existe el sonido «{nombre}». {'Parecidos: ' + ', '.join(parecidos) if parecidos else 'Míralos con: ./vc sonidos'}")
    return {"x": _banco(id_), "pto": d["pto"], "lufs": d["lufs"]}
