"""La cámara virtual: zoom, empujes, temblor, mano alzada y seguir la cara. Todo sale en un solo `perspective`,
que interpola entre píxeles: con `crop` y `zoompan` la imagen va a saltos.

Se calcula fotograma a fotograma en numpy y se le pasa a ffmpeg como tramos rectos, tan juntos que no se notan.
"""
from __future__ import annotations

import numpy as np

from .comun import FPS, Fallo

CLAVES = {"zoom", "x", "y", "movimiento", "modo", "sigue", "puntos", "mano", "giro", "golpes", "altura_cara", "aire"}
MOVIMIENTOS = ("", "golpe", "suave", "temblor", "empuje", "latido")


def tramos(v: np.ndarray, tol: float) -> str:
    """Una lista de valores por fotograma como expresión de ffmpeg en `on`, con el menor número de rectas."""
    v = np.asarray(v, float)
    if np.ptp(v) <= tol:
        return f"{v.mean():.3f}"
    guarda = np.zeros(len(v), bool)
    guarda[[0, -1]] = True
    pila = [(0, len(v) - 1)]
    while pila:
        a, b = pila.pop()
        if b - a < 2:
            continue
        i = np.arange(a, b + 1)
        d = np.abs(v[a : b + 1] - (v[a] + (v[b] - v[a]) * (i - a) / (b - a)))
        k = int(d.argmax())
        if d[k] > tol:
            guarda[a + k] = True
            pila += [(a, a + k), (a + k, b)]
    ks = np.flatnonzero(guarda)

    def arbol(i: int, j: int) -> str:  # en árbol: ffmpeg no aguanta cien paréntesis seguidos
        if j - i == 1:
            a, b = ks[i], ks[j]
            m = (v[b] - v[a]) / (b - a)
            return f"{v[a]:.3f}{m:+.4f}*(on-{a})" if abs(m) > 5e-5 else f"{v[a]:.3f}"
        m = (i + j) // 2
        return f"if(lt(on,{ks[m]}),{arbol(i, m)},{arbol(m, j)})"

    return arbol(0, len(ks) - 1)


def _suaviza(x: np.ndarray, sigma: float) -> np.ndarray:
    """Media gaussiana con los bordes repetidos."""
    n = max(1, int(sigma * 3))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / max(sigma, 1e-3)) ** 2)
    return np.convolve(np.pad(x, n, mode="edge"), k / k.sum(), "valid")


def sigue(pista: list, t: np.ndarray, pegado: bool = False) -> np.ndarray | None:
    """(x, y, alto) de la cara principal en cada fotograma, entre 0 y 1, sin tirones. `pista`: [[t, x, y, alto], …] del clip; `t`: su segundo en cada fotograma.
    `pegado`: con todos sus movimientos, para lo que va pegado a la cara; si no, como la llevaría un cámara."""
    p = np.array([q for q in pista if q[0] >= t.min() - 0.4], float)
    if len(p) == 0:
        return None
    p = p[p[:, 0] <= t.max() + 0.4] if (p[:, 0] <= t.max() + 0.4).any() else p[:1]
    sale = np.stack([np.interp(t, p[:, 0], p[:, i]) for i in (1, 2, 3)], 1)
    if pegado:
        return np.stack([_suaviza(sale[:, i], FPS * (0.09 if i < 2 else 0.4)) for i in range(3)], 1)
    sale[:, 2] = np.median(sale[:, 2])
    for i in (0, 1):
        s = sale[:, i]
        if np.ptp(s) < 0.035:  # casi quieta: la cámara no se mueve
            sale[:, i] = np.median(s)
        else:
            sale[:, i] = _suaviza(s, FPS * 0.45)
    return sale


def con_techo(cara: np.ndarray, alto: int, pon: int) -> np.ndarray:
    return np.stack([cara[:, 0], (cara[:, 1] * alto + pon) / (alto + pon), cara[:, 2] * alto / (alto + pon)], 1)


def techo(enc: dict, ancho: int, alto: int, cara: np.ndarray | None) -> tuple[list[str], int, np.ndarray | None]:
    """Con `aire`, le pone más techo a la imagen: repite en espejo lo que hay por encima de la cabeza, estirado y borroso. Así cabe un título
    detrás de alguien que se grabó pegado al borde de arriba. Devuelve los filtros, el alto nuevo y la cara recolocada."""
    if not (pon := round(alto * min(0.35, max(0, enc.get("aire", 0))) / 2) * 2):
        return [], alto, cara
    libre = 0.3 if cara is None else float(np.min(cara[:, 1] - cara[:, 2] * 0.95))
    tira = max(8, round(alto * min(pon / alto, max(0.02, libre)) / 2) * 2)
    borra = max(2, alto / 90)
    if cara is not None:
        cara = con_techo(cara, alto, pon)
    return [f"split[te][ti];[ti]crop=iw:{tira}:0:0,vflip,scale=iw:{pon}:flags=bicubic,gblur=sigma={borra:.1f}[ta];[ta][te]vstack"], alto + pon, cara


def camino(enc: dict, nf: int, W: int, H: int, Ws: float, Hs: float, cara: np.ndarray | None) -> dict:
    """Centro, zoom y giro de la ventana en cada fotograma. Ws × Hs es el original ya escalado para cubrir."""
    if sobra := set(enc) - CLAVES:
        raise Fallo(f"encuadre: no conozco {', '.join(sorted(sobra))}. Hay: {', '.join(sorted(CLAVES))}")
    mov = enc.get("movimiento") or ""
    if mov not in MOVIMIENTOS:
        raise Fallo(f"No existe el movimiento «{mov}». Hay: {', '.join(x for x in MOVIMIENTOS if x)}")
    f = np.arange(nf, dtype=float)
    k = np.minimum(1, f / max(1, nf - 1))
    z = enc.get("zoom", 1)
    z0, z1 = z if isinstance(z, list) else (z, z)
    fx, fy = np.full(nf, float(enc.get("x", 0.5))), np.full(nf, float(enc.get("y", 0.5)))
    dx = dy = np.zeros(nf)
    if pts := enc.get("puntos"):  # [[segundo, zoom, x, y], …]
        p = np.array([[q[0], q[1], *(q[2:] or [0.5, 0.5])] for q in pts], float)
        t = f / FPS
        i = np.clip(np.searchsorted(p[:, 0], t, "right") - 1, 0, max(0, len(p) - 2))
        j = np.minimum(i + 1, len(p) - 1)
        q = np.clip((t - p[i, 0]) / np.maximum(1e-3, p[j, 0] - p[i, 0]), 0, 1)
        q = q * q * q * (q * (q * 6 - 15) + 10)
        zoom, fx, fy = (p[i, c] + (p[j, c] - p[i, c]) * q for c in (1, 2, 3))
    else:
        if mov == "golpe":  # entra de golpe en 5 fotogramas y se queda
            k = 1 - np.exp(-f / 1.6)
        elif mov == "suave":
            k = k * k * (3 - 2 * k)
        elif mov == "empuje":  # arranca deprisa y se va posando
            k = 1 - (1 - k) ** 3
        zoom = z0 + (z1 - z0) * k
    if mov == "temblor":
        zoom = np.maximum(zoom, 1.05)
        dx, dy = W * 0.018 * np.sin(f * 2.7) * np.exp(-f / 7), H * 0.012 * np.sin(f * 3.9) * np.exp(-f / 7)
    for g in enc.get("golpes", []) if mov != "latido" or enc.get("golpes") else np.arange(0, nf / FPS, 0.5):  # latidos: un empujón en cada segundo de la lista
        r = f - round(g * FPS)
        zoom = zoom * (1 + np.where(r >= 0, 0.055 * np.exp(-np.maximum(r, 0) / 4), 0))
    if mano := enc.get("mano", 0):
        zoom = np.maximum(zoom, 1 + 0.02 * mano)
    w, h = W / zoom, H / zoom
    if cara is not None:
        cx, cy = cara[:, 0] * Ws, cara[:, 1] * Hs + (0.5 - enc.get("altura_cara", 0.36)) * h
    else:
        cx, cy = (Ws - w) * fx + w / 2, (Hs - h) * fy + h / 2
    cx, cy = np.clip(cx, w / 2, Ws - w / 2) + dx, np.clip(cy, h / 2, Hs - h / 2) + dy
    g = enc.get("giro", 0)
    g0, g1 = g if isinstance(g, list) else (g, g)
    return {"cx": cx, "cy": cy, "z": zoom, "giro": np.radians(g0 + (g1 - g0) * k), "mano": mano}


def filtros(enc: dict, nf: int, W: int, H: int, ancho: int, alto: int, cara: np.ndarray | None = None) -> list[str]:
    """Del original a una ventana W × H que se mueve."""
    arriba, alto, cara = techo(enc, ancho, alto, cara)
    if arriba:
        return arriba + filtros({k: v for k, v in enc.items() if k != "aire"}, nf, W, H, ancho, alto, cara)
    esc = max(W / ancho, H / alto)
    Ws, Hs = ancho * esc, alto * esc
    c = camino(enc, nf, W, H, Ws, Hs, cara)
    w, h = W / c["z"], H / c["z"]
    # Solo se trabaja sobre lo que la ventana llega a pisar: se recorta del original antes de ampliarlo
    marg = (0 if np.ptp(c["z"]) < 1e-6 and np.ptp(c["cx"]) < 0.01 else 4) + 0.012 * W * c["mano"] + np.abs(np.sin(c["giro"])).max() * H

    def lado(centro, largo, total, minimo, px):  # → primer píxel del original, cuántos, y a cuántos se amplía
        a, b = max(0.0, (centro - largo / 2).min() - marg), min(total, (centro + largo / 2).max() + marg)
        if b - a < minimo:  # `perspective` no puede sacar una imagen mayor que la que entra
            a = min(max(0.0, (a + b - minimo) / 2), total - minimo)
            b = a + minimo
        p0 = int(a / esc // 2 * 2)
        n = min(px - p0, int(np.ceil((b / esc - p0) / 2) * 2))
        while round(n * esc / 2) * 2 < minimo and p0 >= 2:
            p0, n = p0 - 2, n + 2
        return p0, n, max(minimo, round(n * esc / 2) * 2)

    px, nx, Wb = lado(c["cx"], w, Ws, W, ancho)
    py, ny, Hb = lado(c["cy"], h, Hs, H, alto)
    x0, y0 = px * esc, py * esc
    escala = ([] if (nx, ny) == (ancho, alto) else [f"crop={nx}:{ny}:{px}:{py}"]) + [f"scale={Wb}:{Hb}:flags=lanczos"]
    quieta = np.ptp(c["cx"]) < 0.5 and np.ptp(c["cy"]) < 0.5 and np.ptp(c["z"]) < 1e-3 and not c["giro"].any() and not c["mano"]
    if quieta and abs(c["z"][0] - 1) < 1e-3:
        return [*escala, f"crop={W}:{H}:{min(Wb - W, max(0, round(c['cx'][0] - W / 2 - x0)))}:{min(Hb - H, max(0, round(c['cy'][0] - H / 2 - y0)))}"]
    cos, sen = np.cos(c["giro"]), np.sin(c["giro"])
    esquinas = []
    for u, v in ((0, 0), (Wb, 0), (0, Hb), (Wb, Hb)):
        a, b = (u / W - 0.5) * w, (v / H - 0.5) * h
        esquinas.append((c["cx"] - x0 + cos * a - sen * b, c["cy"] - y0 + sen * a + cos * b))
    tol = 0.12
    while True:
        ex = [(tramos(x, tol), tramos(y, tol)) for x, y in esquinas]
        if sum(len(a) + len(b) for a, b in ex) < 14_000:  # Windows no admite órdenes de más de 32 000 letras
            break
        tol *= 1.7
    if m := c["mano"]:
        tx, ty = f"+{W * 0.0042 * m:.3f}*(sin(on*0.071+1)+0.6*sin(on*0.163))", f"+{W * 0.0036 * m:.3f}*(sin(on*0.083)+0.6*sin(on*0.139+2))"
        ex = [(a + tx, b + ty) for a, b in ex]
    p = ":".join(f"x{i}='{a}':y{i}='{b}'" for i, (a, b) in enumerate(ex))
    return [*escala, f"perspective={p}:interpolation=linear:sense=source:eval=frame", f"crop={W}:{H}:0:0"]
