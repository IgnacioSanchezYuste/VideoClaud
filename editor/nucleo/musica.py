"""Música original para cada vídeo, compuesta al momento en el género que pide el estilo.

El vídeo manda: se busca el tempo con el que más cortes caen en un pulso y se estira un poco (±6 %, no se nota) para que caigan
exactos. La forma sigue al montaje: entra con el gancho, crece en los momentos fuertes, respira antes del final y cierra con él.
Es original, así que no hay derechos de nadie. Con otra «semilla» sale otra canción del mismo género.
"""
from __future__ import annotations

import re
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import instrumentos as I
from .comun import SR, Fallo

F = np.float32
VERSION = 1
TROZO = 100.0  # segundos que se componen de una vez; un vídeo más largo lleva varios movimientos
ESCALAS = {"menor": (0, 2, 3, 5, 7, 8, 10), "armonica": (0, 2, 3, 5, 7, 8, 11), "dorica": (0, 2, 3, 5, 7, 9, 10), "frigia": (0, 1, 3, 5, 7, 8, 10), "mayor": (0, 2, 4, 5, 7, 9, 11),
           "lidia": (0, 2, 4, 6, 7, 9, 11), "mixolidia": (0, 2, 4, 5, 7, 9, 10), "penta_menor": (0, 3, 5, 7, 10), "penta_mayor": (0, 2, 4, 7, 9)}
CALIDAD = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11), "m9": (0, 3, 7, 10, 14), "M9": (0, 4, 7, 11, 14), "9": (0, 4, 7, 10, 14), "13": (0, 4, 10, 14, 21), "sus2": (0, 2, 7),
           "sus4": (0, 5, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "dim": (0, 3, 6), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14), "5": (0, 7)}
NOTAS = {"do": 0, "c": 0, "do#": 1, "c#": 1, "reb": 1, "db": 1, "re": 2, "d": 2, "re#": 3, "d#": 3, "mib": 3, "eb": 3, "mi": 4, "e": 4, "fa": 5, "f": 5, "fa#": 6, "f#": 6, "solb": 6, "gb": 6, "sol": 7, "g": 7, "sol#": 8, "g#": 8,
         "lab": 8, "ab": 8, "la": 9, "a": 9, "la#": 10, "a#": 10, "sib": 10, "bb": 10, "si": 11, "b": 11}
ENERGIA = {"suave": 0.35, "media": 0.65, "fuerte": 1.0}
FUERZA = {"X": 1.0, "x": 0.78, "o": 0.5, "-": 0.3}


# ---------------------------------------------------------------- que los cortes caigan a tiempo
def encaja(momentos: list, dura: float, bpms, margen: float = 0.06) -> tuple[float, list[tuple[float, float, float]]]:
    """(bpm, [(pulso, segundo, fuerza)…]). Prueba tempos y se queda con el que más momentos fuertes lleva a un pulso, mejor si abre compás."""
    ms = [(t, f) for t, f in momentos if 0.3 < t < dura - 0.25]
    mejor = None
    for bpm in bpms:
        p = bpm / 60
        T, B, P, D, Q = [0.0], [0.0], [0.0], [-1], [1.0]
        for t, f in ms:
            bs = np.arange(np.ceil(t * p * (1 - margen) * 2), np.floor(t * p * (1 + margen) * 2) + 1) / 2
            aT, aB, aP = np.array(T), np.array(B), np.array(P)
            dt = t - aT
            for b in bs:
                r = (b - aB) / np.maximum(dt * p, 1e-6) - 1
                s = np.where((dt > 0.18) & (np.abs(r) <= margen), aP - 0.12 * (r / margen) ** 2, -1e9)
                k = int(np.argmax(s))
                if s[k] > -1e8:
                    v = 1.0 if b % 4 == 0 else 0.86 if b % 2 == 0 else 0.7 if b % 1 == 0 else 0.3
                    T.append(t), B.append(float(b)), P.append(float(s[k]) + v * f), D.append(k), Q.append(f)
        k = int(np.argmax(P))
        nota = P[k] - 0.4 * abs(bpm - (bpms[0] + bpms[-1]) / 2) / max(1, bpms[-1] - bpms[0])
        if mejor is None or nota > mejor[0]:
            camino = []
            while k >= 0:
                camino.append((B[k], T[k], Q[k]))
                k = D[k]
            mejor = (nota, bpm, camino[::-1])
    return mejor[1], mejor[2]


def _acorde(texto: str) -> tuple[int, tuple]:
    n, c = re.fullmatch(r"(\d+)_?(.*)", texto).groups()
    return int(n), CALIDAD[c]


# ---------------------------------------------------------------- la mesa de mezclas
# nivel (dB respecto al total), reverberación de sala y de salón, eco, ecualización y cuánto se aparta con cada bombo
PISTAS = {
    "bombo": {"n": -7, "hp": 30}, "caja": {"n": -9, "hp": 110, "sala": 0.12}, "palma": {"n": -11, "hp": 260, "sala": 0.25}, "charles": {"n": -19, "hp": 500, "sala": 0.05}, "perc": {"n": -16, "hp": 90, "sala": 0.18}, "bajo": {"n": -9, "hp": 32, "lp": 7000, "agacha": 5},
    "acordes": {"n": -14, "hp": 150, "sala": 0.2, "salon": 0.1, "agacha": 3, "eq": ((300, -2.5, 1.2),)}, "colchon": {"n": -20, "hp": 190, "salon": 0.3, "agacha": 5}, "melodia": {"n": -12, "hp": 170, "salon": 0.22, "eco": 0.2}, "arpegio": {"n": -16, "hp": 180, "sala": 0.15, "salon": 0.12, "eco": 0.15, "agacha": 3},
    "cuerdas": {"n": -14, "hp": 60, "salon": 0.35, "eq": ((280, -2, 1.0),)}, "graves": {"n": -12, "hp": 34, "salon": 0.18}, "golpe": {"n": -8, "hp": 28, "salon": 0.4}, "efectos": {"n": -17, "hp": 150, "salon": 0.35}, "ambiente": {"n": -31, "hp": 200},
}
# Cómo suena, por tercios de octava, una mezcla acabada: se corrige hacia aquí sin pasarse
OCT = np.array([31, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000], float)
CURVA = np.array([-12, -6, -2, 0, 0, -1, -2, -3, -4, -5, -6, -6.5, -7, -7.5, -8, -8.5, -9, -9.5, -10, -10.5, -11, -12, -13, -14, -15.5, -17.5, -20, -26], float)


def _k(w: np.ndarray) -> np.ndarray:
    """Lo que oye el oído (ponderación K, en amplitud)."""
    return 1 / np.sqrt(1 + (60 / np.maximum(w, 1e-3)) ** 4) * (1 + 0.58 / (1 + (1700 / np.maximum(w, 1e-3)) ** 2))


def _nivel(x: np.ndarray, w_eq=None) -> float:
    """dB que suena cuando suena, sin contar los huecos."""
    if len(x) > 14 * SR:  # basta con el trozo más lleno
        b = SR
        r = (x[: len(x) // b * b].reshape(-1, b * 2) ** 2).mean(1)
        i = int(np.argmax(np.convolve(r, np.ones(12), "valid"))) * b
        x = x[i : i + 12 * SR]
    n = 1 << int(np.ceil(np.log2(len(x) + 1)))
    w = np.fft.rfftfreq(n, 1 / SR)
    g = _k(w) * (1 if w_eq is None else w_eq(w))
    y = np.fft.irfft(np.fft.rfft(x, n, axis=0) * g[:, None], n, axis=0)[: len(x)]
    b = SR // 20
    e = (y[: len(y) // b * b].reshape(-1, b * 2) ** 2).mean(1)
    if not len(e) or e.max() <= 0:
        return -90.0
    e = e[e > e.max() * 1e-3]
    return float(10 * np.log10(np.percentile(e, 85) + 1e-12))


def _eq(cfg: dict):
    def g(w):
        w = np.maximum(w, 1e-3)
        y = np.ones(len(w))
        if h := cfg.get("hp"):
            y /= np.sqrt(1 + (h / w) ** 6)
        if h := cfg.get("lp"):
            y /= np.sqrt(1 + (w / h) ** 4)
        for f, d, q in cfg.get("eq", ()):
            y *= 10 ** (d / 20 * np.exp(-((np.log2(w / f) * q) ** 2)))
        return y
    return g


def _sala(seg: float, n: int, semilla: int, brillo: float = 1.0) -> np.ndarray:
    """El eco de un sitio: reflejos sueltos y una cola que pierde antes los agudos."""
    z = np.random.default_rng(semilla)
    m = int(seg * 1.4 * SR)
    t = np.arange(m) / SR
    y = np.zeros((n, 2), F)
    for c in range(2):
        r = z.normal(size=m)
        cola = sum(I._filtra(r, a, b, 1) * np.exp(-6.9 * t / (seg * k)) for a, b, k in ((120, 500, 1.1), (500, 2500, 1.0), (2500, 6000, 0.6 * brillo), (6000, 12000, 0.33 * brillo)))
        cola *= np.minimum(1, t / 0.012)
        for _ in range(7):
            cola[int(z.uniform(0.006, 0.045) * SR)] += z.choice([-1, 1]) * z.uniform(4, 9)
        d = int((0.008 + 0.012 * min(1, seg / 2)) * SR)
        y[d : d + m, c] = cola[: max(0, min(m, n - d))]
    return y / np.sqrt((y**2).sum(0)).max()


class Obra:
    def __init__(self, genero: str, mu: dict, dura: float, momentos: list, con_voz: bool, semilla: int):
        self.g, self.mu, self.dura, self.con_voz = GENEROS[genero], mu, dura, con_voz
        self.rng = np.random.default_rng([semilla, zlib.crc32(genero.encode())])
        lo, hi = self.g["bpm"]
        fijo = mu.get("bpm")
        self.bpm, self.anclas = encaja(momentos, dura, [float(fijo)] if fijo else list(np.linspace(lo, hi, 9)), 0.03 if fijo else 0.06)
        self.B, self.T = np.array([a[0] for a in self.anclas]), np.array([a[1] for a in self.anclas])
        self.N = float(self.pulso(dura))
        self.n = int((dura + 5) * SR)
        self.pistas: dict[str, np.ndarray] = {}
        self.cfg = {k: {**v, **self.g.get("mezcla", {}).get(k, {})} for k, v in PISTAS.items()}
        self.bombos: list[float] = []
        self.calla: list[tuple[float, float]] = []
        self.vueltas: dict = {}
        t = mu.get("tono")
        if t:
            pal = str(t).lower().split()
            if pal[0] not in NOTAS:
                raise Fallo(f"No conozco el tono «{t}»: escribe por ejemplo «la menor» o «A»")
        self.tono = NOTAS[pal[0]] if t else int(self.rng.choice(self.g.get("tonos", range(12))))
        self.prog = [_acorde(x) for x in str(self.elige(self.g["progs"])).split()]
        self.cada = self.g.get("cada", 4)
        self.escala = ESCALAS[self.g.get("escala", "menor")]
        self.fin = self._final()
        self.secciones = self._secciones()

    # ---- tiempo
    def t(self, b):
        """Del pulso al segundo."""
        b = np.asarray(b, float)
        return np.where(b > self.B[-1], self.T[-1] + (b - self.B[-1]) * 60 / self.bpm, np.interp(b, self.B, self.T))

    def pulso(self, t):
        t = np.asarray(t, float)
        return np.where(t > self.T[-1], self.B[-1] + (t - self.T[-1]) * self.bpm / 60, np.interp(t, self.T, self.B))

    def elige(self, xs):
        return xs[int(self.rng.integers(len(xs)))]

    def _cerca(self, b: float, tol: float, minimo: float = 0.0) -> float:
        """El momento fuerte más cercano; si no hay, el compás."""
        c = [a[0] for a in self.anclas if a[2] >= 0.6 and abs(a[0] - b) <= tol and a[0] >= minimo and a[0] % 1 == 0]
        return min(c, key=lambda x: abs(x - b)) if c else max(minimo, round(b / 4) * 4.0)

    def _final(self) -> float:
        """El pulso del último acorde: con el cierre si lo hay, y si no, donde le dé tiempo a apagarse."""
        cola = self.g.get("cola", 1.8)
        c = [a[0] for a in self.anclas if a[2] >= 0.6 and 0.9 <= self.dura - a[1] <= 4 and a[0] % 1 == 0]
        if c:
            return c[-1]
        return max(1.0, float(np.floor(self.pulso(max(0.5, self.dura - cola)))))

    def _secciones(self) -> list[dict]:
        N, arco = self.fin, self.g.get("arco", "directo")
        pide = [(float(np.round(self.pulso(p["en"]) * 2) / 2), p) for p in self.mu.get("partes", [])]
        if pide:
            cortes = [] if pide[0][0] <= 0.5 else [[0.0, 0.65 if arco == "directo" else 0.4, 0]]
            for b, p in sorted(pide, key=lambda x: x[0]):
                que = p.get("pasa", "fuerte")
                if que == "calla":
                    self.calla.append((float(self.t(b)), float(self.t(b)) + p.get("dura", 0.6)))
                elif que == "sube":
                    cortes.append([b, 0.6, 1])
                elif que == "fin":
                    self.fin = N = b
                elif que in ENERGIA:
                    cortes.append([b, ENERGIA[que], 0])
                else:
                    raise Fallo(f"Música: «pasa» puede ser suave, media, fuerte, sube, calla o fin; no «{que}»")
        elif N < 20:
            cortes = [[0.0, 0.9 if arco == "directo" else 0.6, 0]]
        elif arco == "directo":
            a = self._cerca(min(14, 0.13 * N), 6, 4)
            cortes = [[0.0, 0.7, 0], [a, 1.0, 0]]
            if N >= 56:
                r = self._cerca(0.6 * N, 8, a + 12)
                s = self._cerca(r + 6, 3, r + 4)
                cortes += [[r, 0.4, 1], [s, 1.0, 0]]
        elif arco == "crece":
            f = [(0.0, 0.32), (0.16, 0.52), (0.36, 0.72), (0.54, 0.88)] if N >= 40 else [(0.0, 0.4), (0.4, 0.75)]
            cortes = [[0.0, f[0][1], 0]]
            for q, e in f[1:]:
                b = self._cerca(q * N, 7, cortes[-1][0] + 4)
                cortes.append([b, e, 0])
            if N >= 56:
                r = self._cerca(0.7 * N, 6, cortes[-1][0] + 4)
                cortes += [[r, 0.35, 1], [self._cerca(r + 6, 4, r + 4), 1.0, 0]]
        else:
            cortes = [[0.0, 0.62, 0]] + ([[self._cerca(0.25 * N, 6, 4), 0.85, 0]] if N >= 24 else [])
        cortes = [c for c in cortes if c[0] < N - 1] or [[0.0, 0.8, 0]]
        salen = []
        for i, (a, e, sube) in enumerate(cortes):
            b = cortes[i + 1][0] if i + 1 < len(cortes) else N
            if b > a:
                salen.append({"a": a, "b": b, "e": e, "sube": bool(sube), "luego": cortes[i + 1][1] if i + 1 < len(cortes) else 0.0, "antes": salen[-1]["e"] if salen else 0.0, "i": len(salen)})
        return salen

    def compases(self):
        for s in self.secciones:
            b, k = s["a"], 0
            while b < s["b"] - 1e-6:
                largo = min(4.0, s["b"] - b)
                yield {"b": b, "largo": largo, "n": k, "e": s["e"], "s": s, "ultimo": b + 4 >= s["b"] - 1e-6, "ac": self.acorde(b)}
                b += 4
                k += 1

    def seccion(self, b: float) -> dict:
        return next((s for s in reversed(self.secciones) if s["a"] <= b + 1e-6), self.secciones[0])

    # ---- armonía
    def acorde(self, b: float) -> int:
        return int((b - self.seccion(b)["a"]) // self.cada) % len(self.prog)

    def raiz(self, i: int, bajo: int = 33) -> int:
        """La fundamental del acorde, desde la nota `bajo` hacia arriba."""
        return bajo + (self.tono + self.prog[i][0] - bajo) % 12

    def notas(self, i: int, centro: int = 60, cuantas: int = 4, sin_raiz: bool = False) -> list[int]:
        """El acorde repartido alrededor de `centro`, moviéndose poco de uno a otro."""
        r, q = self.prog[i]
        pcs = [(self.tono + r + x) % 12 for x in q][-cuantas:] if not sin_raiz else [(self.tono + r + x) % 12 for x in q[1:]]
        ns = sorted(centro - 6 + (p - centro + 6) % 12 for p in dict.fromkeys(pcs))
        while len(ns) < cuantas:
            ns.append(ns[len(ns) - len(dict.fromkeys(pcs))] + 12)
        return ns

    def grado(self, g: int, base: int) -> int:
        """Nota de la escala: grado 0 = tónica por encima de `base`."""
        e = self.escala
        return base + (self.tono - base) % 12 + 12 * (g // len(e)) + e[g % len(e)]

    def frase(self, ritmos: list, base: int = 67, ambito: int = 8, salta: float = 0.25) -> list[tuple[float, float, int]]:
        """Una melodía para la vuelta entera de acordes: motivo, motivo que responde, motivo distinto y cierre."""
        z, vuelta = self.rng, self.cada * len(self.prog)
        r1, r2 = self.elige(ritmos), self.elige(ritmos)
        largo = 8.0 if vuelta >= 16 else 4.0
        contorno = [0]
        for _ in range(23):
            paso = int(z.choice([-2, -1, -1, 0, 1, 1, 2])) if z.random() > salta else int(z.choice([-4, -3, 3, 4]))
            contorno.append(int(np.clip(contorno[-1] + paso, -3, ambito - 2)))
        otro = [int(np.clip(c + z.integers(1, 4) - (i % 3), -2, ambito)) for i, c in enumerate(contorno[::-1])]
        sale, partes = [], int(np.ceil(vuelta / largo))
        for p in range(partes):
            ritmo, ct = (r2, otro) if partes > 2 and p % 4 == 2 else (r1, contorno)
            ini = p * largo
            pos = [x for x in ritmo if x < largo]
            for j, x in enumerate(pos):
                b = ini + x
                sig = ini + (pos[j + 1] if j + 1 < len(pos) else largo)
                i = int(b // self.cada) % len(self.prog)
                g = ct[j % len(ct)] + (1 if p % 4 == 1 and j >= len(pos) - 2 else 0)
                n = self.grado(g, base)
                fuerte = x % 2 == 0 or j == len(pos) - 1
                pcs = {(self.tono + self.prog[i][0] + q) % 12 for q in self.prog[i][1]}
                if fuerte or min(abs((n - q + 6) % 12 - 6) for q in pcs) == 1 and (x % 1 == 0 or sig - b >= 0.5):
                    n = min((n + d for d in range(-4, 5) if (n + d) % 12 in pcs), key=lambda m: abs(m - n))
                if p == partes - 1 and j == len(pos) - 1:
                    casa = {(self.tono + self.prog[i][0]) % 12, (self.tono + self.prog[i][0] + 7) % 12}
                    n = min((n + d for d in range(-6, 7) if (n + d) % 12 in casa), key=lambda m: abs(m - n))
                sale.append((b, min(sig - b, 3.0), int(n)))
        return sale

    # ---- tocar
    def _pista(self, nombre: str) -> np.ndarray:
        if nombre not in self.pistas:
            self.pistas[nombre] = np.zeros((self.n, 2), F)
        return self.pistas[nombre]

    def _pon(self, pista: str, x: np.ndarray, t: float, pan: float = 0.0) -> None:
        y = self._pista(pista)
        i = int(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        x = x[: max(0, self.n - i)]
        if pan:
            x = x * np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)], F)
        y[i : i + len(x)] += x

    def _vuelta(self, k) -> int:
        self.vueltas[k] = self.vueltas.get(k, -1) + 1
        return self.vueltas[k]

    def toca(self, pista: str, instr: str, midi: float, b: float, db: float, vel: float = 0.8, pan: float = 0.0, humano: float = 0.006, final: bool = False, **mas) -> None:
        if not final and b >= self.fin - 1e-6 or b < 0:
            return
        t = float(self.t(b))
        seg = float(self.t(b + db)) - t if final else float(self.t(min(b + db, self.fin))) - t
        v = float(np.clip(vel + (0 if final else self.rng.normal(0, 0.045)), 0.12, 1))
        x = I.nota(instr, midi, seg, v, self._vuelta((instr, midi)), **mas)
        self._pon(pista, x, t + (float(np.clip(self.rng.normal(0, humano), -0.015, 0.015)) if humano and b > 0 else 0), pan)

    def golpe(self, pista: str, nombre: str, b: float, vel: float = 0.8, pan: float = 0.0, tono: float = 0.0, humano: float = 0.003, final: bool = False) -> None:
        if not final and b >= self.fin - 1e-6 or b < 0:
            return
        t = float(self.t(b))
        if pista == "bombo":
            self.bombos.append(t)
        self._pon(pista, I.golpe(nombre, float(np.clip(vel + self.rng.normal(0, 0.03), 0.1, 1)), self._vuelta(nombre), tono), t + (float(np.clip(self.rng.normal(0, humano), -0.008, 0.008)) if humano and b > 0 else 0), pan)

    def patron(self, pista: str, nombre: str, texto: str, c: dict, vel: float = 0.8, swing: float = 0.5, pan: float = 0.0, prob: float = 1.0, tono: float = 0.0) -> None:
        """Dieciséis casillas por compás: X fuerte, x normal, o flojo, - fantasma, . nada."""
        for i, q in enumerate(texto):
            b = i / 4 + ((swing - 0.5) * 0.5 if i % 2 else 0)
            if q in FUERZA and b < c["largo"] - 1e-6 and (prob >= 1 or self.rng.random() < prob):
                self.golpe(pista, nombre, c["b"] + b, vel * FUERZA[q], pan, tono)

    def canta(self, pista: str, instr: str, frase: list, desde: float = 0.0, hasta: float = 9.0, vel: float = 0.8, octava: int = 0, pan: float = 0.0, cada: int = 1, **mas) -> None:
        """Repite la frase en las secciones cuya energía está entre `desde` y `hasta`."""
        vuelta = self.cada * len(self.prog)
        for s in self.secciones:
            if not desde <= s["e"] < hasta:
                continue
            for v in range(int(np.ceil((s["b"] - s["a"]) / vuelta))):
                for j, (b, d, n) in enumerate(frase):
                    x = s["a"] + v * vuelta + b
                    if x < s["b"] - 1e-6 and j % cada == 0:
                        self.toca(pista, instr, n + 12 * octava, x, min(d, s["b"] - x), vel * (1 if b % 1 == 0 else 0.86), pan, **mas)

    def sostiene(self, pista: str, instr: str, c: dict, notas: list[int], vel: float = 0.7, pan: float = 0.0, **mas) -> None:
        """Un acorde largo que dura lo que el acorde (solo se toca cuando empieza)."""
        if (c["b"] - c["s"]["a"]) % self.cada < 1e-6:
            d = min(self.cada, c["s"]["b"] - c["b"])
            for j, n in enumerate(notas):
                self.toca(pista, instr, n, c["b"], d, vel, pan if not isinstance(pan, tuple) else np.interp(j, [0, max(1, len(notas) - 1)], pan), 0.0, **mas)

    def sube(self, b: float, pulsos: float, vel: float = 0.7, plato: bool = True) -> None:
        """Lo que lleva hasta un momento fuerte: ruido que se abre y un plato al revés."""
        a = max(0.0, b - pulsos)
        seg = float(self.t(b) - self.t(a))
        if seg > 0.4 and b <= self.fin:
            x = I.subida(round(min(seg, 6), 1))
            self._pon("efectos", x * F(vel), float(self.t(b)) - len(x) / SR)
            if plato and seg > 1.2:
                y = I._golpe("plato_sube_corto" if seg < 3 else "plato_sube", 0, 0.0)
                k = int(np.argmax(np.convolve(np.abs(y).max(1), np.ones(2400) / 2400, "same")))
                self._pon("efectos", y * F(vel * 0.9), float(self.t(b)) - k / SR)

    # ---- mezcla
    def acaba(self) -> np.ndarray:
        n = 1 << int(np.ceil(np.log2(self.n + 2 * SR)))
        w = np.fft.rfftfreq(n, 1 / SR)
        seco = np.zeros((n // 2 + 1, 2), np.complex64)
        envia = {"sala": np.zeros_like(seco), "salon": np.zeros_like(seco), "eco": np.zeros_like(seco)}
        t = np.arange(self.n) / SR
        puerta = np.ones(self.n, F)
        for a, b in self.calla:
            puerta *= 1 - (np.clip((t - a) / 0.012, 0, 1) * np.clip((b - t) / 0.004, 0, 1)).astype(F)
        bomba = np.zeros(self.n, F)
        k = int(0.32 * SR)
        curva = (np.minimum(1, np.arange(k) / (0.004 * SR)) * np.exp(-((np.arange(k) / (0.13 * SR)) ** 1.6))).astype(F)
        for b in self.bombos:
            i = int(b * SR)
            y = curva[: max(0, self.n - i)]
            bomba[i : i + len(y)] = np.maximum(bomba[i : i + len(y)], y)

        def una(kv):
            nombre, x = kv
            c = self.cfg[nombre]
            if c.get("agacha") and self.bombos:
                x = x * (1 - bomba * (1 - 10 ** (-c["agacha"] / 20)))[:, None]
            if self.calla:
                x = x * puerta[:, None]
            eq = _eq(c)
            bajo = {"melodia": 5, "arpegio": 1.5}.get(nombre, 0) if self.con_voz else 0  # si alguien habla, la melodía no compite
            g = 10 ** ((c["n"] - bajo - 14 - _nivel(x, eq)) / 20)
            if c.get("satura"):
                s = c["satura"] / (np.percentile(np.abs(x[np.abs(x).max(1) > 1e-4]), 95) + 1e-9)
                x = np.tanh(x * s) / s
            return c, np.fft.rfft(x, n, axis=0).astype(np.complex64) * (eq(w) * g)[:, None].astype(F)

        with ThreadPoolExecutor(3) as ex:
            for c, X in ex.map(una, [(k, x) for k, x in self.pistas.items() if np.abs(x).max() > 1e-5]):
                seco += X
                for e in envia:
                    if c.get(e):
                        envia[e] += X * F(c[e])
        self.pistas = {}
        g = self.g
        for e, seg, s in (("sala", 0.7, 31), ("salon", g.get("salon", 2.3), 47)):
            if envia[e].any():
                seco += envia[e] * np.fft.rfft(_sala(seg, n, s), axis=0).astype(np.complex64) * F(3.2)
        if envia["eco"].any():
            d = 60 / self.bpm * g.get("eco", 0.75)
            for j in range(1, 6):
                q = (0.5**j * np.exp(-2j * np.pi * w * d * j) / np.sqrt(1 + (w / (4200 / j**0.5)) ** 2) / np.sqrt(1 + (250 / np.maximum(w, 1)) ** 4)).astype(np.complex64)
                seco += envia["eco"][:, ::(-1 if j % 2 else 1)] * q[:, None] * F(1.2)
        # masterización: hacia el equilibrio de una mezcla acabada, con medida
        p = (np.abs(seco) ** 2).sum(1)
        lim = np.searchsorted(w, np.append(OCT / 2 ** (1 / 6), OCT[-1] * 2 ** (1 / 6)))
        hay = 10 * np.log10(np.array([p[a:b].sum() for a, b in zip(lim, lim[1:])]) + 1e-12)
        meta = CURVA + np.interp(np.log2(OCT), np.log2([31, 150, 1000, 5000, 16000]), g.get("tinte", (0, 0, 0, 0, 0)))
        zona = (OCT > 90) & (OCT < 9000)
        falta = meta - hay - np.median((meta - hay)[zona])
        falta = np.clip(falta * 0.65, -5, np.where(OCT < 70, 1.0, np.where(OCT > 9000, 3.0, 3.5)))
        falta = np.convolve(np.pad(falta, 1, "edge"), [0.25, 0.5, 0.25], "valid")
        seco *= (10 ** (np.interp(np.log2(np.maximum(w, 1)), np.log2(OCT), falta) / 20) / np.sqrt(1 + (26 / np.maximum(w, 1e-3)) ** 8) / np.sqrt(1 + (w / g.get("techo", 18500)) ** 8))[:, None].astype(F)
        y = np.fft.irfft(seco, n, axis=0)[: int(self.dura * SR)].astype(F)
        y *= F(10 ** ((-15 - _nivel(y)) / 20))
        return limita(np.tanh(y * 1.15) / F(1.05))


def limita(x: np.ndarray, tope: float = 0.86) -> np.ndarray:
    """Limitador que ve venir los picos: sin distorsión."""
    b = SR // 1000
    k = -(-len(x) // b)
    m = np.pad(np.abs(x).max(1), (0, k * b - len(x))).reshape(k, b).max(1)
    g = np.minimum(1, tope / np.maximum(m, 1e-6))
    g = np.min(np.stack([np.roll(np.pad(g, 8, "edge"), i) for i in range(-5, 6)]), 0)[8:-8]
    g = np.minimum(np.convolve(np.pad(g, 4, "edge"), np.ones(9) / 9, "valid"), g + 0.02)
    s = np.ones(k)
    v = 1.0
    for i in range(k):  # baja al momento, sube despacio
        v = min(g[i], v + (1 - v) * 0.012)
        s[i] = v
    return x * np.interp(np.arange(len(x)) / b, np.arange(k) + 0.5, s)[:, None].astype(F)


from .generos import GENEROS  # noqa: E402  (los géneros usan la clase Obra)


def compon(mu: dict, dura: float, momentos: list, con_voz: bool = False) -> np.ndarray:
    genero = mu.get("genero", "piano")
    if genero not in GENEROS:
        raise Fallo(f"No conozco la música «{genero}». Hay: {', '.join(GENEROS)}")
    semilla = int(mu.get("semilla", 1))
    if dura <= TROZO * 1.35:
        return _uno(genero, mu, dura, momentos, con_voz, semilla)
    # Vídeo largo: varios movimientos, cada uno arranca en un momento fuerte
    cortes = [0.0]
    while dura - cortes[-1] > TROZO * 1.35:
        ideal = cortes[-1] + TROZO * 0.85
        cerca = [t for t, f in momentos if f >= 0.6 and abs(t - ideal) < TROZO * 0.2]
        cortes.append(min(cerca, key=lambda t: abs(t - ideal)) if cerca else ideal)
    cortes.append(dura)
    y = np.zeros((int(dura * SR), 2), F)
    for i, (a, b) in enumerate(zip(cortes, cortes[1:])):
        partes = [{**p, "en": p["en"] - a} for p in mu.get("partes", []) if a <= p["en"] < b]
        x = _uno(genero, {**mu, "partes": partes}, b - a, [[t - a, f] for t, f in momentos if a <= t < b], con_voz, semilla + i * 101)
        j = int(a * SR)
        y[j : j + len(x)] += x[: len(y) - j]
    return y


def ritmo(ruta) -> dict:
    """{bpm, primero}: el tempo de una canción tuya y el segundo del primer golpe, para cortar al ritmo."""
    from . import medios
    from .comun import escribe, huella, huella_archivo, lee, sitio
    f = sitio().trabajo / "musica" / f"ritmo_{huella(1, huella_archivo(ruta))}.json"
    if d := lee(f):
        return d
    x = medios.sonido(ruta, 0, 90, sr=22050, canales=1)[:, 0]
    n, h = 1024, 256
    if len(x) < n * 8:
        raise Fallo(f"{ruta.name} es demasiado corto para sacarle el ritmo")
    t = np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n).astype(F)
    m = np.log1p(200 * np.abs(np.fft.rfft(t, axis=1)))
    w = np.fft.rfftfreq(n, 1 / 22050)
    b = np.stack([m[:, (w >= lo) & (w < hi)].mean(1) for lo, hi in ((30, 160), (160, 800), (800, 3000), (3000, 10000))], 1)
    d = np.maximum(0, np.diff(b, axis=0)).sum(1)
    d = np.maximum(0, d - np.convolve(d, np.ones(43) / 43, "same"))
    fps = 22050 / h
    mejor = None
    pos = np.arange(len(d))
    for bpm in np.arange(70, 180, 0.25):
        p = fps * 60 / bpm
        fase = np.exp(2j * np.pi * pos / p)
        r = abs((d * fase).sum()) + 0.5 * abs((d * fase**2).sum()) + 0.25 * abs((d * fase**4).sum())
        r *= np.exp(-0.5 * (np.log2(bpm / 118) / 0.55) ** 2)  # entre el doble y la mitad, el que se sigue con el pie
        if mejor is None or r > mejor[0]:
            mejor = (r, bpm, p)
    _, bpm, p = mejor
    peine = [d[np.minimum(len(d) - 1, np.round(np.arange(k, len(d), p)).astype(int))].sum() for k in np.arange(0, p, 0.5)]
    s = {"bpm": round(float(bpm), 2), "primero": round(float(np.argmax(peine) * 0.5 + 1) / fps + n / 2 / 22050, 3)}
    escribe(f, s)
    return s


def _uno(genero: str, mu: dict, dura: float, momentos: list, con_voz: bool, semilla: int) -> np.ndarray:
    g = GENEROS[genero]
    with ThreadPoolExecutor(4) as ex:  # las muestras se descomprimen a la vez
        list(ex.map(lambda n: I._muestras(n), [n for n in g.get("usa", ()) if n in I.indice()]))
    o = Obra(genero, mu, dura, momentos, con_voz, semilla)
    g["toca"](o)
    return o.acaba()
