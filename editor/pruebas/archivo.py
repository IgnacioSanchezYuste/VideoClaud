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
CONTESTA = {}  # qué hace cada web, en orden: cuántas fotos da o, si es negativo, los segundos que pide esperar. La última respuesta se repite


class Web(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        quien = "openverse" if self.path.startswith("/v1/") else "commons"
        que = CONTESTA[quien].pop(0) if len(CONTESTA[quien]) > 1 else CONTESTA[quien][0]
        n = range(max(que, 0))
        d = json.dumps({"results": [{"id": f"o{i}", "title": "faro", "license": "cc0", "width": 2000, "height": 3000, "url": f"http://x/o{i}.jpg"} for i in n]} if quien == "openverse" else
                       {"query": {"pages": {str(i): {"pageid": i, "index": i, "title": "File:faro.jpg", "imageinfo": [{"url": f"http://x/c{i}.jpg", "width": 2000, "height": 3000, "extmetadata": {"LicenseShortName": {"value": "Public domain"}}}]} for i in n}}}).encode()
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
    return mal


if __name__ == "__main__":
    try:
        sys.exit(prueba())
    finally:
        shutil.rmtree(RAIZ, ignore_errors=True)
