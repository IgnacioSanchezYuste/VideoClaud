"""Clips como los que salen de un móvil: con temblor, con los fotogramas a destiempo y en una carpeta de nombre difícil. Y vídeos sin clips.
Uso: moviles.py    (medio minuto; monta un vídeo corto en una carpeta de usar y tirar)"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np  # noqa: E402
from nucleo import camara, canal, comun, habla, medios, montar, pulso  # noqa: E402
from nucleo.comun import APP, FPS, carpeta, corre, escribe, ffmpeg  # noqa: E402
from PIL import Image  # noqa: E402

BANCO = APP / "editor/banco/muestras"


def tiembla(de: Path, a: Path, fuerza: float = 0.012) -> None:
    """El mismo clip, movido como si alguien lo sujetara con la mano."""
    d = medios.datos(de)
    W, H, n, r = d["ancho"], d["alto"], int(4.4 * d["fps"]), np.random.default_rng(3)
    def mano(t):
        x, y = (camara._suaviza(r.normal(size=n), s) for s in (4, 1.2))
        return t * (x / x.std() + 0.35 * y / y.std())
    x, y, g, esq = mano(fuerza * W), mano(fuerza * W), mano(fuerza * 0.7), []
    for i, (u, v) in enumerate(((0, 0), (W, 0), (0, H), (W, H))):
        p, q = (u - W / 2) / 1.2, (v - H / 2) / 1.2
        esq.append(f"x{i}='{camara.tramos(W / 2 + x + np.cos(g) * p - np.sin(g) * q, .05, 1)}':y{i}='{camara.tramos(H / 2 + y + np.sin(g) * p + np.cos(g) * q, .05, 1)}'")
    ffmpeg("-ss", 0.3, "-t", 4, "-i", de, "-filter_complex", f"[0]perspective={':'.join(esq)}:sense=source:eval=frame,format=yuv420p[v]", "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, a)


def temblor(p: Path, de: float, dura: float) -> float:
    """Cuánto cambia de rumbo la imagen de un fotograma a otro, en píxeles de un vídeo de 1080 de ancho."""
    d = medios.datos(p)
    w, h = (round(d[k] * 384 / max(d["ancho"], d["alto"]) / 2) * 2 for k in ("ancho", "alto"))
    x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-ss", de, "-t", dura, "-i", p, "-vf", f"scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, h, w)
    s = pulso._saltos(x)[1:, :2] / w * 1080
    return float(np.sqrt((np.diff(s, axis=0) ** 2).sum(1).mean()))


def main() -> int:
    base = Path(tempfile.mkdtemp())
    d, mal = base / ("Vídeos de l'Ana, [2026]; verano" + ("" if sys.platform == "win32" else " a:b")), 0

    def di(bien: bool, que: str) -> None:
        nonlocal mal
        print(("✓ " if bien else "✗ ") + que)
        mal += not bien

    try:
        d.mkdir()
        comun.usa(d, "moviles")
        canal.abre_canal("moviles", nuevo=True)
        v = canal.nuevo("Clips de móvil")
        en = carpeta(v)
        tiembla(BANCO / "puente.mp4", en / "tiembla.mp4")
        # Los Android guardan los fotogramas cuando pueden: unos más juntos y otros más separados
        ffmpeg("-t", 4, "-i", BANCO / "noche.mp4", "-vf", "select='not(eq(mod(n,7),3)+eq(mod(n,11),5))'", "-fps_mode", "vfr", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", 18, en / "destiempo.mp4")
        ancho = {"encuadre": {"zoom": 1, "x": 0.5}, "audio": False, "look": False}
        escribe(en / "montaje.json", {"id": v, "titulo": "Clips de móvil", "estilo": "impacto", "formato": "16:9", "look": {"grano": 0}, "subtitulos": False, "musica": False, "efectos": False, "planos": [
            {"clip": "tiembla.mp4", "de": 0.2, "a": 2.7, **ancho}, {"clip": "tiembla.mp4", "de": 0.2, "a": 2.7, "estabilizar": True, **ancho}, {"clip": "destiempo.mp4", "de": 0.5, "a": 2.5, **ancho}, {"clip": "tiembla.mp4", "de": 0.2, "a": 1.4, "velocidad": 0.5, "estabilizar": True, **ancho}]})
        f = montar.monta(v, rapido=True)
        ps = comun.lee(comun.sitio().obra(v) / "linea.json")["planos"]
        a, b = (temblor(f, p["en"] + 0.1, 2.2) for p in ps[:2])
        di(b < a / 5, f"el temblor se va: {a:.1f} píxeles por fotograma antes, {b:.1f} después")
        z = pulso.camino(en / "tiembla.mp4", 0.2, 2.62)["z"]
        di(z <= pulso.TOPE, f"y solo hay que acercar la imagen un {(z - 1) * 100:.0f} %")
        n = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(f)], capture_output=True, text=True, check=True).stdout.strip().strip(","))
        di(abs(n / FPS - ps[-1]["fin"]) < 0.05, f"dura lo que tiene que durar: {n / FPS:.2f} s y debía {ps[-1]['fin']:.2f} s")
        x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-ss", ps[2]["en"] + 0.1, "-t", 1.7, "-i", f, "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, 54 * 96).astype(float)
        s = np.abs(np.diff(x, axis=0)).mean(1)
        di(s.max() < 14 and np.median(s) > 1, f"un clip con los fotogramas a destiempo va seguido, sin parones ni saltos: de {s.min():.1f} a {s.max():.1f}")
        # Un título por detrás de la persona que entra a mitad de plano: su silueta junta un trozo negro y otro recortado, y al lado hay una foto
        ffmpeg("-ss", 1, "-i", BANCO / "puente.mp4", "-frames:v", 1, "-vf", f"scale={medios.EN_JPG}", en / "foto.jpg")
        shutil.copy(BANCO / "cohete.mp4", en)  # va a 24 y dura 3,5 s: se acaba antes que la transición
        corto = {"clip": "tiembla.mp4", "de": 0.2, "a": 2.2, "audio": False}
        escribe(en / "montaje.json", comun.lee(en / "montaje.json") | {"planos": [corto, {"imagen": "foto.jpg", "dura": 1}, {"clip": "cohete.mp4", "de": 2.4, "a": 3.4, "velocidad": 0.9, "audio": False}, {"imagen": "foto.jpg", "dura": 1, "entra": {"tipo": "fundido", "dura": 0.7}}], "elementos": [{"tipo": "titular", "texto": "Detrás", "detras": True, "en": 1.2, "dura": 0.6}]})
        montar.monta(v, rapido=True)
        obra, que = comun.sitio().obra(v), "pix_fmt,width,height,color_range,color_space,color_primaries,color_transfer,chroma_location"
        clases = {x: {l.strip(",") for l in corre(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", f"frame={que}", "-of", "csv=p=0", x]).stdout.decode().split()} for x in (*(obra / "cache").glob("*.mp4"), *obra.glob("base*.mp4"))}
        raros = [x.name for x, y in clases.items() if len(y) > 1]
        di(any(x.name[0] == "m" for x in clases) and not raros, "cada archivo a medio hacer lleva un solo tipo de fotograma" + (f": no {', '.join(raros)}" if raros else ""))  # si no, los ffmpeg nuevos pierden la cuenta
        vienen = {x.name: sum(1 for l in corre(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts", "-of", "csv=p=0", x]).stdout.split() if l) for x in (obra / "cache").glob("r_*.mp4")}
        di(vienen and set(vienen.values()) == {21}, f"a la imagen que se va no le falta nada aunque su clip se acabe antes: {sorted(vienen.values())} de 21 fotogramas")
        # La IA pide fotos de varios sitios mientras la app pide las suyas y se monta el vídeo
        def mira(ts):
            r = subprocess.run([sys.executable, APP / "editor/vc.py", "--taller", d, "--canal", "moviles", "foto", v, *map(str, ts)], capture_output=True, encoding="utf-8")
            return comun.sitio().raiz / r.stdout.rpartition(": ")[2].strip() if not r.returncode else r.stderr[-300:]
        pide = [[0.3, 1.5], [2.2, 2.8], [3.2, 4.1]]
        solas = [Path(mira(ts)).read_bytes() for ts in pide]
        with ThreadPoolExecutor(5) as ex:
            van, app, otro = [ex.submit(mira, ts) for ts in pide], ex.submit(montar.foto, v, [0.5, 3.8], donde="dibujos_"), ex.submit(montar.monta, v, True)
            juntas = [x.result() for x in van]
            bien = len(app.result()) == 2 and all(x.exists() for x in app.result()) and otro.result().exists()
        di(bien and all(isinstance(x, Path) and x.read_bytes() == y for x, y in zip(juntas, solas)), f"la IA y la app miran a la vez sin pisarse{next((': ' + x for x in juntas if isinstance(x, str)), '')}")
        # Sin haber grabado nada, solo con el producto en 3D: sale un vídeo entero, y ni el título ni lo que se pide al final lo pisan
        for forma, estilo in (("9:16", "senal"), ("16:9", "bruto")):  # en el primero la letra ocupa muchos renglones
            q = canal.nuevo("Botella de acero", encargo={"formato": forma, "cta": "Pídela en la web con envío gratis y devolución en treinta días"})
            shutil.copy(BANCO / "botella.glb", carpeta(q) / "clips")
            m, pisa = habla.primer_corte(q, estilo), []
            ultimo = montar.compone(q, m)["planos"][-1]

            def pinta(cosa, letra):
                escribe(carpeta(q) / "montaje.json", m | {"planos": [p | {"escena": p["escena"] | {"variante": {"todo": cosa}}, "piezas": [z | {"color": letra, "texto": z["texto"].replace("*", "")} for z in p.get("piezas", [])]} for p in m["planos"]]})
                return [np.asarray(Image.open(f).convert("RGB")).astype(float) for f in montar.foto(q, [1.4, ultimo["fin"] - 0.2])]
            # Cambiando el color de cada cosa se ve dónde está: ¿cuánto producto hay dentro del bloque de letra?
            for x, letra, cosa in zip(pinta("#00ff00", "#101010"), pinta("#00ff00", "#ffffff"), pinta("#ff00ff", "#101010")):
                (ys, xs), hay = np.where(np.abs(x - letra).sum(2) > 150), np.abs(x - cosa).sum(2) > 150
                pisa.append(float(hay[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1].sum() / hay.sum()) if len(ys) > 2000 and hay.mean() > 0.02 else 1.0)
            di(len(m["planos"]) == 4 and max(pisa) < 0.02 and ultimo["fin"] - ultimo["en"] > 2.7, f"solo con un modelo en 3D sale un vídeo, y en {forma} ni el título ni el final pisan el producto en {estilo} ({', '.join(f'{x:.1%}' for x in pisa)}) y da tiempo a leerlos")
        # Un fundido entre dos pantallas con letra va por turnos: primero se va una y luego llega la otra
        juntas = []
        for otra in ({"escena": {"tipo": "titular", "texto": "Y no le falta\nrazón ninguna", "color": "#0000ff"}}, {"escena": {"tipo": "fondo"}, "piezas": [{"tipo": "titular", "texto": "Y no le falta\nrazón ninguna", "color": "#0000ff"}]}):
            planos = [{"escena": {"tipo": "titular", "texto": "Dicen que esto\nno se puede hacer", "color": "#ff0000"}, "dura": 1.5}, {**otra, "dura": 1.5, "entra": "fundido"}]
            for f in montar.foto(q, [1.5 + i / 15 for i in range(12)], 270, {"estilo": "impacto", "formato": "9:16", "planos": planos}):
                x = np.asarray(Image.open(f).convert("RGB")).astype(int)
                juntas.append(min(int((x[..., 0] - x[..., 1:].max(2) > 50).sum()), int((x[..., 2] - x[..., :2].max(2) > 50).sum())))
        di(max(juntas) < 20, f"en un fundido no se ven dos textos a la vez (como mucho, {max(juntas)} px de los dos)")
        # Y sin decirle nada al producto: se aparta él de la letra que haya en su plano, esté donde esté
        cosa, dentro = {"tipo": "producto3d", "modelo": "botella.glb", "variante": {"todo": "#00ff00"}}, []
        for forma, letras in (("9:16", [{"tipo": "titular", "texto": "Agua fría\ntodo el día", "pos": "arriba"}, {"tipo": "precio", "ahora": 29, "pos": "abajo"}]), ("9:16", [{"tipo": "titular", "texto": "Agua", "pos": "centro"}]), ("16:9", [{"tipo": "titular", "texto": "Agua fría\ntodo el día", "pos": "centro", "alinea": "izq", "ancho": 780}])):
            planos = [{"escena": cosa, "dura": 1.5, "piezas": [{**z, "color": "#ff00ff", "ya": True} for z in letras]}]
            x = np.asarray(Image.open(montar.foto(q, [1.0], 540, {"estilo": "senal", "formato": forma, "planos": planos})[0]).convert("RGB")).astype(int)
            verde, (ys, xs) = (x[..., 1] > 90) & (x[..., 1] > x[..., 0] * 1.6), np.where((x[..., 0] > 150) & (x[..., 1] < 110) & (x[..., 2] > 150))
            mitades = [ys < x.shape[0] / 2, ys >= x.shape[0] / 2] if len(letras) > 1 else [ys >= 0]
            dentro.append(sum(int(verde[ys[z].min() : ys[z].max() + 1, xs[z].min() : xs[z].max() + 1].sum()) for z in mitades) / max(1, int(verde.sum())) if verde.mean() > 0.01 else 1.0)
        di(max(dentro) < 0.01, f"un producto en 3D se aparta solo de la letra de su plano ({', '.join(f'{z:.1%}' for z in dentro)})")
        # Con la cámara encima, un producto cortado parece un fallo: se avisa. Si se señala una parte, es a propósito
        dicen, antes = [], montar.aviso
        montar.aviso = dicen.append
        for mas in ({}, {"zoom": 4}, {"zoom": 4, "puntos": [{"t": "Un giro", "donde": [0, 0.8, 0]}]}):
            dicen.append("·")
            montar.foto(q, [0.5], 540, m | {"planos": [{"escena": {"tipo": "producto3d", "modelo": "botella.glb", **mas}, "dura": 1.5}]})
        montar.aviso = antes
        di("".join("x" if "cortado" in x else x for x in dicen if x == "·" or "cortado" in x) == "··x·", "avisa si el producto sale cortado, y se calla si se está señalando algo")
        # El mismo producto en planos seguidos, solo y luego junto a un dato: no puede apagarse y volver a entrar, que parece un parpadeo
        cosa = {"tipo": "producto3d", "modelo": "botella.glb", "variante": {"todo": "#00ff00"}}
        planos = [{"escena": cosa, "dura": 1}, {"escena": {"tipo": "dato", "valor": 24, "pos": 300}, "piezas": [{**cosa, "alto": -0.2}], "dura": 1}, {"escena": cosa, "dura": 1}]
        fotos = [np.asarray(Image.open(f).convert("RGB")).astype(float) for f in montar.foto(q, [0.97, 1.0, 1.97, 2.0], 270, m | {"planos": planos})]
        verde = [float(((x[..., 1] > 90) & (x[..., 1] > x[..., 0] * 1.6)).mean()) for x in fotos]
        di(min(verde) > 0.02, f"el mismo producto en planos seguidos no parpadea en los cortes ({', '.join(f'{x:.1%}' for x in verde)})")
        # En el fotograma del corte ya no queda nada del plano de antes y ya está lo del siguiente, aunque la hora no sea redonda
        planos = [{"escena": {"tipo": "fondo"}, "piezas": [{"tipo": "titular", "texto": t, "tam": 300, "pos": "centro", "color": color, "queda": True, "ya": True}], "dura": 53 / 30} for t, color in (("UNO", "#00ff00"), ("DOS", "#ff00ff"))]
        x = np.asarray(Image.open(montar.foto(q, [53 / 30], 540, {"estilo": "senal", "formato": "9:16", "planos": planos})[0]).convert("RGB")).astype(int)
        queda, llega = int((x[..., 1] - x[..., 0] > 100).sum()), int((x[..., 0] - x[..., 1] > 100).sum())
        di(queda == 0 and llega > 900, f"las piezas entran y salen justo en el corte ({queda} px de la de antes, {llega} de la nueva)")
        # Un mapa que se mueve: el letrero de un sitio cambia de lado antes de que lo corte el borde. Su placa es lo único blanco del todo
        planos = [{"escena": {"tipo": "mapa", "vista": [-64, -50, 28], "puntos": [{"lugar": [-70.9, -53.5], "t": "Estrecho de Magallanes", "en": 0}], "vuela": 0.3, "mueve": 1.4, "hasta": [-112, -38, 60]}, "dura": 2}]
        fotos = [np.asarray(Image.open(f).convert("RGB")).min(2) > 247 for f in montar.foto(q, [i / 10 for i in range(3, 19)], 540, {"estilo": "atlas", "formato": "9:16", "planos": planos})]
        borde, hay = max(float(x[:, [1, 2, -3, -2]].any(1).sum()) for x in fotos), min(float(x.sum()) for x in fotos if x.sum() > 900)
        di(borde == 0 and sum(x.sum() > 900 for x in fotos) >= 12, f"en un mapa que se mueve, el letrero sale entero ({borde:.0f} px en el borde, {sum(x.sum() > 900 for x in fotos)} de {len(fotos)} fotogramas con él, {hay:.0f} px)")
        # Y si al moverse pasa por debajo de una fecha, se esconde: o se ve entero o no se ve
        planos = [{"escena": {"tipo": "mapa", "vista": [-6.6, 36.6, 8], "hasta": [-22, 18, 62], "vuela": 0.3, "mueve": 2, "puntos": [{"lugar": [-6.35, 36.78], "t": "Sanlúcar", "en": 0}]}, "piezas": [{"tipo": "fecha", "texto": "20 septiembre 1519", "en": 0, "ya": True, "pos": 260}], "dura": 2.2}]
        ve = [int((np.asarray(Image.open(f).convert("RGB")).min(2) > 247).sum()) for f in montar.foto(q, [0.4 + i / 15 for i in range(24)], 540, {"estilo": "atlas", "formato": "9:16", "planos": planos})]
        di(max(ve) > 900 and ve[-1] < max(ve) * 0.1 and not any(max(ve) * 0.1 < x < max(ve) * 0.8 for x in ve), f"el letrero de un mapa no asoma a medias por debajo de una fecha ({', '.join(str(x) for x in ve[::3])} px)")
        # Un archivo roto, o copiado a medias, no para a los demás: se avisa y se sigue sin él
        r, b = canal.nuevo("Rotos", encargo={"formato": "9:16"}), (BANCO / "puente.mp4").read_bytes()
        c = carpeta(r) / "clips"
        c.mkdir(exist_ok=True)
        (c / "a medias.mp4").write_bytes(b[: len(b) // 3]), (c / "vacio.mp4").write_bytes(b""), (c / "otra cosa.mp4").write_text("hola" * 50), (c / "rota.jpg").write_bytes((BANCO / "nao.jpg").read_bytes()[:90_000])
        shutil.copy(BANCO / "nao.jpg", c / "1.jpg"), shutil.copy(BANCO / "puente.mp4", c / "2.mp4"), ffmpeg("-i", BANCO / "puente.mp4", "-c", "copy", c / "3.mov")
        ffmpeg("-i", BANCO / "puente.mp4", "-c", "copy", "-movflags", "frag_keyframe+empty_moov", c / "4.mp4")  # como graban algunas pantallas
        dicen, antes = [], medios.aviso
        medios.aviso = dicen.append
        van = [x.name for x in medios.buenos(r)]
        medios.aviso = antes
        di(van == ["1.jpg", "2.mp4", "3.mov", "4.mp4"] and len(dicen) == 4, f"un archivo roto o copiado a medias no para a los demás (siguen {', '.join(van)})")
        return mal
    finally:
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(bool(main()))
