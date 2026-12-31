"""Buscar fotos libres cuando una web contesta, cuando pide un respiro y cuando ya no deja buscar más por hoy. Las webs son de mentira.
Uso: archivo.py    (cinco segundos, sin internet)"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(tempfile.mkdtemp())
BAJA = {}  # al bajar: el tamaño que da cada dirección o, si es negativo, los segundos que pide esperar (una vez, si son pocos)
CONTESTA = {}  # qué hace cada web, en orden: cuántas fotos da o, si es negativo, los segundos que pide esperar. La última respuesta se repite


class Web(BaseHTTPRequestHandler):
    mide = {}  # el tamaño de alguna foto, si no es el normal

    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path in BAJA:
            que = BAJA[self.path]
            if -10 < que < 0:
                BAJA[self.path] = 900
            self.send_response(429 if que < 0 else 200)
            self.send_header(*(("retry-after", str(-que)) if que < 0 else ("content-length", "900")))
            self.end_headers()
            return self.wfile.write(b"x" * max(que, 0))
        quien = "openverse" if self.path.startswith("/v1/") else "commons"
        que = CONTESTA[quien].pop(0) if len(CONTESTA[quien]) > 1 else CONTESTA[quien][0]
        n = range(max(que, 0))
        d = json.dumps({"results": [{"id": f"o{i}", "title": "faro", "license": "cc0", "width": self.mide.get(i, (2000, 3000))[0], "height": self.mide.get(i, (2000, 3000))[1], "url": f"http://x/o{i}.jpg"} for i in n]} if quien == "openverse" else
                       {"query": {"pages": {str(i): {"pageid": i, "index": i, "title": "File:faro.jpg", "imageinfo": [{"url": f"http://x/c{i}.jpg", "width": self.mide.get(i, (2000, 3000))[0], "height": self.mide.get(i, (2000, 3000))[1], "extmetadata": {"LicenseShortName": {"value": "Public domain"}}}]} for i in n}}}).encode()
        self.send_response(429 if que < 0 else 200)
        if que < 0:
            self.send_header("retry-after", str(-que))
        self.send_header("content-length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)


def prueba() -> int:
    web = ThreadingHTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    os.environ |= {"VC_CASA": str(RAIZ / "casa"), "NO_PROXY": "127.0.0.1", **{f"VC_{f}": f"http://127.0.0.1:{web.server_port}" for f in ("OPENVERSE", "COMMONS")}}
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from nucleo import archivo, comun
    comun.usa(RAIZ, "pruebas")
    mal, manana = 0, -30000
    for nombre, commons, openverse, paciencia, hay, tarda, avisos in (
            ("contestan las dos", [12], [12], 80, 16, 0, 0),
            ("una pide 40 s y la otra trae de sobra: no se espera", [-40], [12], 80, 12, 0, 1),
            ("en la app no se espera nunca: se dice", [-40], [2], 0, 2, 0, 1),
            ("una pide 2 s y la otra trae poco: se espera y se vuelve a preguntar", [-2, 12], [2], 80, 10, 2, 0),
            ("se espera, y entonces dice que hasta mañana", [-2, manana], [2], 80, 2, 2, 1),
            ("ninguna deja buscar hasta mañana: se dice al momento", [manana], [manana], 80, 0, 0, 2)):
        shutil.rmtree(comun.CASA / "archivo", ignore_errors=True)
        CONTESTA.update(commons=commons, openverse=openverse)
        t = time.monotonic()
        r = archivo.busca("faro", n=8, paciencia=paciencia)
        t = time.monotonic() - t
        bien = len(r["resultados"]) == hay and len(r["fallos"]) == avisos and tarda <= t < tarda + 1.5
        mal += not bien
        print("✓" if bien else "✗", nombre + ("" if bien else f": {len(r['resultados'])} fotos en {t:.1f} s, {r['fallos']}"))
    from nucleo import canal
    canal.abre_canal("pruebas", nuevo=True)
    v, web_, larga, chica = canal.nuevo("Faro", "clips"), f"http://127.0.0.1:{web.server_port}", {"/o.png": -600}, {"/o.png": 400}
    for nombre, da, otra, sale, dice in (
            ("si el original no se deja bajar, baja la reducida", larga | {"/o.jpg": 900}, True, ".jpg", ""),
            ("si pide esperar un segundo, espera", {"/o.png": -1}, False, ".png", ""),
            ("si pide esperar diez minutos, lo dice y no se queda parado", larga, False, None, "10 min"),
            ("si se corta a medias, no lo da por bueno", chica, False, None, "cortado")):
        BAJA.clear()
        BAJA.update(da)
        x = {"fuente": "commons", "id": comun.huella(nombre), "tipo": "foto", "titulo": "Faro", "autor": "A", "licencia": "CC0", "obliga": False, "url": web_ + "/o.png", **({"otra": web_ + "/o.jpg"} if otra else {})}
        try:
            f, dijo = archivo.baja(v, x), ""
            bien = f.suffix == sale and f.stat().st_size == 900 and archivo.baja(v, x) == f
        except comun.Fallo as e:
            f, dijo = None, str(e)
            bien = not sale and dice in dijo
        bien = bien and not list((comun.carpeta(v) / "clips").glob(".*"))
        mal += not bien
        print("✓" if bien else "✗", nombre + ("" if bien else f": {f} {dijo}"))
    shutil.rmtree(comun.CASA / "archivo", ignore_errors=True)
    CONTESTA.update(commons=[3], openverse=[3])
    Web.mide = {0: (500, 600), 1: (300, 320)}
    r = [x["ancho"] for x in archivo.busca("puerto", n=8)["resultados"]]
    bien = r == [2000, 2000, 500, 500]
    mal += not bien
    print("✓" if bien else "✗", "las pequeñas salen al final, y las diminutas no salen" + ("" if bien else f": {r}"))
    cuela = [x for x in ("Sora big-sur OpenAI", "Castle generated by AI", "AI-generated lighthouse", "Retrato hecho con IA", "Made in Midjourney", "Faro DALL·E 3") if not archivo.DE_IA.search(x)]
    sobra = [x for x in ("Sora, cantante", "Storm at Point Reyes", "Airport generated traffic, 1955", "Muro hecho con iguales piedras", "Dalle de piedra") if archivo.DE_IA.search(x)]
    print("✗" if cuela or sobra else "✓", "lo hecho con IA no sale como si fuera archivo" + (f": se cuela {cuela} y sobra {sobra}" if cuela or sobra else ""))
    return mal + bool(cuela or sobra)


if __name__ == "__main__":
    try:
        sys.exit(prueba())
    finally:
        shutil.rmtree(RAIZ, ignore_errors=True)
