"""El color: looks propios hechos con matemáticas (nada bajado de nadie), con grano, halo y viñeta, y una corrección que iguala clips."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from . import medios
from .comun import Fallo, a_medias, acaba, corre, huella

VERSION = 5
_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])

# exp: luz · con: contraste · pie/hombro: cómo de suaves acaban negros y blancos · negro: cuánto se levanta · sat: color
# sombras/luces: tinte (a, b) en OKLab · verde/azul: hacia dónde se llevan esos tonos (grados) · mate: apaga lo muy vivo
LOOKS = {
    "natural": {},
    "vivo": {"con": 1.07, "sat": 1.12, "hombro": 0.12},
    "noche": {"exp": 1.14, "con": 1.04, "sat": 1.05, "hombro": 0.2, "ruido": True},
    "calido": {"con": 1.05, "sat": 1.06, "sombras": (0.004, 0.008), "luces": (0.004, 0.014)},
    "limpio": {"exp": 1.05, "con": 1.1, "sat": 1.05, "hombro": 0.1, "luces": (-0.001, -0.003)},
    "pelicula": {"con": 1.16, "sat": 0.96, "pie": 0.16, "hombro": 0.32, "negro": 0.022, "sombras": (-0.006, -0.010), "luces": (0.006, 0.016), "verde": -10, "mate": 0.25, "grano": 5, "halo": 0.28, "vineta": 0.25},
    "cine": {"exp": 0.97, "con": 1.22, "sat": 0.92, "pie": 0.12, "hombro": 0.3, "negro": 0.012, "sombras": (-0.014, -0.018), "luces": (0.010, 0.016), "verde": -16, "azul": -14, "mate": 0.35, "grano": 5, "halo": 0.32, "vineta": 0.4},
    "archivo": {"con": 0.96, "sat": 0.42, "pie": 0.3, "hombro": 0.4, "negro": 0.055, "sombras": (0.004, 0.018), "luces": (0.006, 0.034), "mate": 0.5, "grano": 11, "vineta": 0.55},
    "bn": {"con": 1.2, "sat": 0, "pie": 0.12, "hombro": 0.26, "negro": 0.015, "grano": 7, "vineta": 0.35},
    "bn_duro": {"con": 1.75, "sat": 0, "hombro": 0.12, "grano": 4},
    "editorial": {"exp": 1.04, "con": 1.02, "sat": 0.86, "pie": 0.2, "hombro": 0.3, "negro": 0.035, "sombras": (0.0, 0.006), "luces": (0.003, 0.010), "verde": -8, "mate": 0.3, "grano": 3},
    "frio": {"con": 1.12, "sat": 0.9, "sombras": (-0.008, -0.022), "luces": (-0.004, -0.006), "hombro": 0.2, "mate": 0.2, "vineta": 0.2},
    "neon": {"exp": 0.95, "con": 1.25, "sat": 1.18, "pie": 0.08, "hombro": 0.25, "sombras": (0.006, -0.030), "luces": (0.010, -0.004), "azul": 8, "halo": 0.4, "vineta": 0.35},
    "pop": {"exp": 1.06, "con": 1.12, "sat": 1.28, "hombro": 0.16, "luces": (0.002, 0.004)},
    "diario": {"exp": 1.03, "con": 1.0, "sat": 0.94, "pie": 0.26, "hombro": 0.34, "negro": 0.045, "sombras": (0.004, -0.006), "luces": (0.004, 0.018), "mate": 0.2, "grano": 6, "halo": 0.2},
}
EXTRAS = ("grano", "halo", "vineta")


def _aplica(rgb: np.ndarray, k: dict) -> np.ndarray:
    """rgb con gamma, (…, 3) entre 0 y 1."""
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4) * k.get("exp", 1)
    lab = np.cbrt(np.maximum(lin @ _M1.T, 0)) @ _M2.T
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    # Curva de película: recta en medio, con pie y hombro que nunca cortan de golpe
    con, pie, hom, gris = k.get("con", 1), k.get("pie", 0.05), k.get("hombro", 0.08), 0.56
    x = gris + (L - gris) * con
    if pie:
        u = pie * 0.55
        x = np.where(x < u, u * np.exp(np.minimum(0, (x - u) / u)), x)
    if hom:
        t = 1 - hom * 0.6
        x = np.where(x > t, t + (1 - t) * (1 - np.exp(-np.maximum(0, x - t) / (1 - t))) * 1.02, x)
    x = k.get("negro", 0) * 2 + x * (1 - k.get("negro", 0) * 2)
    c, h = np.hypot(a, b), np.arctan2(b, a)
    gr = np.degrees(h) % 360
    piel = np.exp(-(((gr - 55) / 22) ** 2)) * (c > 0.02)  # la piel no se toca: se nota enseguida
    for tono, ancho, centro in (("verde", 38, 135), ("azul", 40, 250)):
        if g := k.get(tono):
            h = h + np.radians(g) * np.exp(-(((gr - centro) / ancho) ** 2))
    s = k.get("sat", 1)
    s = s + (max(s, 0.9) - s) * piel * 0.55 if s else 0
    c2 = c * s
    if m := k.get("mate"):
        c2 = c2 / (1 + m * 2.2 * np.maximum(0, c2 - 0.10) / 0.2)
    a2, b2 = c2 * np.cos(h), c2 * np.sin(h)
    osc, cla = np.clip(1 - x / 0.6, 0, 1) ** 1.2, np.clip((x - 0.45) / 0.55, 0, 1) ** 1.2
    (sa, sb), (la, lb) = k.get("sombras", (0, 0)), k.get("luces", (0, 0))
    a2, b2 = a2 + sa * osc + la * cla, b2 + sb * osc + lb * cla
    lms = (np.stack([x, a2, b2], -1) @ np.linalg.inv(_M2).T) ** 3
    lin = np.clip(lms @ np.linalg.inv(_M1).T, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def lut(nombre: str, dir_: Path, n: int = 33) -> Path:
    s = dir_ / f"lut_{nombre}_{huella(VERSION, LOOKS[nombre])}.cube"
    if not s.exists():
        e = np.linspace(0, 1, n)
        b, g, r = np.meshgrid(e, e, e, indexing="ij")
        x = _aplica(np.stack([r, g, b], -1).reshape(-1, 3), LOOKS[nombre])
        tmp = a_medias(s)
        with open(tmp, "w", encoding="ascii") as f:
            f.write(f"LUT_3D_SIZE {n}\n")
            np.savetxt(f, x, "%.5f")
        acaba(tmp, s)
    return s


def resuelve(look) -> dict:
    """«pelicula» o {"lut": "pelicula", "fuerza": 0.7, "grano": 8} → todo lo que hace falta saber."""
    c = {"lut": look} if isinstance(look, str) else dict(look or {})
    n = c.setdefault("lut", "natural")
    if n not in LOOKS:
        raise Fallo(f"No existe el look «{n}». Hay: {', '.join(LOOKS)}")
    for x in EXTRAS:
        c.setdefault(x, LOOKS[n].get(x, 0))
    return c


@lru_cache(maxsize=512)
def _correccion(ruta: str, _h: str, de: float, a: float, parte: tuple | None) -> str:
    n, u = 5, parte or (0, 0, 1, 1)
    ritmo = "" if medios.es_foto(Path(ruta)) else f"fps={max(0.2, n / max(0.2, a - de)):.4f},"
    crudo = corre(["ffmpeg", "-v", "error", "-ss", f"{de:.3f}", "-t", f"{max(0.1, a - de):.3f}", "-i", ruta, "-vf", ",".join([f"{ritmo}crop=iw*{u[2] - u[0]:.4f}:ih*{u[3] - u[1]:.4f}:iw*{u[0]}:ih*{u[1]},scale=96:96", *medios.colores(Path(ruta)), "format=rgb24"]), "-frames:v", n, "-f", "rawvideo", "-"]).stdout
    x = np.frombuffer(crudo, np.uint8).reshape(-1, 3).astype(float) / 255
    if len(x) < 96 * 96:
        return ""
    y = x @ [0.2126, 0.7152, 0.0722]
    p1, p50, p99 = np.percentile(y, [1, 50, 99])
    if p99 - p1 < 0.12:  # plano liso o a oscuras a propósito
        return ""
    neg, bla = min(0.10, max(0, p1 - 0.02) * 0.7), max(0.78, 1 - max(0, 0.96 - p99) * 0.7)
    medio = np.clip((p50 - neg) / (bla - neg), 0.02, 0.98)
    gama = float(np.clip((np.log(medio) / np.log(0.42)) ** 0.5, 0.8, 1.28))
    gris = x[(np.ptp(x, 1) < 0.16) & (y > 0.2) & (y < 0.9)]  # el blanco se mide en lo que ya es casi gris
    g = np.ones(3)
    if len(gris) > 300:
        m = gris.mean(0)
        g = np.clip((m.mean() / m) ** 0.6, 0.93, 1.07)
    if abs(gama - 1) < 0.04 and neg < 0.01 and bla > 0.985 and np.abs(g - 1).max() < 0.012:
        return ""
    return f"colorlevels=rimin={neg:.3f}:gimin={neg:.3f}:bimin={neg:.3f}:rimax={bla:.3f}:gimax={bla:.3f}:bimax={bla:.3f},colorchannelmixer=rr={g[0]:.3f}:gg={g[1]:.3f}:bb={g[2]:.3f},{medios.a_video()},eq=gamma={gama:.3f}"


def correccion(ruta: Path, de: float, a: float, parte: list[float] | None = None) -> str:
    """Luz y blanco igualados con cabeza: la mitad del camino hacia lo normal, no todo."""
    from .comun import huella_archivo
    return _correccion(str(ruta), huella_archivo(ruta), round(de, 2), round(a, 2), tuple(parte) if parte else None)


def filtros(look, W: int, dir_: Path) -> str:
    """El look como cadena de ffmpeg. El grano no va aquí: se pone al final, encima de todo."""
    c = resuelve(look)
    k, pasos, rgb = LOOKS[c["lut"]], [], False
    if k.get("ruido"):
        pasos.append("hqdn3d=2:1.5:3:3")
    if set(k) - {"ruido", *EXTRAS}:
        f = c.get("fuerza", 1)
        nombre, rgb = lut(c["lut"], dir_).name, True  # ffmpeg corre dentro de `dir_`: en Windows los dos puntos de «C:» rompen el filtro
        pasos.append(f"format=gbrp,lut3d={nombre}:interp=tetrahedral" if f >= 1 else f"format=gbrp,split[s0][s1];[s1]lut3d={nombre}:interp=tetrahedral[s2];[s0][s2]blend=all_expr='A*{1 - f:.3f}+B*{f:.3f}'")
    if h := c["halo"]:  # las luces fuertes sangran en rojo, como en el celuloide
        pasos.append(f"format=gbrp,split[h0][h1];[h1]scale=iw/4:-2,lutrgb=r='clip((val-175)*3.2,0,255)':g='clip((val-190)*1.5,0,255)':b='clip((val-200)*0.9,0,255)',gblur=sigma={W / 110:.1f},scale={W}:-2[h2];"
                     f"[h2][h0]scale2ref=flags=bilinear[h2][h0];[h0][h2]blend=all_mode=screen:all_opacity={h:.2f}")
        rgb = True
    if rgb:
        pasos.append(medios.a_video())
    if c["lut"] in ("vivo", "limpio", "pop"):
        pasos.append("unsharp=5:5:0.35")
    if v := c["vineta"]:
        pasos.append(f"setsar=1,vignette=angle={v * 0.62:.3f}")  # con píxeles que no se dicen cuadrados pinta un óvalo negro en vez de una sombra suave
    return ",".join(pasos)
