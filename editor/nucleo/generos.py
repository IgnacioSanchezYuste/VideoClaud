"""Los géneros de la música: armonía, ritmo e instrumentos de cada uno. Los toca `musica.Obra`.

En los patrones cada casilla es una semicorchea: X fuerte, x normal, o flojo, - casi nada, . silencio.
Cada capa entra según la energía (`e`, de 0 a 1) de la sección. El volumen de cada pista lo pone la mezcla (`musica.PISTAS`).
"""
from __future__ import annotations

from .instrumentos import vinilo


def _entrada(o, *golpes, vel: float = 0.8) -> None:
    for pista, g in golpes:
        o.golpe(pista, g, 0.0, vel)


def _acentos(o, hazlo) -> None:
    """Momentos fuertes del vídeo que no coinciden con un cambio de sección: también se subrayan."""
    inicios = {s["a"] for s in o.secciones}
    for b, _, f in o.anclas[1:]:
        if f >= 0.6 and b not in inicios and b < o.fin - 0.5:
            hazlo(b, f)


def _subidas(o, vel: float = 0.6, pulsos: float = 4, minimo: float = 0.12) -> None:
    for s in o.secciones:
        if s["luego"] - s["e"] > minimo:
            o.sube(s["b"], min(pulsos, s["b"] - s["a"]), vel)


def _relleno(o, c: dict, pista: str, golpes: list[str], vel: float = 0.7) -> None:
    """Redoble corto en el último compás antes de que la cosa suba."""
    if c["ultimo"] and c["s"]["luego"] >= c["e"] and c["s"]["luego"] > 0.5 and c["largo"] >= 2:
        fin = c["b"] + c["largo"]
        n = 8 if o.rng.random() < 0.6 else 4
        for i in range(n):
            o.golpe(pista, golpes[min(len(golpes) - 1, i * len(golpes) // n)], fin - (n - i) * 0.25, vel * (0.45 + 0.55 * i / n))


def _ultimo(o, capas: list, golpes=(), db: float = 5.0) -> None:
    """El acorde final, que se queda sonando. capas: (pista, instrumento, notas, fuerza, extras)."""
    for pista, instr, ns, vel, mas in capas:
        for n in ns:
            o.toca(pista, instr, n, o.fin, db, vel, final=True, humano=0, **mas)
    for pista, g, vel in golpes:
        o.golpe(pista, g, o.fin, vel, humano=0, final=True)


# ------------------------------------------------------------------------------------------ hablando a cámara
def trap(o) -> None:
    z = o.rng
    lead, base = o.elige([("campana", 72), ("arpa", 67), ("piano", 67), ("violines_pizz", 67), ("kalimba", 67), ("vibrafono", 67)])
    ritmos = [[0, .75, 1.5, 2.5, 3, 4, 4.75, 5.5, 6.5, 7], [0, 1, 1.5, 2, 3, 3.5, 4, 5, 5.5, 6.5], [0, .5, 1.5, 2, 3.5, 4, 4.5, 5.5, 6, 7.5], [0, 1.5, 3, 4, 5.5, 7], [0, .5, 1, 2.5, 3, 4, 4.5, 5, 6.5]]
    tema = o.frase(ritmos, base, 8)
    o.canta("melodia", lead, tema, vel=.85, cada=1)
    if lead not in ("piano",):
        o.canta("melodia", "piano_suave", tema, .9, 9, .4, -1)
    bajo = o.elige(["X.....x...X.....", "X..x......x..x..", "X.........x.x...", "X..X..x...X.....", "X.....x.x....x.."])
    bajo2 = o.elige(["X.....x...X..x.x", "X..x..x...x..X..", "X.......X.x.x..."])
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 29)
        o.sostiene("colchon", "coro", c, o.notas(c["ac"], 57, 3), .55, vocal="o", ataque=.3)
        if e >= .9:
            o.sostiene("cuerdas", "violines_tremolo", c, [o.notas(c["ac"], 74, 3)[-1]], .5, ataque=.4)
        if e < .55:
            if c["n"] % 2 == 0:
                o.golpe("perc", "aro", c["b"] + 2, .5, .3)
            continue
        p = bajo2 if c["n"] % 4 == 3 else bajo
        pos = [i for i, q in enumerate(p) if q != "." and i / 4 < c["largo"]]
        for j, i in enumerate(pos):
            sig = pos[j + 1] if j + 1 < len(pos) else 16
            alto = 12 if (j == len(pos) - 1 and c["n"] % 2 == 1 and z.random() < .5) else 0
            o.toca("bajo", "808", r + alto, c["b"] + i / 4, min((sig - i) / 4, 2.2) * .96, .95, humano=0, desde=-12.0 if alto else 0.0)
            o.golpe("bombo", "bombo_trap", c["b"] + i / 4, .95 if p[i] == "X" else .75, humano=0)
        o.golpe("palma", "palma_sinte", c["b"] + 2, .9, humano=0)
        o.golpe("caja", "caja_trap", c["b"] + 2, .75, humano=0)
        if e >= .9 and c["n"] % 2:
            o.golpe("palma", "palmas", c["b"] + 3.75, .4, .3)
        # Platillos: corcheas con redobles de los que hacen que suene a trap
        redobla = {6: z.choice([3, 4, 0], p=[.4, .3, .3]), 12: z.choice([4, 6, 0], p=[.35, .2, .45]), 14: z.choice([3, 4, 0], p=[.3, .3, .4])}
        for i in range(0, 16, 2 if e < .95 or c["n"] % 4 < 3 else 1):
            if i / 4 >= c["largo"]:
                break
            n = int(redobla.get(i, 0))
            for k in range(max(1, n)):
                o.golpe("charles", "charles_sinte", c["b"] + i / 4 + k * .5 / max(1, n), (.85 if i % 4 == 0 else .6) * (1 - .1 * k if n else 1), .15, tono=k * .6 if n else 0, humano=0)
        if c["n"] % 2 == 1:
            o.golpe("charles", "charles_sinte_abierto", c["b"] + 3.5, .4, .15)
        _relleno(o, c, "caja", ["caja_trap"], .55)
    for s in o.secciones:
        if s["e"] >= .9 and s["a"] > 0 or s["a"] == 0:
            o.golpe("efectos", "platos", s["a"], .5)
    _subidas(o)
    _acentos(o, lambda b, f: (o.golpe("golpe", "bombo_cine", b, .7), o.golpe("efectos", "plato", b, .35)))
    _ultimo(o, [("bajo", "808", [o.raiz(0, 29)], 1, {}), ("melodia", lead, [o.grado(0, base), o.grado(2, base), o.grado(4, base)], .7, {})], [("bombo", "bombo_trap", 1), ("palma", "palma_sinte", .8), ("efectos", "platos", .5)])


def lofi(o) -> None:
    z, sw = o.rng, o.elige([.56, .58, .6])
    teclas = o.elige(["electrico", "piano_suave", "electrico"])
    lead, base = o.elige([("vibrafono", 72), ("guitarra", 67), ("kalimba", 72), ("piano_suave", 72)])
    toque = o.elige([[(0, 1.4), (1.75, 1.9)], [(0, 2.4), (2.5, 1.3)], [(.0, .9), (1.5, 2.2)], [(0, 3.6)]])
    tema = o.frase([[0, 1.5, 2, 3.5, 5, 6], [.5, 1, 2.5, 4, 4.5, 6.5], [1, 1.5, 2, 4.5, 5, 7], [0, .5, 1, 3, 4, 5.5]], base, 7, .35)
    bombo = o.elige(["X......x..X.....", "X..x......X.....", "X.....x...X..x.."])
    o.canta("melodia", lead, tema, .8, 9, .6)
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 33)
        for i, (b, d) in enumerate(toque):
            if b < c["largo"]:
                for j, n in enumerate(o.notas(c["ac"], 60, 4, sin_raiz=True)):
                    o.toca("acordes", teclas, n, c["b"] + b + j * .02, min(d, c["largo"] - b), .62 - .08 * i, (j - 1.5) * .15, .009)
        o.toca("bajo", "contrabajo", r, c["b"], 1.6, .8)
        if c["largo"] > 2.5:
            o.toca("bajo", "contrabajo", r + (7 if z.random() < .6 else 12), c["b"] + 2.5 + (sw - .5) * .5, 1.0, .65)
            if c["n"] % 2:
                sig = o.raiz((c["ac"] + 1) % len(o.prog), 33)
                o.toca("bajo", "contrabajo", sig + z.choice([-1, 1]), c["b"] + 3.5, .5, .55)
        if e < .5:
            continue
        o.patron("bombo", "bombo_lofi", bombo, c, .85, sw)
        o.patron("caja", "caja_lofi", "....X.......X..-" if c["n"] % 2 else "....X.......X...", c, .8, sw)
        o.patron("charles", "charles", "x.o.x.o.x.o.x.oo" if c["n"] % 2 else "x.o.x.o.x.o.x.o.", c, .7, sw, .2)
        if c["n"] % 4 == 3:
            o.golpe("charles", "charles_medio", c["b"] + 3.5, .4, .2)
    d = float(o.dura)
    o._pon("ambiente", vinilo(round(min(d, 100), 0) or 1), 0)
    _ultimo(o, [("acordes", teclas, o.notas(0 if o.prog[0][0] == 0 else next((i for i, p in enumerate(o.prog) if p[0] == 0), 0), 60, 4), .6, {}), ("bajo", "contrabajo", [o.grado(0, 33)], .8, {})], [("bombo", "bombo_lofi", .7)])


def sintes(o) -> None:
    z = o.rng
    orden = o.elige([[0, 1, 2, 3, 2, 1], [0, 2, 1, 3, 2, 3, 1, 2], [0, 1, 3], [0, 2, 3, 1, 3, 2, 0, 3]])
    lead, base = o.elige([("campana", 72), ("solista", 67), ("pulsada", 72), ("vibrafono", 72)])
    tema = o.frase([[0, 1.5, 3, 4, 5.5], [0, 2, 3, 3.5, 6], [0, .5, 3, 4, 4.5, 7], [0, 3, 4, 7]], base, 8)
    recto = z.random() < .55
    o.canta("melodia", lead, tema, .85, 9, .6)
    paso = 0
    for c in o.compases():
        e, ns, r = c["e"], o.notas(c["ac"], 60, 4), o.raiz(c["ac"], 33)
        o.sostiene("colchon", "colchon", c, o.notas(c["ac"], 57, 4), .5 + .3 * e, corte=700 + 700 * e, ataque=.25, suelta=.4)
        for i in range(int(c["largo"] * 4)):
            n = ns[orden[paso % len(orden)]] + (12 if e > .7 and paso % 8 == 7 else 0)
            o.toca("arpegio", "arpegio", n, c["b"] + i / 4, .22, (.75 if i % 4 == 0 else .5) + .1 * e, .35 if paso % 2 else -.35, 0, corte=int(1500 + 3200 * e))
            paso += 1
        if e >= .45:
            for i in range(int(c["largo"] * 2)):
                o.toca("bajo", "bajo", r + (12 if i % 4 == 3 and e > .8 else 0), c["b"] + i / 2, .42, .8 if i % 2 == 0 else .65, humano=0, corte=int(350 + 500 * e))
        if e >= .6:
            o.patron("bombo", "bombo_electro", "X...X...X...X..." if recto else "X.....X...X.....", c, .85)
            o.patron("caja", "caja_electro", "....X.......X...", c, .62)
            o.patron("charles", "charles_suave", "..x...x...x...x." if e < .9 else "o.xoo.xoo.xoo.xo", c, .55, pan=.2)
        elif c["n"] % 2 == 0:
            o.golpe("golpe", "latido", c["b"], .6)
        if e >= .5:
            o.patron("perc", "clic_digital", "".join(z.choice(list("......xo"), 16)), c, .5, pan=-.4)
        _relleno(o, c, "caja", ["caja_electro"], .4)
    _subidas(o, .5)
    _entrada(o, ("golpe", "bombo_cine"), vel=.6)
    _acentos(o, lambda b, f: (o.golpe("golpe", "bombo_cine", b, .6), o.toca("melodia", "campana", o.grado(4, 79), b, 1.5, .5)))
    _ultimo(o, [("colchon", "colchon", o.notas(0, 60, 4), .7, {"ataque": .01, "corte": 1500}), ("bajo", "bajo", [o.raiz(0, 33)], .9, {}), ("melodia", "campana", [o.grado(0, 72)], .6, {})], [("golpe", "bombo_cine", .9)])


def piano(o) -> None:
    z = o.rng
    forma = o.elige([[0, 2, 3, 2, 4, 2, 3, 2], [0, 1, 2, 3, 4, 3, 2, 1], [0, 2, 4, 2, 3, 2, 4, 3]])
    tema = o.frase([[0, 3, 4, 6], [0, 1.5, 2, 4, 7], [0, 2, 3, 4, 6, 7], [1, 2, 4, 5.5, 6]], 72, 7, .3)
    o.canta("melodia", "piano_suave", tema, 0, .45, .55, cada=2)
    o.canta("melodia", "piano_suave", tema, .45, 9, .68)
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 36)
        ns = [r, r + 7, *o.notas(c["ac"], 60, 3)]
        if e < .4:
            for b, n in ((0, r), (1, ns[2]), (2, ns[3]), (3, ns[4])):
                if b < c["largo"]:
                    o.toca("acordes", "piano_suave", n, c["b"] + b, 4 - b, .5, (n - 60) / 90, .012)
        else:
            for i in range(int(c["largo"] * 2)):
                o.toca("acordes", "piano_suave", ns[forma[i % 8]], c["b"] + i / 2, 1.6, (.62 if i % 4 == 0 else .46) + .08 * e, (ns[forma[i % 8]] - 60) / 90, .01)
        if e >= .5:
            o.sostiene("cuerdas", "chelos", c, [r + 12, r + 19], .4 + .3 * e, -.2, ataque=.6, suelta=.7)
            o.sostiene("cuerdas", "violas", c, o.notas(c["ac"], 62, 2), .4 + .3 * e, .2, ataque=.6, suelta=.7)
        if e >= .8:
            o.sostiene("cuerdas", "violines", c, [o.notas(c["ac"], 76, 3)[-1]], .45 + .4 * e, -.1, ataque=.7, suelta=.8)
            o.toca("graves", "bajo_redondo", r, c["b"], min(3.6, c["largo"]), .6)
        if e >= .95:
            o.golpe("bombo", "latido", c["b"], .7)
            if c["largo"] > 2:
                o.golpe("perc", "shaker_lento", c["b"] + 2, .35, .3)
    _subidas(o, .25, 3)
    _acentos(o, lambda b, f: o.toca("melodia", "piano_suave", o.grado(0, 84), b, 2, .5))
    k = next((i for i, p in enumerate(o.prog) if p[0] == 0), 0)
    _ultimo(o, [("acordes", "piano_suave", [o.raiz(k, 36), o.raiz(k, 36) + 12, *o.notas(k, 64, 3)], .6, {}), ("cuerdas", "chelos", [o.raiz(k, 36) + 12], .5, {"ataque": .3, "suelta": 1.5})])


def acustica(o) -> None:
    z = o.rng
    dedos = o.elige([[0, None, 3, 2, 1, None, 3, 2], [0, 3, 2, 4, 1, 3, 2, 4], [0, 2, 3, 4, 1, 2, 4, 3]])
    lead, base = o.elige([("campanas", 79), ("kalimba", 72), ("piano", 72), ("flauta", 72)])
    tema = o.frase([[0, 1, 1.5, 3, 4, 5, 6], [0, .5, 1.5, 2, 4, 4.5, 6], [0, 1.5, 2, 3, 4, 5.5, 7], [.5, 1, 2, 4.5, 5, 6]], base, 6)
    rasga = o.elige(["X..xx.x.X..xx.x.", "X.x..xx.X.x..xx.", "X..x..x.X.xx..x."])
    o.canta("melodia", lead, tema, .7, 9, .62)
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 40)
        ns = [r, r + 7, *o.notas(c["ac"], 62, 3)]
        for i in range(int(c["largo"] * 2)):
            d = dedos[i % 8]
            if d is not None:
                n = ns[d] if d < 5 else ns[4]
                o.toca("acordes", "cuerda_pulsada" if n >= 50 else "guitarra", n, c["b"] + i / 2, 1.4, .72 if i % 4 == 0 else .55, (-.2 if d < 2 else .15), .007)
        if e >= .85:
            for i, q in enumerate(rasga):
                if q != "." and i / 4 < c["largo"]:
                    orden = o.notas(c["ac"], 57, 4)
                    for j, n in enumerate(orden if i % 4 == 0 else orden[::-1]):
                        o.toca("arpegio", "guitarra", n, c["b"] + i / 4 + j * .022, .32, (.7 if q == "X" else .5) - .03 * j, .4, .004, brillo=.7, apaga=.4)
        if e >= .5:
            o.toca("bajo", "contrabajo", r - 12 if r >= 45 else r, c["b"], 1.4, .8)
            if c["largo"] > 2:
                o.toca("bajo", "contrabajo", (r - 12 if r >= 45 else r) + 7, c["b"] + 2, 1.4, .7)
            o.patron("bombo", "cajon_grave", "X..x....X.x....." if c["n"] % 2 else "X.......X..x....", c, .8)
            o.patron("caja", "cajon_agudo", "....x.......x..o", c, .6)
            o.patron("charles", "shaker", "x.oox.oox.oox.oo", c, .6, .54, .25)
        if e >= .7:
            o.patron("palma", "palmas", "....X.......X...", c, .7)
        if e >= .95:
            o.patron("perc", "pandereta", "....x.......x...", c, .5, pan=-.3)
        _relleno(o, c, "perc", ["cajon_suave", "cajon_agudo"], .6)
    _subidas(o, .2, 2)
    _acentos(o, lambda b, f: (o.toca("melodia", "campanas", o.grado(4, 84), b, 2, .6), o.golpe("palma", "palmas", b, .7)))
    k = next((i for i, p in enumerate(o.prog) if p[0] == 0), 0)
    r = o.raiz(k, 40)
    for j, n in enumerate([r, r + 7, *o.notas(k, 62, 3)]):
        o.toca("acordes", "guitarra", n, o.fin + j * .04, 5, .7, final=True, humano=0)
    _ultimo(o, [("bajo", "contrabajo", [r - 12 if r >= 45 else r], .8, {}), ("melodia", "campanas", [o.grado(0, 84)], .5, {})], [("bombo", "cajon_grave", .7)])


# ------------------------------------------------------------------------------------------ documental
def curiosidad(o) -> None:
    z = o.rng
    ost, centro = o.elige([("marimba", 60), ("violas_pizz", 60), ("kalimba", 64), ("piano_suave", 60)])
    orden = o.elige([[0, 2, 1, 2, 3, 2, 1, 2], [0, 1, 2, 3, 2, 3, 1, 2], [0, 3, 2, 3, 1, 3, 2, 3]])
    lead, base = o.elige([("clarinete_corto", 67), ("campanas", 79), ("violines_pizz", 72), ("vibrafono", 72), ("flauta", 72)])
    tema = o.frase([[0, .5, 1.5, 2, 3, 4, 4.5, 6], [0, 1, 1.5, 2.5, 4, 5, 5.5, 6], [.5, 1, 1.5, 3, 4.5, 5, 6.5], [0, 1.5, 2, 3.5, 4, 5.5, 6, 7]], base, 7)
    contra = o.elige(["..x...x...x...x.", "..x..x....x..x..", "....x..x....x..."])
    o.canta("melodia", lead, tema, .45, 9, .62)
    o.canta("melodia", "fagot_corto", tema, .95, 9, .4, -2)
    for c in o.compases():
        e, ns, r = c["e"], o.notas(c["ac"], centro, 4), o.raiz(c["ac"], 33)
        for i in range(int(c["largo"] * 2)):
            o.toca("arpegio", ost, ns[orden[i % 8]], c["b"] + i / 2, .5, .72 if i % 4 == 0 else .52, .2 if i % 2 else -.2, .005)
        o.toca("bajo", "contrabajo", r, c["b"], 1.2, .8)
        if e >= .45 and c["largo"] > 2:
            o.toca("bajo", "contrabajo", r + 7, c["b"] + 2, .9, .65)
            if c["n"] % 2:
                o.toca("bajo", "contrabajo", r + 12, c["b"] + 3.5, .5, .55)
        if e >= .5:
            for i, q in enumerate(contra):
                if q != "." and i / 4 < c["largo"]:
                    for n in o.notas(c["ac"], 69, 2):
                        o.toca("acordes", "violines_pizz", n, c["b"] + i / 4, .4, .5, .35)
            o.patron("charles", "shaker", "o.x.o.x.o.x.o.x.", c, .55, .53, .3)
            o.patron("bombo", "bombo_lofi", "X.......x.......", c, .6)
        if e >= .7:
            o.patron("palma", "chas", "....x.......x...", c, .6, pan=-.15)
            o.patron("perc", "madera", "".join(z.choice(list(".......o"), 16)), c, .4, pan=.4)
            o.sostiene("cuerdas", "violas", c, o.notas(c["ac"], 62, 2), .45, ataque=.5)
        if e >= .85:
            o.sostiene("cuerdas", "violines", c, [o.notas(c["ac"], 76, 3)[1]], .5, ataque=.5)
            o.patron("caja", "cajon_suave", "..x...x..x....x.", c, .5)
        _relleno(o, c, "perc", ["madera", "tronco_agudo", "tronco_grave"], .5)
    _subidas(o, .25, 2)
    _entrada(o, ("efectos", "crotalo"), vel=.5)
    _acentos(o, lambda b, f: (o.toca("melodia", "campanas", o.grado(4, 84), b, 2, .7), o.golpe("golpe", "pandero_grave", b, .5)))
    k = next((i for i, p in enumerate(o.prog) if p[0] == 0), 0)
    _ultimo(o, [("arpegio", ost, o.notas(k, centro, 4), .8, {}), ("bajo", "contrabajo", [o.raiz(k, 33)], .9, {}), ("acordes", "violines_pizz", o.notas(k, 72, 3), .7, {}), ("melodia", "campanas", [o.grado(0, 84)], .6, {})], [("golpe", "pandero_grave", .5)])


def suspense(o) -> None:
    z = o.rng
    motivo, base = o.elige([("piano_suave", 60), ("violines_pizz", 60), ("arpa", 60), ("vibrafono", 60)])
    tema = o.frase([[0, .5, 1, 4], [0, 1.5, 2, 5], [0, .5, 3, 3.5, 6], [1, 1.5, 4, 5.5]], base, 5, .15)
    o.canta("melodia", motivo, tema, 0, 9, .6)
    orden = o.elige([[0, 0, 1, 0, 2, 0, 1, 0], [0, 1, 0, 2, 0, 1, 0, 3]])
    late = o.elige(["X..x............", "X.x.....X.x.....", "X......x........"])
    for s in o.secciones:
        o.toca("graves", "zumbido", o.grado(0, 33), s["a"], s["b"] - s["a"], .6 + .2 * s["e"], humano=0, corte=int(260 + 400 * s["e"]))
    for c in o.compases():
        e, r, ns = c["e"], o.raiz(c["ac"], 33), o.notas(c["ac"], 57, 4)
        for i in range(int(c["largo"] * 2)):
            o.golpe("charles", "tic" if i % 2 == 0 else "charles_pie", c["b"] + i / 2, .5 if i % 4 == 0 else .32, -.4 if i % 2 else .4, humano=0)
        o.sostiene("colchon", "coro", c, o.notas(c["ac"], 57, 3), .5, vocal="u", ataque=1.0, suelta=1.0)
        if c["n"] % 2 == 0:
            o.toca("acordes", "piano_suave", r, c["b"], 4, .6, -.2)
            o.toca("acordes", "piano_suave", r + 12, c["b"], 4, .45, -.1)
        if e >= .4:
            o.patron("bombo", "latido", late, c, .75)
            o.sostiene("cuerdas", "chelos_tremolo", c, [r + 12], .45, -.25, ataque=1.0, suelta=.8)
        if e >= .6:
            for i in range(int(c["largo"] * 4)):
                o.toca("arpegio", "arpegio", [r + 12, r + 19, r + 24, r + 15][orden[(i // 1) % 8]], c["b"] + i / 4, .2, .6 if i % 4 == 0 else .42, .3 if i % 2 else -.3, 0, corte=int(500 + 1500 * e))
        if e >= .7:
            o.sostiene("cuerdas", "violines_tremolo", c, o.notas(c["ac"], 72, 2), .4 + .2 * e, .25, ataque=1.0, suelta=.8)
        if e >= .85:
            o.patron("caja", "aro", "....x.......x...", c, .6)
            o.patron("perc", "pandero_grave", "X.....x...x.....", c, .55)
            o.toca("bajo", "bajo_redondo", r, c["b"], min(3.5, c["largo"]), .7)
        if c["ultimo"] and c["s"]["luego"] > e:
            o.golpe("efectos", "frota", c["b"], .5)
    for s in o.secciones[1:]:
        o.golpe("golpe", "bombo_cine", s["a"], .7)
        o.toca("melodia", "copas", 79 + (o.tono - 7) % 12 - (12 if (o.tono - 7) % 12 > 8 else 0), s["a"], 6, .4, humano=0)
    _subidas(o, .5, 5)
    _entrada(o, ("golpe", "bombo_cine"), ("efectos", "gong"), vel=.5)
    _acentos(o, lambda b, f: (o.golpe("golpe", "bombo_cine", b, .75), o.toca("acordes", "piano_suave", o.grado(0, 28), b, 4, .8)))
    _ultimo(o, [("acordes", "piano_suave", [o.grado(0, 28), o.grado(0, 40)], .8, {}), ("cuerdas", "chelos_tremolo", [o.grado(0, 45), o.grado(0, 45) + 1], .5, {"ataque": .05, "suelta": 1.5}), ("graves", "zumbido", [o.grado(0, 33)], .7, {"ataque": .01})], [("golpe", "bombo_cine", 1)])


def orquesta(o) -> None:
    z = o.rng
    ost = o.elige([[0, 1, 2, 1, 0, 1, 3, 1], [0, 2, 1, 2, 3, 2, 1, 2], [0, 0, 1, 0, 2, 0, 1, 2]])
    doble = z.random() < .6
    tema = o.frase([[0, 3, 4, 6], [0, 2, 3, 4, 7], [0, 1.5, 2, 4, 6], [0, 4, 6]], 57, 7, .3)
    alto = o.frase([[0, 2, 4, 6], [0, 3, 4, 7], [0, 4]], 76, 6)
    tambor = o.elige(["X..x..x.X..x..x.", "X.....x.X..x....", "X..x..x...x.X..."])
    o.canta("melodia", "trompa", tema, .65, 9, .75, ataque=.05, suelta=.35)
    o.canta("cuerdas", "violines", alto, .85, 9, .85, ataque=.12, suelta=.5)
    for c in o.compases():
        e, r, ns = c["e"], o.raiz(c["ac"], 36), o.notas(c["ac"], 57, 4)
        o.sostiene("graves", "contrabajo_arco", c, [r], .5 + .4 * e, ataque=.25, suelta=.6)
        o.sostiene("cuerdas", "chelos", c, [r + 12, r + 19], .4 + .5 * e, -.25, ataque=.35, suelta=.6)
        if e < .5:
            for b in (0, 1.5, 3):
                if b < c["largo"]:
                    o.toca("acordes", "piano_suave", ns[int(b) % 4] + 12, c["b"] + b, 3, .5, .1)
        if e >= .45:
            pasos = 4 if doble and e >= .7 else 2
            for i in range(int(c["largo"] * pasos)):
                n = ns[ost[i % 8]]
                o.toca("arpegio", "violas_corto" if n >= 48 else "chelos_corto", n, c["b"] + i / pasos, .3, .85 if i % pasos == 0 else .6, .2, .005)
                if e >= .9:
                    o.toca("arpegio", "chelos_corto", max(37, n - 12), c["b"] + i / pasos, .3, .8 if i % pasos == 0 else .55, -.25, .005)
        if e >= .7:
            o.sostiene("colchon", "coro", c, o.notas(c["ac"], 60, 3), .6, ataque=.4, suelta=.7)
            for g, v in (("bombo_orquesta", .85), ("pandero_grave", .6)):
                o.patron("golpe", g, tambor, c, v)
        if e >= .85:
            o.sostiene("cuerdas", "trombon", c, [r + 12, r + 19], .6, .15, ataque=.1, suelta=.4)
            o.golpe("golpe", "timbales", c["b"], .7, tono=(o.tono + o.prog[c["ac"]][0] - 41.5 + 6) % 12 - 6)
            o.patron("perc", "tom_grave", "..........x.xxxx" if c["ultimo"] else "......x.......x.", c, .6)
        if c["ultimo"] and c["s"]["luego"] > .6 and c["largo"] >= 2:
            o.golpe("efectos", "caja_redoble", c["b"] + c["largo"] - 2, .3)
    for s in o.secciones[1:]:
        o.golpe("golpe", "bombo_cine", s["a"], .8)
        if s["e"] > .8:
            o.golpe("efectos", "platos", s["a"], .7)
    _subidas(o, .45, 4)
    _entrada(o, ("golpe", "bombo_cine"), vel=.7)
    _acentos(o, lambda b, f: (o.golpe("golpe", "bombo_orquesta", b, .8), o.toca("cuerdas", "trombon_corto", o.raiz(o.acorde(b), 41), b, .5, .8)))
    r = o.raiz(0, 36)
    _ultimo(o, [("graves", "contrabajo_arco", [r], .9, {"ataque": .02, "suelta": 1.6}), ("cuerdas", "chelos", [r + 12, r + 19], .9, {"ataque": .03, "suelta": 1.8}), ("cuerdas", "violines", [o.notas(0, 76, 3)[0]], .8, {"ataque": .05, "suelta": 1.8}), ("melodia", "trompa", [r + 24], .7, {"ataque": .03, "suelta": 1.5}), ("cuerdas", "trombon_corto", [r + 12], .9, {})],
            [("golpe", "bombo_orquesta", 1), ("golpe", "bombo_cine", 1), ("efectos", "platos", .7)])


def ambiente(o) -> None:
    z = o.rng
    tema = o.frase([[0, 3, 6], [1, 4, 5], [0, 2, 5], [2, 4, 7]], 72, 7, .4)
    o.canta("melodia", o.elige(["piano_suave", "vibrafono", "arpa"]), tema, 0, 9, .5)
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 33)
        o.sostiene("colchon", "colchon", c, o.notas(c["ac"], 57, 4), .55, corte=int(650 + 500 * e), ataque=1.4, suelta=1.8)
        o.sostiene("cuerdas", "coro", c, o.notas(c["ac"], 64, 2), .4, vocal="u", ataque=1.5, suelta=1.8)
        o.sostiene("graves", "sub", c, [r], .6, ataque=.8)
        if c["n"] % 2 == 0:
            o.toca("acordes", "copas", 75 + (o.tono + o.prog[c["ac"]][0] - 3) % 12, c["b"] + 1, 5, .4, float(z.uniform(-.5, .5)))
        if e >= .8:
            o.sostiene("cuerdas", "violines", c, [o.notas(c["ac"], 76, 3)[1]], .45, ataque=1.2, suelta=1.5)
    _ultimo(o, [("colchon", "colchon", o.notas(0, 60, 4), .6, {"ataque": .05, "suelta": 2}), ("melodia", "piano_suave", [o.grado(0, 60), o.grado(0, 72)], .5, {})])


# ------------------------------------------------------------------------------------------ producto y marca
def house(o) -> None:
    z = o.rng
    teclas = o.elige(["organo", "pulsada", "electrico", "piano"])
    toque = o.elige(["x..x..x...x..x..", "..x..x....x..x..", "x.....x...x.....", "x..x....x..x...."])
    grave = o.elige(["..x...x...x...x.", "..xx..x...x..xx.", "x..x..x..x..x.x."])
    lead, base = o.elige([("pulsada", 72), ("vibrafono", 72), ("piano", 72), ("campana", 72)])
    tema = o.frase([[0, .75, 1.5, 3, 4, 4.75, 5.5], [.5, 1.5, 2.5, 4.5, 5.5, 7], [0, 1.5, 3, 4.5, 6], [0, .75, 1.5, 2.25, 3, 4, 6]], base, 7)
    o.canta("melodia", lead, tema, .9, 9, .62)
    for c in o.compases():
        e, r, ns = c["e"], o.raiz(c["ac"], 33), o.notas(c["ac"], 62, 4, sin_raiz=True)
        o.sostiene("colchon", "colchon", c, o.notas(c["ac"], 60, 4), .5, corte=int(600 + 900 * e), ataque=.2, suelta=.4)
        for i, q in enumerate(toque):
            if q != "." and i / 4 < c["largo"]:
                for j, n in enumerate(ns):
                    o.toca("acordes", teclas, n, c["b"] + i / 4, .3, .7 if i % 4 else .8, (j - 1.5) * .2, .003, **({"corte": int(1200 + 2600 * e)} if teclas == "pulsada" else {}))
        if e >= .5:
            o.patron("bombo", "bombo_casa", "X...X...X...X...", c, .95)
            for i, q in enumerate(grave):
                if q != "." and i / 4 < c["largo"]:
                    o.toca("bajo", "bajo", r + (12 if i % 8 == 7 or (i == 14 and c["n"] % 2) else 0), c["b"] + i / 4, .22, .8, humano=0, corte=520)
        if e >= .65:
            o.patron("palma", "palma_corta", "....X.......X...", c, .8)
            o.patron("charles", "charles_sinte_abierto", "..x...x...x...x.", c, .42, pan=.1)
            o.patron("charles", "charles_suave", "o.-oo.-oo.-oo.-o", c, .5, .54, -.2)
        elif e >= .35:
            o.patron("charles", "charles_suave", "o.x.o.x.o.x.o.x.", c, .5, pan=.1)
        if e >= .9:
            o.patron("perc", "shaker", "xooxxooxxooxxoox", c, .5, .54, .35)
            o.patron("perc", "conga_aguda", "......x..x....x.", c, .4, pan=-.35)
        _relleno(o, c, "palma", ["chas", "palma_corta"], .5)
    for s in o.secciones:
        if s["e"] >= .9:
            o.golpe("efectos", "platos", s["a"], .45)
    _subidas(o, .6, 4)
    _acentos(o, lambda b, f: o.golpe("efectos", "plato", b, .5))
    _ultimo(o, [("acordes", teclas, o.notas(0, 62, 4), .8, {}), ("bajo", "bajo", [o.raiz(0, 33)], .9, {}), ("colchon", "colchon", o.notas(0, 60, 4), .6, {"ataque": .01, "suelta": 1.5})], [("bombo", "bombo_casa", 1), ("palma", "palma_corta", .7), ("efectos", "platos", .4)])


def percusion(o) -> None:
    z = o.rng
    base = o.elige([("X.....X.X.......", "....X.......X..."), ("X..X....X.X.....", "....X.......X..x"), ("X.X.....X..X....", "....X..x....X..."), ("X..X..X...X.....", "....X.......X.x.")])
    riff = o.elige(["X..X..X.X.X..X..", "X.X..X..X.X...XX", "X...X.X.X...XX..", "X..XX...X..XX.X."])
    tonos = o.elige([[0, 0, 0, 3, 0, 0, -2, 0], [0, 0, 12, 0, 0, 1, 0, 0], [0, 0, 0, 0, 3, 5, 3, 0]])
    metal = o.elige(["freno", "yunque", "cencerro", "tronco_agudo"])
    cruza = o.elige(["..x..x..x..x..x.", "x..x..x..x..x.x.", "..x...x..x....x."])
    paso = 0
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 33)
        lleno = c["n"] % 4 == 3
        if e >= .5:
            o.patron("bombo", "bombo_electro", base[0], c, .95)
            o.patron("golpe", "bombo_orquesta", base[0], c, .8)
        o.patron("palma", "palmas", base[1], c, .9)
        o.patron("palma", "palma_sinte", base[1], c, .8)
        if e >= .6:
            for i, q in enumerate(riff):
                if q != "." and i / 4 < c["largo"]:
                    o.toca("bajo", "bajo", r + tonos[paso % 8], c["b"] + i / 4, .2, .95, humano=0, corte=900, satura=3.0, cae=.12)
                    paso += 1
            o.patron("caja", "caja", "..o.X..o..o.X.oo" if lleno else "..o.X..o..o.X...", c, .75)
        if e >= .7:
            o.patron("perc", metal, cruza, c, .5, pan=.35)
            o.patron("charles", "charles", "x.x.x.x.x.x.x.x." if c["n"] % 2 else "xoxoxoxoxoxoxoxo", c, .55, pan=-.2)
        if e >= .9:
            o.patron("perc", o.elige(["darbuka1", "conga", "tom_agudo", "darbuka3"]), "".join(z.choice(list("....xo"), 16)), c, .55, pan=-.35)
            if c["n"] % 2 == 0:
                o.toca("cuerdas", "trombon_corto", r + 12, c["b"], .5, .9)
        if lleno and e >= .6:
            for i, g in enumerate(("tom_agudo", "tom_agudo", "tom_grave", "tom_grave")):
                o.golpe("perc", g, c["b"] + 3 + i / 4, .7 + .07 * i, .3 - .2 * i)
        if e < .5:
            o.patron("charles", "charles_pie", "x...x...x...x...", c, .6)
        _relleno(o, c, "caja", ["caja"], .7)
    for s in o.secciones:
        o.golpe("efectos", "platos", s["a"], .6 if s["e"] >= .9 else .3)
        o.golpe("golpe", "bombo_cine", s["a"], .8)
    _subidas(o, .6, 4)
    _acentos(o, lambda b, f: (o.golpe("golpe", "bombo_orquesta", b, 1), o.golpe("efectos", "platos_corto", b, .7)))
    _ultimo(o, [("bajo", "bajo", [o.raiz(0, 33)], 1, {"corte": 900, "satura": 3.0}), ("cuerdas", "trombon_corto", [o.raiz(0, 45)], .9, {})], [("golpe", "bombo_orquesta", 1), ("golpe", "bombo_cine", 1), ("palma", "palma_sinte", 1), ("efectos", "platos", .7)])


def funk(o) -> None:
    z = o.rng
    linea = o.elige(["X..xx.x...x.xx.x", "X.x...x.xx.x..x.", "X..x..xx..x.x.x.", "X.xx..x.x..xx..x"])
    saltos = o.elige([[0, 12, 0, 7, 10, 12, 0, 5], [0, 0, 12, 10, 7, 0, 12, 0], [0, 7, 12, 0, 10, 12, 0, 3]])
    rasca = o.elige(["o.oXo.oXo.oXo.oX", "..Xo..Xo.oX...Xo", "xo.Xo.x.xo.Xo.x."])
    toque = o.elige(["....x..x....x...", "..x..x....x..x..", "x......x..x....."])
    lead, base = o.elige([("solista", 67), ("marimba", 72), ("pulsada", 72), ("trompeta_corta", 60)])
    tema = o.frase([[0, .5, 1.5, 2, 2.75, 4, 4.5, 5.5, 6], [.5, .75, 1.5, 3, 4.5, 4.75, 5.5, 7], [0, 1.5, 1.75, 2.5, 4, 5.5, 5.75, 6.5]], base, 7)
    viento = o.elige([[0, .5, 1.5], [0, .75, 1.5, 2], [1, 1.5, 2.5]])
    o.canta("melodia", lead, tema, .9, 9, .66)
    for c in o.compases():
        e, r, ns = c["e"], o.raiz(c["ac"], 33), o.notas(c["ac"], 62, 4, sin_raiz=True)
        for k, i in enumerate(i for i, q in enumerate(linea) if q != "."):
            if i / 4 < c["largo"]:
                o.toca("bajo", "bajo_slap", r + (0 if i == 0 else saltos[k % 8]), c["b"] + i / 4, .24, .95 if i == 0 else .72, humano=.003)
        for i, q in enumerate(rasca):
            if q != "." and i / 4 < c["largo"]:
                o.toca("arpegio", "guitarra_tapada", ns[i % len(ns)], c["b"] + i / 4, .1, .75 if q == "X" else .5, .45, .003)
        if e >= .6:
            for i, q in enumerate(toque):
                if q != "." and i / 4 < c["largo"]:
                    for j, n in enumerate(ns):
                        o.toca("acordes", "guitarra", n + 12 * (n < 60), c["b"] + i / 4 + j * .012, .16, .75, -.4, .002, brillo=.85, apaga=.5, suelta=.06)
            o.patron("bombo", "bombo_funk", "X..x..x...x..x.." if c["n"] % 2 else "X..x..x.x.......", c, .9)
            o.patron("caja", "caja_funk", "....X..o.o..X..o", c, .8)
            o.patron("palma", "palmas", "....X.......X...", c, .7)
            o.patron("charles", "charles", "xoxoxoxoxoxoxoxo" if e >= .9 else "x.x.x.x.x.x.x.x.", c, .62, .53, .2)
            o.golpe("charles", "charles_abierto", c["b"] + 3.5, .45, .2)
        if e >= .8:
            o.patron("perc", "cencerro", "x...x...x...x...", c, .4, pan=.3)
            o.patron("perc", "conga_aguda", "...x..x....x..x.", c, .5, pan=-.35)
            o.patron("perc", "conga_grave", "x.......x.x.....", c, .45, pan=-.35)
        if c["n"] % 4 == 3 and e >= .6 and c["largo"] >= 4:
            for v in viento:
                for instr, n in (("trompeta_corta", ns[-1] + 12 * (ns[-1] < 65)), ("trombon_corto", ns[0] - 12 * (ns[0] > 60)), ("trompeta_corta", ns[1])):
                    o.toca("cuerdas", instr, n, c["b"] + 1.5 + v, .3, .9, humano=.004)
        _relleno(o, c, "caja", ["caja_funk"], .6)
    for s in o.secciones:
        if s["e"] >= .9:
            o.golpe("efectos", "platos", s["a"], .5)
    _subidas(o, .35, 2)
    _acentos(o, lambda b, f: [o.toca("cuerdas", "trompeta_corta", n + 12 * (n < 62), b, .3, .95) for n in o.notas(o.acorde(b), 64, 3)])
    ns = o.notas(0, 62, 4)
    _ultimo(o, [("bajo", "bajo_slap", [o.raiz(0, 33)], 1, {}), ("cuerdas", "trompeta_corta", [n + 12 * (n < 60) for n in ns[1:]], .95, {}), ("cuerdas", "trombon_corto", [ns[0] - 12 * (ns[0] > 60)], .9, {}), ("acordes", "guitarra", ns, .8, {"brillo": .8})], [("bombo", "bombo_funk", 1), ("caja", "caja_funk", .8), ("efectos", "platos", .5)])


# ------------------------------------------------------------------------------------------ más
def latino(o) -> None:
    z = o.rng
    lead, base = o.elige([("pulsada", 72), ("guitarra", 64), ("marimba", 67), ("campana", 72)])
    tema = o.frase([[0, .75, 1.5, 2, 2.75, 3.5, 4, 4.75, 5.5, 6, 7], [0, .75, 1.5, 3, 4, 4.75, 5.5, 7], [0, .5, 1.5, 2.25, 3, 4, 4.5, 5.5, 6.25]], base, 7)
    grave = o.elige(["X..x..x.X..x..x.", "X.....x.X..x....", "X..X..X.....X..."])
    o.canta("melodia", lead, tema, 0, 9, .75)
    for c in o.compases():
        e, r, ns = c["e"], o.raiz(c["ac"], 33), o.notas(c["ac"], 60, 4)
        o.sostiene("colchon", "colchon", c, ns, .5, corte=int(600 + 700 * e), ataque=.2, suelta=.4)
        if e < .5:
            o.patron("charles", "roce", "x..x..x.x..x..x.", c, .5)
            continue
        o.patron("bombo", "bombo_casa", "X...X...X...X...", c, .9)
        o.patron("caja", "caja_trap", "...x..x....x..x.", c, .8)
        o.patron("palma", "palma_corta", "...o..x....o..x.", c, .6)
        for i, q in enumerate(grave):
            if q != "." and i / 4 < c["largo"]:
                o.toca("bajo", "bajo_redondo", r, c["b"] + i / 4, .42 if i % 8 else .7, .9, humano=0)
        if e >= .65:
            o.patron("charles", "charles_suave", "o.x.o.x.o.x.o.xo", c, .6, pan=.2)
            for i in (3, 6, 11, 14):
                if i / 4 < c["largo"]:
                    for j, n in enumerate(ns[1:]):
                        o.toca("acordes", "guitarra" if lead != "guitarra" else "pulsada", n, c["b"] + i / 4 + j * .01, .22, .6, .3)
        if e >= .9:
            o.patron("perc", "guiro", "x...x.x.x...x.x.", c, .35, pan=-.4)
            o.patron("perc", "bongo_agudo", "..x..x...x.x..x.", c, .45, pan=.4)
        _relleno(o, c, "perc", ["bongo_agudo", "bongo_grave", "tom_grave"], .6)
    for s in o.secciones:
        if s["e"] >= .9:
            o.golpe("efectos", "platos", s["a"], .45)
    _subidas(o, .55, 4)
    _acentos(o, lambda b, f: (o.golpe("golpe", "bombo_cine", b, .6), o.golpe("efectos", "plato", b, .4)))
    _ultimo(o, [("melodia", lead, [o.grado(0, base), o.grado(2, base)], .8, {}), ("bajo", "bajo_redondo", [o.raiz(0, 33)], .9, {}), ("colchon", "colchon", o.notas(0, 60, 4), .6, {"ataque": .01, "suelta": 1.5})], [("bombo", "bombo_casa", 1), ("palma", "palma_corta", .8)])


def phonk(o) -> None:
    z = o.rng
    tema = o.frase([[0, .5, 1, 1.5, 2.5, 3, 4, 4.5, 5, 5.5, 6.5, 7], [0, .5, 1.5, 2, 3, 3.5, 4, 4.5, 5.5, 6, 7], [0, 1, 1.5, 2, 2.5, 3.5, 4, 5, 5.5, 6, 6.5]], 65, 6, .15)
    grave = o.elige(["X.x.x.x.X.x.x.x.", "X..x..x.X..x..x.", "X.xx..x.X.xx..x."])
    o.canta("melodia", "cencerro_fm", tema, 0, 9, .85)
    for c in o.compases():
        e, r = c["e"], o.raiz(c["ac"], 29)
        o.sostiene("colchon", "coro", c, o.notas(c["ac"], 53, 3), .55, vocal="o", ataque=.2)
        if e < .55:
            o.patron("charles", "charles_sinte", "x...x...x...x...", c, .5)
            continue
        o.patron("bombo", "bombo_electro", "X...X...X...X..." if e < .9 or c["n"] % 2 == 0 else "X...X...X..XX...", c, .95)
        o.patron("palma", "palma_sinte", "....X.......X...", c, .85)
        o.patron("charles", "charles_sinte", "x.xxx.xxx.xxx.xx", c, .55, pan=.15)
        for i, q in enumerate(grave):
            if q != "." and i / 4 < c["largo"]:
                o.toca("bajo", "808", r, c["b"] + i / 4, .4, .95 if q == "X" else .8, humano=0, satura=5.0)
        if e >= .9 and c["n"] % 4 == 0:
            o.golpe("efectos", "platos", c["b"], .5)
        _relleno(o, c, "caja", ["caja_trap"], .7)
    _subidas(o, .7, 4)
    _acentos(o, lambda b, f: o.golpe("golpe", "bombo_cine", b, .8))
    _ultimo(o, [("bajo", "808", [o.raiz(0, 29)], 1, {"satura": 5.0}), ("melodia", "cencerro_fm", [o.grado(0, 65)], .9, {})], [("bombo", "bombo_electro", 1), ("efectos", "platos", .6)])


GENEROS = {
    "trap": {"toca": trap, "bpm": (132, 148), "escala": "armonica", "tonos": (4, 5, 6, 7, 8, 9), "progs": ("0m 0m 8 7", "0m 8 0m 7", "0m 5m 8 7", "0m 0m 5m 7", "0m 8 5m 7"), "mezcla": {"bajo": {"n": -8, "agacha": 0, "satura": 1.1}, "melodia": {"salon": .3, "eco": .28}}, "tinte": (3, 2, -1, 0, 0), "usa": ("piano", "piano_suave", "violines_tremolo", "palmas", "platos", "plato", "plato_sube", "plato_sube_corto")},
    "lofi": {"toca": lofi, "bpm": (76, 88), "escala": "penta_mayor", "arco": "plano", "progs": ("2m9 7_13 0M9 9m9", "0M9 4m7 9m9 5M9", "5M9 4m7 2m9 0M9", "2m9 7_9 4m7 9m9", "5M9 7_9 4m7 9m9"), "mezcla": {"acordes": {"n": -11, "salon": .06}, "charles": {"n": -21}}, "tinte": (1, 2, 0, -2, -7), "techo": 9500, "usa": ("electrico", "piano_suave", "contrabajo", "charles", "charles_medio", "vibrafono")},
    "sintes": {"toca": sintes, "bpm": (108, 120), "escala": "menor", "progs": ("0m 8 3 10", "0m9 5 8M7 10", "0m 3 8 5m", "0m 0m 8 10", "0m 10 5 8"), "mezcla": {"arpegio": {"n": -13}, "bajo": {"agacha": 7}}, "tinte": (1, 1, 0, 0, 0), "usa": ("vibrafono", "plato_sube", "plato_sube_corto")},
    "piano": {"toca": piano, "bpm": (68, 82), "escala": "mayor", "arco": "crece", "cola": 3.0, "progs": ("0 7 9m 5", "9m 5 0 7", "5 0 7 9m", "0add9 4m7 5M7 5m6", "9m 4m 5 0", "0 9m 5 7sus4"), "mezcla": {"acordes": {"n": -9, "salon": .3, "eq": ()}, "melodia": {"n": -9, "salon": .35, "eco": .06}, "cuerdas": {"n": -16, "salon": .45}, "bombo": {"n": -18}}, "tinte": (-9, -2, 0, -3, -7), "salon": 2.8, "usa": ("piano_suave", "piano", "chelos", "violas", "violines", "shaker_lento")},
    "acustica": {"toca": acustica, "bpm": (98, 112), "escala": "mayor", "progs": ("0 5 9m 7", "0 7 5 5", "0 9m 5 7", "5 7 0 9m", "0 4m 5 7", "0add9 7 9m 5"), "mezcla": {"acordes": {"n": -9, "eq": ((250, -2, 1),)}, "arpegio": {"n": -15}, "bombo": {"n": -10}, "bajo": {"n": -11}}, "tinte": (-5, 0, 0, 0, -1), "usa": ("cuerda_pulsada", "contrabajo", "cajon_grave", "cajon_agudo", "cajon_suave", "palmas", "shaker", "campanas", "kalimba")},
    "curiosidad": {"toca": curiosidad, "bpm": (102, 116), "escala": "mayor", "arco": "crece", "progs": ("0 9m 5 7", "0 2 0 2", "0 4m 5 7", "0 5 2m 7", "9m 5 0 7", "0 10 5 0"), "mezcla": {"arpegio": {"n": -10, "sala": .22}, "bajo": {"n": -11}, "bombo": {"n": -13}, "acordes": {"n": -15}, "cuerdas": {"n": -18}}, "tinte": (-6, -1, 0, 0, -1), "usa": ("marimba", "contrabajo", "violines_pizz", "violas_pizz", "shaker", "violas", "violines", "campanas", "madera", "cajon_suave", "crotalo", "pandero_grave")},
    "suspense": {"toca": suspense, "bpm": (84, 98), "escala": "menor", "arco": "crece", "cada": 8, "cola": 2.6, "progs": ("0m 8 0m 1", "0m 0m 5m 7", "0m 8 5m 7", "0m 6dim 0m 8"), "mezcla": {"melodia": {"n": -11, "salon": .4, "eco": .3}, "acordes": {"n": -13, "salon": .3}, "colchon": {"n": -21}, "charles": {"n": -23, "sala": .2}, "graves": {"n": -13}, "arpegio": {"n": -17}}, "tinte": (1, 2, 0, -3, -4), "salon": 3.2, "usa": ("piano_suave", "chelos_tremolo", "violines_tremolo", "charles_pie", "pandero_grave", "frota", "copas", "gong", "plato_sube", "plato_sube_corto")},
    "orquesta": {"toca": orquesta, "bpm": (86, 100), "escala": "menor", "arco": "crece", "cola": 3.0, "tonos": (0, 2, 4, 5, 7, 9), "progs": ("0m 8 3 10", "0m 10 8 7", "0m 3 10 5", "0m 8 5m 7", "0m 0m 8 10"), "mezcla": {"cuerdas": {"n": -10}, "arpegio": {"n": -11, "salon": .25, "sala": .1, "eco": 0}, "melodia": {"n": -10, "salon": .4, "eco": 0}, "golpe": {"n": -7}, "colchon": {"n": -20}}, "tinte": (0, 1, 0, -2, -5), "salon": 3.0,
                 "usa": ("contrabajo_arco", "chelos", "chelos_fuerte", "violas_corto", "chelos_corto", "violines", "violines_fuerte", "trompa", "trombon", "trombon_corto", "bombo_orquesta", "pandero_grave", "timbales", "tom_grave", "platos", "caja_redoble", "piano_suave", "plato_sube", "plato_sube_corto")},
    "ambiente": {"toca": ambiente, "bpm": (58, 70), "escala": "mayor", "arco": "plano", "cada": 8, "cola": 3.4, "progs": ("0M9 5M9 9m9 7sus4", "0M9 4m7 5M9 5m6", "9m9 5M7 0M9 7sus4"), "mezcla": {"graves": {"n": -19}, "colchon": {"n": -11, "salon": .5}, "cuerdas": {"n": -17, "salon": .6}, "melodia": {"n": -12, "salon": .5, "eco": .35}, "acordes": {"n": -19, "salon": .6}}, "tinte": (-2, 1, 0, -4, -8), "salon": 4.5, "usa": ("piano_suave", "copas", "violines")},
    "house": {"toca": house, "bpm": (118, 126), "escala": "dorica", "progs": ("0m9 8M7 3M7 10", "0m7 5m7 8M7 7m7", "0m9 0m9 5m9 8M7", "0m7 3M7 8M7 10", "0m9 10 8M7 10"), "mezcla": {"bombo": {"n": -6}, "bajo": {"n": -10, "agacha": 8}, "colchon": {"agacha": 9, "n": -17}, "acordes": {"agacha": 5, "n": -12, "eco": .12}}, "tinte": (2, 1, 0, 0, 0), "usa": ("piano", "electrico", "shaker", "conga_aguda", "platos", "plato", "plato_sube", "plato_sube_corto")},
    "percusion": {"toca": percusion, "bpm": (118, 132), "escala": "frigia", "cada": 8, "tonos": (4, 5, 6, 7, 8, 9), "progs": ("0m 0m 0m 1", "0m 0m 3 1", "0m 0m 0m 10"), "mezcla": {"bajo": {"n": -10, "satura": 1.6, "agacha": 4}, "golpe": {"n": -9, "salon": .15}, "palma": {"n": -8, "sala": .3}, "caja": {"n": -12}}, "tinte": (1, 1, 0, 1, 0), "usa": ("bombo_orquesta", "palmas", "caja", "charles", "charles_pie", "freno", "yunque", "cencerro", "tom_agudo", "tom_grave", "platos", "platos_corto", "trombon_corto", "plato_sube", "plato_sube_corto")},
    "funk": {"toca": funk, "bpm": (102, 114), "escala": "dorica", "progs": ("0m7 5_9 0m7 5_9", "0m7 0m7 5_9 5_9", "0m7 10 5_9 5_9", "0m9 3 5_9 8M7"), "mezcla": {"bajo": {"n": -8, "agacha": 3}, "arpegio": {"n": -19, "eco": 0, "salon": .04}, "cuerdas": {"n": -13, "salon": .15, "sala": .2, "hp": 140}, "acordes": {"n": -15, "salon": .04}}, "tinte": (0, 0, 0, 1, 1), "usa": ("palmas", "charles", "charles_abierto", "cencerro", "conga_aguda", "conga_grave", "trompeta_corta", "trombon_corto", "marimba", "platos", "plato_sube_corto")},
    "latino": {"toca": latino, "bpm": (90, 102), "escala": "menor", "progs": ("0m 8 3 10", "0m 10 8 7", "0m 5m 8 7", "8 10 0m 0m"), "mezcla": {"bajo": {"agacha": 6}}, "tinte": (2, 1, 0, 0, 0), "usa": ("marimba", "guiro", "bongo_agudo", "bongo_grave", "tom_grave", "platos", "plato", "plato_sube", "plato_sube_corto")},
    "phonk": {"toca": phonk, "bpm": (148, 162), "escala": "frigia", "tonos": (4, 5, 6, 7, 8), "progs": ("0m 0m 1 0m", "0m 0m 8 1", "0m 10m 8 1"), "mezcla": {"bajo": {"n": -7, "satura": 2.2, "agacha": 5}, "melodia": {"n": -9, "eco": .08, "salon": .1, "satura": 1.4}, "bombo": {"n": -6, "satura": 1.5}}, "tinte": (4, 2, 0, 0, 0), "usa": ("platos", "plato_sube", "plato_sube_corto")},
}
# Para enseñarlos en la app
NOMBRES = {"trap": ("Trap", "Trap"), "lofi": ("Lo-fi", "Lo-fi"), "sintes": ("Sintetizadores", "Synths"), "piano": ("Piano", "Piano"), "acustica": ("Guitarra acústica", "Acoustic"), "curiosidad": ("Curiosidad", "Curious"), "suspense": ("Suspense", "Suspense"), "orquesta": ("Orquesta", "Orchestra"),
           "ambiente": ("Ambiente", "Ambient"), "house": ("House elegante", "Sleek house"), "percusion": ("Percusión", "Percussion"), "funk": ("Funk", "Funk"), "latino": ("Latino", "Latin"), "phonk": ("Phonk", "Phonk")}
