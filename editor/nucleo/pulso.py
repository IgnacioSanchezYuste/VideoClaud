"""El pulso: quita el temblor de un clip grabado a mano.

Mide cuánto se mueve la imagen entera de un fotograma al siguiente, separa lo que tiembla de lo que quería hacer quien grababa y deja solo
lo segundo. Para que no asomen los bordes hay que acercar un poco: nunca más de TOPE. Antes se queda algo de temblor que recortar de más.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import medios
from .camara import tramos
from .comun import corre, escribe, huella, huella_archivo, lee, sitio

VERSION, TOPE, LARGO, LADO, SUAVE = 1, 1.1, 384, 64, 0.9
MOLESTA = 2.2  # píxeles que cambia de rumbo la imagen en cada fotograma, en un vídeo de 1080 de ancho: a partir de aquí se nota
CALMA = (0.8, 0.6, 0.45, 0.33, 0.25, 0.18, 0.12, 0.08)  # segundos en los que se reparte el movimiento: de muy quieta a casi como estaba


def _saltos(x: np.ndarray) -> np.ndarray:
    """(dx, dy, giro) de cada fotograma respecto al anterior, en píxeles y radianes. `x`: (n, alto, ancho) en gris."""
    n, h, w = x.shape
    ys, xs = (np.unique(np.linspace(0, t - LADO, max(2, round((t - LADO) / 38) + 1)).round().astype(int)) for t in (h, w))
    cx, cy = (c.ravel() + LADO / 2 - m / 2 for c, m in zip(np.meshgrid(xs, ys), (w, h)))
    v = np.hanning(LADO + 2)[1:-1]
    fy, fx = np.fft.fftfreq(LADO)[:, None], np.fft.rfftfreq(LADO)[None]
    filtro = np.exp(-2 * (np.pi * SUAVE) ** 2 * (fy ** 2 + fx ** 2)).astype(np.float32)
    lleno = np.fft.irfft2(filtro, (LADO, LADO)).max()

    def letras(a: np.ndarray) -> np.ndarray:
        b = np.stack([a[:, y:y + LADO, q:q + LADO] for y in ys for q in xs], 1).astype(np.float32)
        return np.fft.rfft2((b - b.mean((2, 3), keepdims=True)) * np.outer(v, v).astype(np.float32))

    sale, antes = np.zeros((n, 3)), letras(x[:1])
    for a in range(1, n, 40):
        f = letras(x[a:a + 40])
        r = f * np.conj(np.concatenate([antes, f[:-1]]))
        antes = f[-1:]
        r = np.fft.irfft2(r / (np.abs(r) + 1e-3 * np.abs(r).max((2, 3), keepdims=True) + 1e-6) * filtro, (LADO, LADO))
        m, B = r.shape[:2]
        plano = r.reshape(m * B, -1)
        k = plano.argmax(1)
        ky, kx, i = k // LADO, k % LADO, np.arange(m * B)
        q = np.clip(plano[i, k] / lleno, 0, 1).reshape(m, B)
        cubo = r.reshape(m * B, LADO, LADO)

        def fino(antes_: np.ndarray, en: np.ndarray, luego: np.ndarray) -> np.ndarray:  # el pico es una campana: tres puntos dicen dónde está la cima
            la, le, lo = (np.log(np.maximum(z, 1e-6)) for z in (antes_, en, luego))
            return np.clip((la - lo) / np.minimum(2 * (la - 2 * le + lo), -1e-6), -0.6, 0.6)

        en = cubo[i, ky, kx]
        dx = (kx + fino(cubo[i, ky, kx - 1], en, cubo[i, ky, (kx + 1) % LADO]) + LADO / 2) % LADO - LADO / 2
        dy = (ky + fino(cubo[i, ky - 1, kx], en, cubo[i, (ky + 1) % LADO, kx]) + LADO / 2) % LADO - LADO / 2
        dx, dy = dx.reshape(m, B), dy.reshape(m, B)
        # Cada trozo dice lo suyo; se quedan los que están de acuerdo. Los que van por libre son gente o cosas que se mueven
        A = np.stack([np.stack([np.ones(B), np.zeros(B), -cy, cx], 1), np.stack([np.zeros(B), np.ones(B), cx, cy], 1)], 1)  # (B, 2, 4)
        d = np.stack([dx, dy], 2)
        orden = np.argsort(-q, 1)[:, :max(4, B * 2 // 3)]
        s = np.concatenate([np.median(np.take_along_axis(d, orden[..., None], 1), 1), np.zeros((m, 2))], 1)
        fuera = 1.5
        for _ in range(7):
            e = np.linalg.norm(d - np.einsum("bij,mj->mbi", A, s), axis=2)
            p = q ** 2 / (1 + (e / fuera) ** 2) ** 2
            N = np.einsum("mb,bij,bik->mjk", p, A, A) + np.diag([1e-6, 1e-6, 1e-2, 1e-2])
            s = np.linalg.solve(N, np.einsum("mb,bij,mbi->mj", p, A, d)[..., None])[..., 0]
            fuera = np.maximum(0.25, 1.5 * np.median(e, 1, keepdims=True))
        firme = (p.sum(1) > 0.12 * (q ** 2).sum(1)) & ((q > 0.12).sum(1) >= 3)
        sale[a:a + m] = np.where(firme[:, None], s[:, :3], 0)
    return sale


def _calma(x: np.ndarray, sigma: float) -> np.ndarray:
    """Media suave que respeta los barridos: al llegar a un extremo sigue con la misma marcha."""
    n = max(1, int(sigma * 3))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / max(sigma, 1e-3)) ** 2)
    return np.convolve(np.pad(x, n, mode="reflect", reflect_type="odd") if len(x) > 1 else np.pad(x, n, mode="edge"), k / k.sum(), "valid")


def _lee(ruta: Path, de: float, dura: float) -> np.ndarray:
    """Los fotogramas de un trozo, pequeños y en gris: (n, alto, ancho)."""
    m = medios.datos(ruta)
    esc = LARGO / max(m["ancho"], m["alto"])
    w, h = (max(LADO, round(m[k] * esc / 2) * 2) for k in ("ancho", "alto"))
    x = corre(["ffmpeg", "-v", "error", "-ss", f"{de:.4f}", "-t", f"{dura:.4f}", "-i", ruta, "-an", "-vf", f"scale={w}:{h}:flags=area,format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"]).stdout
    return np.frombuffer(x, np.uint8).reshape(-1, h, w)


def temblor(ruta: Path) -> float:
    """Cuánto tiembla un clip, mirando un par de ratos. Un barrido hecho a propósito no cuenta."""
    d, sale = medios.datos(ruta)["dura"], []
    for de in (d * 0.2, d * 0.6) if d > 6 else (d * 0.15,):
        x = _lee(ruta, de, min(1.6, d * 0.7))
        if len(x) > 8:
            s = _saltos(x)[1:, :2] / x.shape[2] * 1080 * medios.datos(ruta)["fps"] / 30
            sale.append(float(np.median(np.abs(np.diff(s, axis=0)).sum(1))))
    return round(max(sale, default=0.0), 2)


def camino(ruta: Path, de: float, dura: float) -> dict:
    """Cuánto hay que mover cada fotograma del trozo para que no tiemble: {"z": acercamiento, "x", "y": en anchos, "giro"}. Se guarda."""
    s = sitio().trabajo / "pulso" / f"{ruta.stem}_{huella(VERSION, huella_archivo(ruta), round(de, 4), round(dura, 4))}.json"
    if d := lee(s):
        return d
    m, x = medios.datos(ruta), _lee(ruta, de, dura)
    h, w = x.shape[1:]
    p = np.cumsum(_saltos(x), 0) / [w, w, 1] if len(x) > 1 else np.zeros((max(1, len(x)), 3))
    alto = h / w

    def pide(c: np.ndarray) -> np.ndarray:  # el acercamiento justo para que no asome ningún borde
        a, b = np.abs(np.cos(c[:, 2])), np.abs(np.sin(c[:, 2]))
        return np.maximum((a + b * alto) / np.maximum(1 - 2 * np.abs(c[:, 0]), 0.2), (a + b / alto) / np.maximum(1 - 2 * np.abs(c[:, 1]) / alto, 0.2))

    for seg in CALMA:
        c = p - np.stack([_calma(p[:, i], seg * max(12, m["fps"])) for i in range(3)], 1)
        if pide(c).max() <= TOPE:
            break
    z = min(TOPE, float(pide(c).max()))
    for _ in range(12):  # donde ni así cabe, se corrige menos
        c *= np.where(pide(c) > z + 1e-6, 0.85, 1)[:, None]
    d = {"z": round(z, 4), "x": c[:, 0].round(6).tolist(), "y": c[:, 1].round(6).tolist(), "giro": c[:, 2].round(6).tolist(), "fps": m["fps"], "de": de}
    escribe(s, d)
    return d


def filtro(ruta: Path, c: dict) -> list[str]:
    """El paso de ffmpeg que lo quita. Va lo primero: cada fotograma lleva su corrección."""
    m = medios.datos(ruta)
    W, H = m["ancho"], m["alto"]
    x, y, g = (np.array(c[k]) for k in ("x", "y", "giro"))
    if np.abs(x).max() * W < 0.4 and np.abs(y).max() * W < 0.4 and np.abs(g).max() * W < 0.4:
        return []
    cos, sen, trozos = np.cos(g), np.sin(g), []
    for i, (u, v) in enumerate(((0, 0), (W, 0), (0, H), (W, H))):
        a, b = (u - W / 2) / c["z"], (v - H / 2) / c["z"]
        ex, ey = W / 2 + x * W + cos * a - sen * b, H / 2 + y * W + sen * a + cos * b
        trozos.append(f"x{i}='{tramos(ex, 0.06, 1)}':y{i}='{tramos(ey, 0.06, 1)}'")
    return [f"perspective={':'.join(trozos)}:interpolation={'linear' if min(W, H) > 1500 else 'cubic'}:sense=source:eval=frame"]


def caras(c: dict, pista: list, alto: float) -> list:
    """Dónde queda la cara cuando la imagen ya no tiembla. `pista`: [[segundo, x, y, tamaño], …] del clip; `alto`: lo que mide de alto por cada ancho."""
    if not pista:
        return pista
    p = np.array(pista, float)
    x, y = (np.interp((p[:, 0] - c["de"]) * c["fps"], np.arange(len(c[q])), c[q]) for q in ("x", "y"))
    return np.stack([p[:, 0], (p[:, 1] - 0.5 - x) * c["z"] + 0.5, (p[:, 2] - 0.5 - y / alto) * c["z"] + 0.5, p[:, 3] * c["z"]], 1).tolist()
