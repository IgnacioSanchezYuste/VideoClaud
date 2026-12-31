"""Comprueba que todo lo que nombran los estilos existe (sonidos, música, voz, transiciones, fondos), que el código vale para
Python 3.10, el más viejo con el que se instala, que un plano sin subtítulos no los lleva, que las piezas acaban en los cortes y que
al cambiar una animación hecha a medida el vídeo deja de estar al día.
Sin salida = todo bien."""
import io
import os
import re
import subprocess
import sys
import tempfile
import threading
import token
import tokenize
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import canal, comun, efectos, ejemplo, entrega, estilos, marcaweb, montar, musica, toques, voz  # noqa: E402
from estudio import piloto  # noqa: E402
from nucleo.comun import APP, lee  # noqa: E402


def de_python_nuevo() -> list[str]:
    """Las f-strings con otras comillas iguales dentro, que hasta Python 3.12 no se podían escribir. Solo lo ve un Python nuevo."""
    sale = []
    for p in sorted((APP / "editor").rglob("*.py")) if hasattr(token, "FSTRING_START") else []:
        dentro: list[str] = []
        for t in tokenize.generate_tokens(io.StringIO(p.read_text("utf-8")).readline):
            q = t.string.lstrip("rRbBfFuU")
            q = q[:3] if q[:3] in ('"""', "'''") else q[:1]
            if t.type in (token.STRING, token.FSTRING_START) and (q in dentro or (dentro and "\\" in t.string)):
                sale.append(f"{p.relative_to(APP)}:{t.start[0]}: esa f-string no vale en Python 3.10")
            if t.type == token.FSTRING_START:
                dentro.append(q)
            elif t.type == token.FSTRING_END:
                dentro.pop()
    return sale


def fallos() -> list[str]:
    sale, hay = [], {*efectos.catalogo(), *efectos.ALIAS}
    piezas = lee(APP / "editor/capa/piezas/catalogo.json")
    for donde, mapa in (("ALIAS", {k: [v] for k, v in efectos.ALIAS.items()}), ("TRANSICION", efectos.TRANSICION), ("PIEZA", efectos.PIEZA)):
        sale += [f"efectos.{donde}: {k} → «{v[0]}» no existe" for k, v in mapa.items() if v[0] not in hay]
    en = lee(APP / "editor/capa/piezas/ayudas.en.json")  # lo que se lee al pasar por encima de un campo, en inglés
    campos = [t for k, x in piezas.items() if k[0] != "_" for t in x["campos"].values()] + list(piezas["_comunes"].values())
    sale += [f"catálogo: sin traducir al inglés, «{a}» (va en ayudas.en.json)" for a in dict.fromkeys(t.partition(" ")[2] for t in campos) if a and not en.get(a)]
    for d in sorted((APP / "editor/estilos").iterdir()):
        e = lee(d / "estilo.json")
        if not e:
            continue
        sale += [f"{d.name}: sonido «{v[0]}» ({k}) no existe" for k, v in e.get("efectos", {}).items() if v[0] not in hay]
        sale += [f"{d.name}: la pieza «{k}» de efectos no existe" for k in e.get("efectos", {}) if k not in piezas and k not in montar.TRANSICIONES]
        sale += [f"{d.name}: transición «{v}» ({k}) no existe" for k, v in e.get("transicion", {}).items() if v not in montar.TRANSICIONES and v != "corte"]
        if (g := e.get("musica", {}).get("genero")) not in musica.GENEROS:
            sale.append(f"{d.name}: música «{g}» no existe")
        if e.get("voz") not in voz.VOCES:
            sale.append(f"{d.name}: voz «{e.get('voz')}» no existe")
        for p in e.get("paletas", {}) or [None]:
            estilos.resuelve({"id": d.name, **({"paleta": p} if p else {})}, {})
    return sale


def callado() -> list[str]:
    """Lo que se narra en un plano con «subtitulos: false» se oye y no se lee, aunque la frase siga en el siguiente."""
    planos = [{"n": 1, "en": 0, "fin": 2, "subtitulos": False}, {"n": 2, "en": 2, "fin": 4}]
    palabras = [{"t": t, "en": 1 + i, "fin": 1.8 + i} for i, t in enumerate(("uno", "dos", "tres", "cuatro"))]
    m = {"_narracion": [{"plano": 0, "dentro": 0, "de": 1, "a": 5, "palabras": palabras}]}
    voces = voz.coloca(m, planos)
    ws = montar.dicho([], voces, [])
    lee_ = " ".join(w["t"] for g in montar.subtitulos(m, planos, ws, voces, [], estilos.resuelve({"id": "atlas"}, {})) for w in g["palabras"])
    return [] if len(ws) == 4 and lee_ == "tres cuatro" else [f"subtítulos: con «false» en el primer plano se lee «{lee_}» y debía leerse «tres cuatro»"]


def cortes() -> list[str]:
    """Una pieza no se va dos décimas antes de un corte (se ve un hueco), y la que sigue hasta otro plano lo sigue haciendo al partir, quitar o mover planos."""
    planos = [{"n": i + 1, "en": x, "fin": y} for i, (x, y) in enumerate([(0, 2), (2, 4), (4, 4.2), (4.2, 4.4), (4.4, 7)])]
    casos = [({"en": 0.5, "dura": 3.3}, 4), ({"en": 0.5, "dura": 3.6}, 4), ({"en": 0.5, "dura": 3.7}, 4.2), ({"en": 0.5, "dura": 3.0}, 3.5), ({"plano": 1, "hasta_plano": 2}, 4), ({"plano": 1, "en": 0.5, "hasta_plano": 5}, 7), ({"plano": 5, "hasta_plano": 1}, 7)]
    mal = [f"situa: {e} acaba en {fin:g} y debía acabar en {bien}" for e, bien, fin in ((e, bien, (lambda r: r["en"] + r["dura"])(montar.situa(e, planos, 7))) for e, bien in casos) if abs(fin - bien) > 1e-3]
    # Los subtítulos, igual: entran y salen con el corte si les cae cerca, sin comerse la última palabra
    for (en, fin, ultima), bien in (((1, 2.1, 1.7), (1, 2)), ((1, 1.85, 1.5), (1, 2)), ((2.15, 3, 2.6), (2, 3)), ((1.93, 3, 2.6), (2, 3)), ((1, 2.2, 1.97), (1, 2.2)), ((1, 2.4, 1.7), (1, 2.4)), ((3, 4.35, 3.6), (3, 4.4))):
        g = {"en": en, "fin": fin, "palabras": [{"en": en}, {"en": ultima}]}
        montar._a_los_cortes([g], [p["en"] for p in planos[1:]])
        if (g["en"], g["fin"]) != bien:
            mal.append(f"subtítulos: de {en} a {fin} queda de {g['en']} a {g['fin']} y debía quedar de {bien[0]} a {bien[1]}")
    parte, quita, lleva = (lambda n, en: (n, en) if n < 2 or (n == 2 and en < 1) else (n + 1, en)), (lambda n, en: None if n == 2 else (n - (n > 2), en)), (lambda n, en: ({1: 2, 2: 3, 3: 1}[n], en))
    for que, f, bien in (("partir", parte, 3), ("quitar", quita, 1), ("mover", lleva, 3)):
        m = {"planos": [{}, {}, {}], "elementos": [{"tipo": "titular", "plano": 1, "hasta_plano": 2}]}
        toques._cuelgan(m, f, lambda en: en)
        if m["elementos"][0]["hasta_plano"] != bien:
            mal.append(f"toques: al {que} un plano, hasta_plano queda en {m['elementos'][0]['hasta_plano']} y debía quedar en {bien}")
    return mal


def a_medida() -> list[str]:
    """Una animación hecha a medida va en su archivo: si cambia, el vídeo deja de estar al día y la vista previa la vuelve a pedir."""
    mal = []
    with tempfile.TemporaryDirectory() as d:
        comun.usa(Path(d), "prueba")
        canal.abre_canal("prueba", nuevo=True)
        v = canal.nuevo("Uno", encargo={"formato": "9:16"})
        suya, del_canal, m = comun.carpeta(v) / "escenas/giro.js", comun.sitio().raiz / "marca/piezas/salto.js", {"estilo": "charla", "planos": [{"escena": {"tipo": "giro"}, "dura": 2}]}
        for f, n in ((suya, "giro"), (del_canal, "salto")):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"export default {{ {n}: (e, ctx) => ({{ n: ctx.nodo() }}) }}", "utf-8")
        comun.escribe(comun.carpeta(v) / "montaje.json", m)
        direcciones = lambda: montar.datos_capa(montar.compone(v), 540, 960)["modulos"]
        antes, estas = comun.sello(m, v), direcciones()
        for que, cambia, bien in (("un título nuevo", lambda: m.update(titulo="Otro"), True), ("una animación del canal que no usa", lambda: del_canal.write_text(del_canal.read_text("utf-8") + "// otra", "utf-8"), True),
                                  ("su animación", lambda: (suya.write_text(suya.read_text("utf-8") + "// otra", "utf-8"), os.utime(suya, (1, 1))), False)):
            cambia()
            if comun.vale(antes, m, v) != bien:
                mal.append(f"a medida: al cambiar {que}, el vídeo {'ya no vale' if bien else 'sigue contando como al día'}")
        if direcciones() == estas:
            mal.append("a medida: la vista previa no vuelve a pedir una animación que ha cambiado")
        if not comun.vale(comun.sello(m), m, v):
            mal.append("a medida: un vídeo entregado con una versión anterior deja de valer")
        # Con voz de IA, o cortado al ritmo de la música, las duraciones se calculan al montar: el vídeo recién hecho tiene que contar como al día
        habla, voz.habla = voz.habla, lambda *a, **k: {"ruta": suya, "dura": 1.0, "palabras": [{"t": "Hola", "en": 0.1, "fin": 0.6}]}
        for que, plano in (("con voz de IA", {"narra": "Hola."}), ("cortado al ritmo", {"pulsos": 2}), ("normal", {"dura": 2})):
            m = {"estilo": "charla", "planos": [{"escena": {"tipo": "fondo"}, **plano}, {"escena": {"tipo": "fondo"}, "entra": "fuerte", **plano}]}
            comun.escribe(comun.carpeta(v) / "montaje.json", m)
            if not comun.vale(montar.compone(v)["sello"], m, v):
                mal.append(f"al día: un vídeo {que} recién hecho cuenta como anticuado")
        voz.habla = habla
        # Y si cambias un clip por otro con el mismo nombre, se entera
        foto, obra, m = comun.carpeta(v) / "clips/uno.jpg", comun.sitio().obra(v), {"estilo": "charla", "planos": [{"imagen": "uno.jpg", "dura": 2}]}
        foto.parent.mkdir(exist_ok=True), obra.mkdir(parents=True, exist_ok=True), foto.write_bytes(b"x" * 10), comun.escribe(comun.carpeta(v) / "montaje.json", m), (obra / f"{v}.mp4").write_bytes(b"x")
        comun.escribe(obra / "linea.json", {"de": comun.sello(m, v)}), comun.escribe(obra / "final.json", {"de": comun.sello(m, v), "marca": montar.sello_marca(m), "pesan": comun.pesan(m, v)})
        antes = montar.fresco(v)
        foto.write_bytes(b"x" * 20)
        if not antes or montar.fresco(v):
            mal.append(f"al día: {'no se entera de que un clip es otro' if antes else 'un vídeo recién hecho cuenta como anticuado'}")
        foto.unlink(), (obra / f"{v}.mp4").unlink()
        # Y si cambias algo de tu marca que sale en un vídeo ya hecho, se te ofrece hacerlo de nuevo; si no sale, no
        for estilo, piezas, cambios, bien in (("cine", [], {"color": "#ff0000"}, False), ({"id": "cine", "color_marca": True}, [], {"color": "#00aa55"}, True), ("charla", [], {"web": "una.es"}, False), ("charla", [{"tipo": "marca_agua"}], {"web": "otra.es"}, True)):
            m = {"estilo": estilo, "planos": [{"escena": {"tipo": "fondo"}, "dura": 2, "piezas": piezas}]}
            comun.escribe(comun.carpeta(v) / "montaje.json", m)
            comun.escribe(comun.sitio().obra(v) / "final.json", {"de": comun.sello(m, v), "marca": montar.sello_marca(m)})
            canal.guarda_marca(cambios)
            if entrega.otra_marca(v) != bien:
                mal.append(f"marca: con {estilo} y {piezas or 'nada suyo'}, al cambiar {cambios} {'no se ofrece' if bien else 'se ofrece'} hacerlo de nuevo")
    return mal


def de_ejemplo() -> list[str]:
    """El ejemplo de cada estilo se abre también en un canal recién creado, con todo lo que nombra."""
    mal = []
    for e in sorted(f.parent.name for f in (APP / "editor/estilos").glob("*/guia.md")):
        with tempfile.TemporaryDirectory() as d:
            comun.usa(Path(d), "prueba")
            canal.abre_canal("prueba", nuevo=True)
            try:
                v = ejemplo.crea(e)
                for n in set(re.findall(r'"([^"]+\.(?:mp4|glb|jpg|png|wav|mp3))"', (comun.carpeta(v) / "montaje.json").read_text("utf-8"))):
                    comun.busca(v, n)
            except Exception as x:
                mal.append(f"ejemplo de {e}: {type(x).__name__} {x}"[:240])
    return mal


WEB = {"/": (200, "text/html", """<title>Herramientas para carpinteros a buen precio | 127 0 0</title><meta name=theme-color content="#E4572E">
<link rel=stylesheet href=/e.css><img class=logo src=/logo.svg><a href="https://luckfox.com/image">x</a><a href="https://www.facebook.com/profile.php?id=1">f</a>
<a href="https://x.com/share?u=1">c</a><a href="https://x.com/carpinteros">x</a><a href="https://www.instagram.com/taller.uno/">i</a>"""),
       "/e.css": (200, "text/css", ":root{--color-primary:#1D7874}"), "/logo.svg": (200, "image/svg+xml", '<svg xmlns="http://www.w3.org/2000/svg"><path fill="#E4572E" d="M0 0h9v9z"/></svg>')}


def de_su_web() -> list[str]:
    """La marca sale de su web: el nombre, los colores, el logo y sus redes de verdad, no un botón de compartir ni otra dirección que acaba igual."""
    class Web(BaseHTTPRequestHandler):
        def do_GET(self):
            n, tipo, cuerpo = WEB.get(self.path, (404, "text/plain", ""))
            self.send_response(n), self.send_header("Content-Type", tipo), self.end_headers(), self.wfile.write(cuerpo.encode())

        def log_message(self, *a):
            pass
    s = ThreadingHTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as d:
        comun.usa(Path(d), "prueba")
        canal.abre_canal("prueba", nuevo=True)
        try:
            r, sale = marcaweb.mira(f"http://127.0.0.1:{s.server_port}/"), []
            if r["redes"] != {"twitter": "carpinteros", "instagram": "taller.uno"} or r["colores"][:2] != ["#e4572e", "#1d7874"] or len(r["logos"]) != 1:
                sale.append(f"de su web saca mal la marca: {r}")
        finally:
            s.shutdown()
        try:
            marcaweb.mira(f"http://127.0.0.1:{s.server_port + 1}/nada")
            sale.append("una web que no abre no lo dice")
        except comun.Fallo as e:
            if "urlopen" in str(e) or "Errno" in str(e):
                sale.append(f"lo que dice cuando una web no abre no hay quien lo entienda: {e}")
    return sale


def de_la_copia() -> list[str]:
    """La copia en GitHub: con un archivo de más de 100 MB dentro lo rechaza todo. Se queda fuera él, se dice una vez y lo demás se guarda."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", d + "/nube"], check=True)
        comun.usa(Path(d) / "taller", "prueba")
        canal.abre_canal("prueba", nuevo=True)
        antes, piloto.ajustes_ordenador = piloto.ajustes_ordenador, lambda: {"copia_prueba": d + "/nube"}
        raiz, dicen = comun.sitio().raiz, []
        try:
            for i in range(4):  # la primera vez aún no hay nada guardado; el [2] se guarda cuando es pequeño, y luego crece
                with (raiz / "marca" / f"grande [{min(i, 2)}] #1.bin").open("ab") as f:
                    f.truncate(1 if i == 2 else 101 << 20)
                (raiz / "marca" / f"nota {i}.txt").write_text(str(i), "utf-8")
                dicen += [piloto.copia(), piloto.copia()]
        finally:
            piloto.ajustes_ordenador = antes
        hay = subprocess.run(["git", "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "main"], cwd=d + "/nube", capture_output=True, text=True).stdout
        if [bool(x and "100 MB" in x) for x in dicen] != [True, False, True, False, False, False, True, True] or [x for x in ("nota 0", "nota 1", "nota 2", "nota 3", "grande [0]", "grande [1]", "grande [2]") if x in hay] != ["nota 0", "nota 1", "nota 2", "nota 3", "grande [2]"]:
            return [f"la copia no se arregla con un archivo enorme: {dicen} {hay.split()}"]
    return []


if __name__ == "__main__":
    f = fallos() + de_python_nuevo() + callado() + cortes() + a_medida() + de_ejemplo() + de_su_web() + de_la_copia()
    print("\n".join(f))
    sys.exit(bool(f))
