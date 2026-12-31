"""Tocar el montaje sin romperlo: partir, quitar un tramo, mover, recortar, añadir. Lo usan la línea de tiempo de la app, la edición por
texto y las órdenes de la IA; así lo que cuelga de cada plano (textos, sonidos, música) se mueve siempre igual.

    haz("V7", m, {"que": "corta", "t": 3.2}) → (montaje nuevo, lo que queda marcado)
"""
from __future__ import annotations

import copy
import re

from . import voz
from .comun import FPS, Fallo, codigo_de, extension

def con_plano() -> tuple[str, ...]:
    """Listas cuyos elementos pueden colgar de un plano con «plano»."""
    return ("elementos", "sonidos", "voces", *getattr(extension(), "CON_PLANO", ()))
MIN = 2 / FPS


def _listas(m: dict):
    for k in con_plano():
        if isinstance(m.get(k), list):
            yield m, k
    if isinstance(m.get("musica"), dict) and m["musica"].get("partes"):
        yield m["musica"], "partes"
    if isinstance(m.get("subtitulos"), dict) and m["subtitulos"].get("manual"):
        yield m["subtitulos"], "manual"


def _cuelgan(m: dict, plano, suelto) -> None:
    """Recoloca lo que va aparte: `plano(n, en)` → (n, en) o None; `suelto(en)` → en o None."""
    for d, k in _listas(m):
        sale = []
        for x in d[k]:
            if "plano" in x:
                r = plano(x["plano"], x.get("en", 0))
                if r is None:
                    continue
                x["plano"] = r[0]
                if "en" in x or r[1]:
                    x["en"] = round(r[1], 3)
            elif "al_decir" not in x:
                en = suelto(x.get("en", 0.0))
                if en is None:
                    continue
                x["en"] = round(max(0.0, en), 3)
            sale.append(x)
        d[k] = sale
    # `hasta_plano` es el final de ese plano: si se parte, el de su segunda mitad; si se quita, el de antes
    for x in [x for d, k in _listas(m) for x in d[k]] + [x for p in m["planos"] for x in p.get("piezas", [])]:
        if n := x.get("hasta_plano"):
            r = next((r for r in (plano(j, 1e9) for j in range(n, 0, -1)) if r), None)
            if r:
                x["hasta_plano"] = r[0]
            else:
                x.pop("hasta_plano")


class Mesa:
    """El montaje abierto, con sus tiempos."""

    def __init__(self, video: str, m: dict):
        from . import montar
        self.video, self.m = codigo_de(video), copy.deepcopy(m)
        self.montar = montar
        self.mide()

    def mide(self) -> None:
        self.c = self.montar.compone(self.video, self.m)
        self.t = self.c["planos"]
        self.resuelto = {tuple(e["o"]): e for e in self.c["elementos"] if e.get("o")}

    def plano_en(self, t: float) -> int:
        return max(0, next((i - 1 for i, p in enumerate(self.t) if p["en"] > t + 1e-6), len(self.t) - 1))

    # ------------------------------------------------ partir y quitar
    def corta(self, t: float, cerca: bool = False) -> int:
        """Parte el plano por el segundo t. Devuelve el número (desde 0) del que empieza ahí. Lo narrado se parte entre dos palabras."""
        i = self.plano_en(t)
        v, p = self.t[i], self.m["planos"][i]
        d = round((t - v["en"]) * FPS) / FPS
        if d < MIN:
            return i
        if v["fin"] - v["en"] - d < MIN:
            return i + 1
        q = copy.deepcopy(p)
        if p.get("narra"):
            texto, ws = self._dice(i)
            k = min(range(len(ws) + 1), key=lambda n: abs((ws[n]["en"] if n < len(ws) else v["fin"]) - t))
            if cerca and len(texto) > 1:
                k = max(1, min(len(texto) - 1, k))
            if not 0 < k < len(texto):
                return i if k == 0 else i + 1
            uno, dos = " ".join(texto[:k]), " ".join(texto[k:])
            p["narra"], q["narra"] = (dict(p["narra"], texto=uno), dict(p["narra"], texto=dos)) if isinstance(p["narra"], dict) else (uno, dos)
            d = ws[k]["en"] - v["en"] if k < len(ws) else d
        oye = v.get("oye") or v
        if "clip" in p and not p.get("congela"):
            x = round(float(self.montar.fuente(oye, d)), 3)
            r = p.get("velocidad") if isinstance(p.get("velocidad"), list) else None
            if r:  # cada mitad con su parte de la rampa
                y = [float(self.montar.recorre(r, d + e) - self.montar.recorre(r, d - e)) / 0.02 for e in (0.01,)][0]
                p["velocidad"], q["velocidad"] = [*[z for z in r if z[0] < d - 0.02], [round(d, 3), round(y, 3)]], [[0, round(y, 3)], *[[round(z[0] - d, 3), z[1]] for z in r if z[0] > d + 0.02]]
                for z in (p, q):
                    if len(z["velocidad"]) == 1:
                        z["velocidad"] = z["velocidad"][0][1]
                p["dura"], q["dura"] = round(d, 3), round(v["fin"] - v["en"] - d, 3)
                p.pop("a", None), q.pop("a", None)
            elif not p.get("narra"):
                p["a"], q["a"] = x, round(oye["a"], 3)
                p.pop("dura", None), q.pop("dura", None)
            if p.get("reves"):  # la primera mitad es el final del trozo
                p["de"], q["de"] = x, round(oye["de"], 3)
                if not r:
                    p["a"], q["a"] = round(oye["a"], 3), x
            else:
                q["de"] = x
            if isinstance(q.get("tapa"), dict) and "imagen" not in q["tapa"]:
                q["tapa"]["de"] = round(float(self.montar.fuente(v, d)), 3)
        elif not p.get("narra"):
            p["dura"], q["dura"] = round(d, 3), round(v["fin"] - v["en"] - d, 3)
            p.pop("pulsos", None), q.pop("pulsos", None)
        z = (p.get("encuadre") or {}).get("zoom")
        if isinstance(z, list) and len(z) == 2:
            medio = round(z[0] + (z[1] - z[0]) * d / (v["fin"] - v["en"]), 3)
            p["encuadre"]["zoom"], q["encuadre"]["zoom"] = [z[0], medio], [medio, z[1]]
        for k in ("entra", "espera"):
            q.pop(k, None)
        p.pop("respira", None)
        if isinstance(q.get("escena"), dict):
            q["escena"]["ya"] = True
        # las piezas, cada una con la mitad en la que sale
        piezas = p.pop("piezas", [])
        q.pop("piezas", None)
        a, b = [], []
        for j, e in enumerate(piezas):
            en = self.resuelto.get((i, j), {}).get("en", v["en"] + e.get("en", 0)) - v["en"]
            if en < d - 0.02:
                a.append(e)
            else:
                b.append(e if "al_decir" in e else dict(e, en=round(max(0.0, en - d), 3)))
        if a:
            p["piezas"] = a
        if b:
            q["piezas"] = b
        self.m["planos"].insert(i + 1, q)
        _cuelgan(self.m, lambda n, en: (n, en) if n < i + 1 or (n == i + 1 and en < d - 0.02) else (i + 2, max(0.0, en - d)) if n == i + 1 else (n + 1, en), lambda en: en)
        self.mide()
        return i + 1

    def fuera(self, planos: list[int]) -> None:
        """Quita planos enteros (desde 0)."""
        planos = sorted(set(planos))
        if len(planos) >= len(self.m["planos"]):
            raise Fallo("No se puede quitar todo: tiene que quedar algún plano")
        huecos = [(self.t[i]["en"], self.t[i]["fin"]) for i in planos]
        self.m["planos"] = [p for i, p in enumerate(self.m["planos"]) if i not in planos]

        def suelto(en):
            if any(a - 1e-3 <= en < b - 1e-3 for a, b in huecos):
                return None
            return en - sum(b - a for a, b in huecos if b <= en + 1e-3)
        _cuelgan(self.m, lambda n, en: None if n - 1 in planos else (n - sum(k < n - 1 for k in planos), en), suelto)
        self._sin_huerfanos()
        self.mide()

    def _sin_huerfanos(self) -> None:
        """Lo que salía «al decir» algo que ya no se dice se quita: si no, el montaje no se puede hacer."""
        for _ in range(60):
            try:
                self.montar.compone(self.video, self.m)
                return
            except Fallo as e:
                que = re.search(r"Nadie dice «(.+?)»", str(e))
                if not que:
                    raise
                que, n = que[1], 0
                grupos = [p["piezas"] for p in self.m["planos"] if p.get("piezas")] + [d[k] for d, k in _listas(self.m)]
                for g in grupos:
                    for x in list(g):
                        if str(x.get("al_decir", "")).partition("#")[0] == que:
                            g.remove(x)
                            n += 1
                        elif str(x.get("hasta_decir", "")).partition("#")[0] == que:
                            x.pop("hasta_decir")
                            x["dura"] = x.get("dura", 2.0)
                            n += 1
                        for y in x.values():  # los puntos de una lista
                            for z in y if isinstance(y, list) else []:
                                if isinstance(z, dict) and str(z.get("al_decir", "")).partition("#")[0] == que:
                                    z.pop("al_decir")
                                    n += 1
                if not n:
                    raise

    def _dice(self, i: int) -> tuple[list[str], list[dict]]:
        """Las palabras de un plano narrado, como están escritas y con su segundo."""
        v, x = self.t[i], self.m["planos"][i]["narra"]
        return voz.parte(x["texto"] if isinstance(x, dict) else x), [w for w in self.c["ws"] if w["de"][0] == "v" and v["en"] - 0.02 <= w["en"] < v["fin"] - 0.02]

    def quita_tramos(self, rangos: list) -> int:
        """Quita trozos del vídeo final [[de, a], …]. Es lo que hace borrar palabras o silencios. En lo narrado se quita del texto, y se vuelve a leer."""
        junta: list[list[float]] = []
        for a, b in sorted([float(a), float(b)] for a, b in rangos):
            if b - a < MIN:
                continue
            if junta and a <= junta[-1][1] + 0.02:
                junta[-1][1] = max(junta[-1][1], b)
            else:
                junta.append([a, b])
        for i, p in enumerate(self.m["planos"]):
            if p.get("narra"):
                texto, ws = self._dice(i)
                if fuera := {k for k, w in enumerate(ws[: len(texto)]) if any(a <= (w["en"] + w["fin"]) / 2 <= b for a, b in junta)}:
                    p["_fuera"] = sorted(fuera)
        for a, b in reversed(junta):
            for i in reversed(range(len(self.t))):
                v = self.t[i]
                x, y = max(a, v["en"]), min(b, v["fin"])
                if self.m["planos"][i].get("narra") or y - x < MIN:
                    continue
                k = self.corta(y) if y < v["fin"] - MIN else i + 1
                n = len(self.m["planos"])
                j = self.corta(x) if x > v["en"] + MIN else i
                self.fuera(list(range(j, k + len(self.m["planos"]) - n)))
        vacios = []
        for i, p in enumerate(self.m["planos"]):
            if (fuera := p.pop("_fuera", None)) is None:
                continue
            texto = voz.parte(p["narra"]["texto"] if isinstance(p["narra"], dict) else p["narra"])
            queda = [w for k, w in enumerate(texto) if k not in fuera]
            if not queda:
                vacios.append(i)
                continue
            fin = re.search(r"[.!?…]+$", texto[-1])
            if fin and not re.search(r"[.!?…]$", queda[-1]):
                queda[-1] = queda[-1].rstrip(",;:") + fin[0]
            if 0 in fuera and texto[0][:1].isupper():
                queda[0] = queda[0][:1].upper() + queda[0][1:]
            t = " ".join(queda)
            p["narra"] = dict(p["narra"], texto=t) if isinstance(p["narra"], dict) else t
        if vacios:
            self.fuera(vacios)
        else:
            self._sin_huerfanos()
            self.mide()
        return len(junta)

    # ------------------------------------------------ mover y recortar
    def mueve(self, i: int, a: int) -> int:
        """Lleva el plano i al hueco a (0 = el primero). Lo que cuelga de él va detrás."""
        n = len(self.m["planos"])
        if not 0 <= i < n:
            raise Fallo("Ese plano no existe")
        a = max(0, min(n, a))
        if a in (i, i + 1):
            return i
        antes = [(p["en"], p["fin"]) for p in self.t]
        orden = list(range(n))
        orden.pop(i)
        orden.insert(a - 1 if a > i else a, i)
        self.m["planos"] = [self.m["planos"][j] for j in orden]
        ini, x = {}, 0.0
        for j in orden:
            ini[j], x = x, x + antes[j][1] - antes[j][0]

        def suelto(en):
            j = next((k for k, (p, q) in enumerate(antes) if p - 1e-3 <= en < q - 1e-3), n - 1)
            return ini[j] + en - antes[j][0]
        _cuelgan(self.m, lambda k, en: (orden.index(k - 1) + 1, en), suelto)
        self.mide()
        return orden.index(i)

    def recorta(self, i: int, de: float | None = None, a: float | None = None, dura: float | None = None) -> None:
        """Alarga o acorta un plano: `de` y `a` en segundos del clip, `dura` si es una imagen o una escena."""
        p, v = self.m["planos"][i], self.t[i]
        oye = v.get("oye") or v
        if p.get("narra"):
            if dura is not None:  # la frase dura lo que dura; lo que se puede hacer es dejar más aire detrás
                p["respira"] = round(max(0.0, p.get("respira", 0) + dura - (v["fin"] - v["en"])), 3)
                if p["respira"] < 0.04:
                    p.pop("respira")
        elif isinstance(p.get("velocidad"), list):
            media, D = v["velocidad"], v["fin"] - v["en"]
            corre = ((de if de is not None else oye["de"]) - oye["de"]) / media
            p["dura"] = round(max(0.1, dura if dura is not None else D + ((a if a is not None else oye["a"]) - oye["a"]) / media - corre), 3)
            if de is not None:
                p["de"] = round(max(0.0, de), 3)
                p["velocidad"] = [[round(max(0.0, x - corre), 3), y] for x, y in p["velocidad"]]
            p.pop("a", None)
        elif "clip" in p and not p.get("congela"):
            tope = self.montar.medios.datos(oye["ruta"])["dura"]
            x = max(0.0, min(oye["a"] - 0.1, de)) if de is not None else oye["de"]
            y = min(tope, max(x + 0.1, a if a is not None else x + dura * oye.get("velocidad", 1) if dura is not None else oye["a"]))
            if de is not None and "tapa" in p and isinstance(p["tapa"], dict) and "imagen" not in p["tapa"]:
                p["tapa"]["de"] = round(max(0.0, v["de"] + (x - oye["de"]) / oye.get("velocidad", 1) * v.get("velocidad", 1)), 3)
            p["de"], p["a"] = round(x, 3), round(y, 3)
            p.pop("dura", None)
        else:
            d = dura if dura is not None else (v["fin"] - v["en"]) + ((a or 0) - (de or 0))
            p["dura"] = round(max(0.1, d), 3)
            p.pop("pulsos", None)
        antes, fin = v["fin"] - v["en"], v["fin"]
        self._al_dia(i, antes, fin)

    def _al_dia(self, i: int, antes: float, fin: float) -> None:
        """Después de cambiar lo que dura un plano: lo de detrás se corre y lo de dentro no se queda fuera."""
        self._sin_huerfanos()
        self.mide()
        d = self.t[i]["fin"] - self.t[i]["en"]
        for e in self.m["planos"][i].get("piezas", []):
            if "al_decir" not in e and e.get("en", 0) > d - 0.2:
                e["en"] = round(max(0.0, d - 0.6), 3)
        _cuelgan(self.m, lambda n, en: (n, min(en, max(0.0, d - 0.3)) if n == i + 1 else en), lambda en: en + d - antes if en >= fin - 1e-3 else en)
        self.mide()

    # ------------------------------------------------ añadir y cambiar
    def pon_plano(self, k: int, p: dict) -> int:
        k = max(0, min(len(self.m["planos"]), k))
        en = self.t[k]["en"] if k < len(self.t) else self.t[-1]["fin"] if self.t else 0.0
        self.m["planos"].insert(k, p)
        planos = self.montar.compone(self.video, {**self.m, "elementos": [], "sonidos": [], "voces": [], "musica": False, "planos": [{a: b for a, b in x.items() if a != "piezas"} for x in self.m["planos"]]})["planos"]
        d = planos[k]["fin"] - planos[k]["en"]
        _cuelgan(self.m, lambda n, e: (n + 1 if n > k else n, e), lambda e: e + d if e >= en - 1e-3 and k < len(self.t) else e)
        self.mide()
        return k

    def pon_pieza(self, t: float, e: dict) -> list[int]:
        """Cuelga una pieza del plano que está en el segundo t. Devuelve su sitio: [plano, pieza]."""
        i = self.plano_en(t)
        en = round(max(0.0, t - self.t[i]["en"]), 3)
        ps = self.m["planos"][i].setdefault("piezas", [])
        ps.append({"tipo": e["tipo"], **({} if "al_decir" in e else {"en": en}), **{k: v for k, v in e.items() if k != "tipo"}})
        self.mide()
        return [i, len(ps) - 1]

    def _lista(self, o: list[int]) -> list:
        ps = self.m.get("elementos", []) if o[0] < 0 else self.m["planos"][o[0]].get("piezas", [])
        if not 0 <= o[1] < len(ps):
            raise Fallo("Esa pieza ya no está")
        return ps

    def lleva_pieza(self, o: list[int], en: float, dura: float | None = None) -> list[int]:
        """Pone una pieza en el segundo `en` del vídeo (y, si se dice, con otra duración)."""
        ps = self._lista(o)
        e = ps[o[1]]
        ya = self.resuelto.get(tuple(o), {})
        if dura is not None:
            e["dura"] = round(max(0.1, dura), 3)
            e.pop("hasta_decir", None), e.pop("hasta_plano", None)
        if abs(en - ya.get("en", -1)) < 1e-3:
            self.mide()
            return o
        e.pop("al_decir", None), e.pop("adelanta", None)
        if o[0] < 0:
            if "plano" in e:
                e["plano"] = self.plano_en(en) + 1
                e["en"] = round(max(0.0, en - self.t[e["plano"] - 1]["en"]), 3)
            else:
                e["en"] = round(max(0.0, en), 3)
        else:
            i = self.plano_en(en)
            if i != o[0]:
                ps.pop(o[1])
                if not ps:
                    self.m["planos"][o[0]].pop("piezas")
                self.m["planos"][i].setdefault("piezas", []).append(e)
                o = [i, len(self.m["planos"][i]["piezas"]) - 1]
            e["en"] = round(max(0.0, en - self.t[i]["en"]), 3)
        self.mide()
        return o

    def quita_pieza(self, o: list[int]) -> None:
        ps = self._lista(o)
        ps.pop(o[1])
        if not ps:
            (self.m if o[0] < 0 else self.m["planos"][o[0]]).pop("elementos" if o[0] < 0 else "piezas")
        self.mide()

    def cambia(self, ruta: list, cambios: dict) -> None:
        """Cambia valores en cualquier sitio: ruta ["planos", 2, "encuadre"], cambios {"zoom": 1.2, "x": null}. null lo quita."""
        x, pila = self.m, []
        for k in ruta:
            pila.append((x, k))
            if isinstance(x, list):
                if not (isinstance(k, int) and 0 <= k < len(x)):
                    raise Fallo("Eso ya no está en el montaje")
                x = x[k]
            else:
                if not isinstance(x.get(k), (dict, list)):
                    x[k] = {} if x.get(k) in (None, True, False) else {"tipo": x[k]} if k == "entra" else {"id": x[k]} if k == "estilo" else {"texto": x[k]} if k == "narra" else {"genero": x[k]} if k == "musica" else {"fondo": x[k]} if k == "persona" else {"voz": x[k]} if k == "narracion" else {"tipo": x[k]}
                x = x[k]
        for k, v in cambios.items():
            if v is None:
                x.pop(k, None)
            else:
                x[k] = v
        for padre, k in reversed(pila):  # no dejar cajones vacíos
            if isinstance(padre, dict) and padre.get(k) == {} and k not in ("musica",):
                padre.pop(k)
            else:
                break
        i = ruta[1] if len(ruta) > 1 and ruta[0] == "planos" else None
        if i is not None and i < len(self.t):
            self._al_dia(i, self.t[i]["fin"] - self.t[i]["en"], self.t[i]["fin"])
        else:
            self._sin_huerfanos()
            self.mide()


def haz(video: str, m: dict, op: dict) -> tuple[dict, object]:
    """Una operación de la app. Devuelve el montaje cambiado y lo que tiene que quedar marcado."""
    x, que, marca = Mesa(video, m), op.get("que"), op.get("marca")
    if que == "corta":
        n = len(x.m["planos"])
        i = x.corta(float(op["t"]), True)
        if len(x.m["planos"]) == n:
            raise Fallo("Pon el cursor en mitad de un plano para partirlo")
        marca = {"pista": "planos", "i": i}
    elif que == "tramos":
        x.quita_tramos(op["rangos"])
        marca = None
    elif que == "fuera":
        x.fuera([int(i) for i in op["planos"]])
        marca = None
    elif que == "mueve":
        marca = {"pista": "planos", "i": x.mueve(int(op["i"]), int(op["a"]))}
    elif que == "recorta":
        x.recorta(int(op["i"]), op.get("de"), op.get("a"), op.get("dura"))
    elif que == "plano":
        marca = {"pista": "planos", "i": x.pon_plano(int(op["k"]), op["plano"])}
    elif que == "copia":
        marca = {"pista": "planos", "i": x.pon_plano(int(op["i"]) + 1, copy.deepcopy({k: v for k, v in x.m["planos"][int(op["i"])].items() if k != "entra"}))}
    elif que == "pieza":
        marca = {"pista": "piezas", "o": x.pon_pieza(float(op["t"]), op["pieza"])}
    elif que == "lleva":
        marca = {"pista": "piezas", "o": x.lleva_pieza(op["o"], float(op["en"]), op.get("dura"))}
    elif que == "sin_pieza":
        x.quita_pieza(op["o"])
        marca = None
    elif que == "cambia":
        x.cambia(op["ruta"], op["cambios"])
    elif que == "lista":  # sonidos y voces: poner, quitar
        l = x.m.setdefault(op["donde"], [])
        if op["donde"] not in con_plano():
            raise Fallo("Ahí no se puede")
        if "i" in op:
            l.pop(int(op["i"]))
            marca = None
        else:
            i = x.plano_en(float(op["t"]))
            l.append({**op["pon"], "plano": i + 1, "en": round(max(0.0, float(op["t"]) - x.t[i]["en"]), 3)})
            marca = {"pista": op["donde"], "i": len(l) - 1}
        if not l:
            x.m.pop(op["donde"])
        x.mide()
    elif que == "coloca":  # mover un sonido o una voz
        e = x.m[op["donde"]][int(op["i"])]
        e.pop("al_decir", None)
        i = x.plano_en(float(op["en"]))
        e |= {"plano": i + 1, "en": round(max(0.0, float(op["en"]) - x.t[i]["en"]), 3)}
        x.mide()
    else:
        raise Fallo(f"No sé hacer «{que}»")
    return x.m, marca
