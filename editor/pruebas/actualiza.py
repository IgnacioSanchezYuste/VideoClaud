"""El botón de actualizar, de verdad: se abre una copia del programa con su doble clic, se le ofrece una versión nueva (servida desde aquí
mismo, como la daría GitHub) y tiene que ponérsela y volver a abrirse sola. Dos veces seguidas, y en una carpeta de nombre difícil.
Uso: actualiza.py    (menos de un minuto; en una carpeta de usar y tirar)"""
import http.server
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

APP, WIN, MAC = Path(__file__).resolve().parents[2], os.name == "nt", sys.platform == "darwin"
TERMINAL = MAC and bool(os.environ.get("CI"))  # en un Mac vuelve por la Terminal, y así no se le puede decir que use otra puerta: solo en una máquina de pruebas
PUERTO = 4848 if TERMINAL else 4893
FUERA = {".git", ".venv", "node_modules", "__pycache__", "salida", ".cache", "fotos"}


def archivos() -> dict[str, bytes]:
    """El programa, tal y como está en GitHub."""
    sale = {}
    for d, ds, fs in os.walk(APP):
        ds[:] = [x for x in ds if x not in FUERA]
        sale |= {(Path(d) / f).relative_to(APP).as_posix(): (Path(d) / f).read_bytes() for f in fs if ".tmp." not in f and not f.endswith(".pyc")}
    return sale


def con(prog: dict[str, bytes], version: str, **mas: bytes | None) -> dict[str, bytes]:
    p = json.loads(prog["editor/producto.json"]) | {"version": version, "novedades": {"es": [f"Lo nuevo de la {version}"], "en": [f"New in {version}"]}}
    return {k: v for k, v in (prog | {"editor/producto.json": json.dumps(p).encode()} | mas).items() if v is not None}


class GitHub(http.server.BaseHTTPRequestHandler):
    prog: dict[str, bytes] = {}

    def do_GET(self):
        b = io.BytesIO()
        if "/zip/" in self.path:
            with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
                for n, c in self.prog.items():
                    i = zipfile.ZipInfo("VideoClaud-main/" + n)
                    i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, (0o755 if n.endswith((".sh", ".command", "vc")) else 0o644) << 16
                    z.writestr(i, c)
        c = b.getvalue() or (self.prog["editor/producto.json"] if self.path.endswith("/main/editor/producto.json") else b"")
        self.send_response(200 if c else 404)
        self.send_header("Content-Length", str(len(c)))
        self.end_headers()
        self.wfile.write(c)

    def log_message(self, *a):
        pass


def enlaza(de: Path, a: Path) -> None:
    if not de.exists():
        return
    if WIN:
        import _winapi
        _winapi.CreateJunction(str(de), str(a))
    else:
        a.symlink_to(de)


def desenlaza(d: Path) -> None:
    """Quita los enlaces antes que la carpeta: si no, se borraría lo que hay al otro lado."""
    for x in [d / "node_modules", *((d / ".venv").glob("*") if (d / ".venv").is_dir() else [])]:
        if x.is_symlink():
            x.unlink()
        elif WIN and x.is_dir():
            os.rmdir(x)  # de una unión solo quita la unión; si fuera una carpeta con cosas, no puede


def pon(prog: dict[str, bytes], d: Path) -> None:
    for n, c in prog.items():
        (d / n).parent.mkdir(parents=True, exist_ok=True)
        (d / n).write_bytes(c)
    if not WIN:
        for n in ("vc", "VideoClaud.command"):
            (d / n).chmod(0o755)
    enlaza(APP / "node_modules", d / "node_modules")
    v = d / ".venv"
    v.mkdir()
    (v / "listo.txt").write_bytes(prog["editor/requisitos.txt"])
    if (APP / ".venv").is_dir():
        shutil.copy(APP / ".venv/pyvenv.cfg", v)
        for x in (APP / ".venv").iterdir():
            if x.is_dir():
                enlaza(x, v / x.name)
    else:  # con el Python del sistema
        (v / "bin").mkdir()
        (v / "bin/python").symlink_to(sys.executable)


def pide(ruta: str, manda: dict | None = None, t: float = 60):
    r = urllib.request.Request(f"http://127.0.0.1:{PUERTO}/api/{ruta}", None if manda is None else json.dumps(manda).encode(), {"X-VC": "1", "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=t) as x:
        return json.loads(x.read())


def espera(que, s: float):
    fin = time.time() + s
    while time.time() < fin:
        try:
            if x := que():
                return x
        except (OSError, ValueError):
            pass
        time.sleep(0.4)
    return None


def cierra() -> None:
    """La app que ha vuelto no es hija de esta prueba: se la busca por la puerta en la que escucha."""
    if WIN:
        s = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, errors="replace").stdout
        for p in {x.split()[-1] for x in s.splitlines() if re.search(rf"127\.0\.0\.1:{PUERTO}\s+\S+:0\s", x)}:
            subprocess.run(["taskkill", "/F", "/PID", p], capture_output=True)
        return
    s = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True, errors="replace").stdout
    for x in s.splitlines():
        if TMP.name in x and "vc.py" in x:
            try:
                os.kill(int(x.split()[0]), signal.SIGTERM)
            except OSError:
                pass


def main() -> int:
    mal, t0 = [], time.time()
    di = lambda ok, que: (print(("✓ " if ok else "✗ ") + que + f"  [{time.time() - t0:.0f} s]", flush=True), ok or mal.append(que))[1]  # noqa: E731
    aqui, prog, d = archivos(), TMP / "Mi programa ñ & cía", TMP / "taller"
    guia, lanza = "editor/guias/sonido.md", "VideoClaud.cmd" if WIN else "VideoClaud.command"
    larga = aqui[lanza].replace(b"\n", b"\r\n") if WIN and b"\r\n" not in aqui[lanza] else aqui[lanza]
    comenta = b"rem " if WIN else b"# "
    primera = larga.split(b"\n", 1)
    nueva_lanza = primera[0] + b"\n" + (comenta + b"x" * 70 + (b"\r\n" if WIN else b"\n")) * 3 + primera[1]  # crece por arriba: si el sistema la va leyendo a trozos, se pierde
    vieja = con(aqui, "0.0.1", **{"editor/nucleo/ya_no.py": b"# de otra epoca\n", guia: b"vieja\n"})
    GitHub.prog = vieja
    g = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
    threading.Thread(target=g.serve_forever, daemon=True).start()
    casa = f"http://127.0.0.1:{g.server_address[1]}"
    env = {**os.environ, "VC_RAW": casa, "VC_ZIP": casa, "VC_SIN_PILOTO": "1", "PYTHONUTF8": "1", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"} | ({} if TERMINAL else {"VC_CASA": str(TMP / "casa"), "VC_TALLER": str(d)})
    try:
        prog.mkdir(parents=True)
        d.mkdir()
        (d / "lo mio.txt").write_text("no me toques", "utf-8")
        pon(vieja, prog)
        mas = f"--callado --puerto {PUERTO}"
        if WIN:
            subprocess.Popen(f'cmd /d /c ""{prog / lanza}" {mas}"', cwd=TMP, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            subprocess.Popen([str(prog / lanza), *mas.split()], cwd=TMP, env=env, start_new_session=True, stdin=subprocess.DEVNULL, stdout=open(TMP / "sale.txt", "wb"), stderr=subprocess.STDOUT)
        if not di((espera(lambda: pide("version"), 90) or {}).get("version") == "0.0.1", "se abre con el doble clic desde una carpeta de nombre difícil"):
            print((TMP / "sale.txt").read_text("utf-8", "replace")[-2000:] if (TMP / "sale.txt").exists() else "")
            return 1
        r = subprocess.run(f'cmd /d /c ""{prog / "vc.cmd"}" no_existe"' if WIN else [str(prog / "vc"), "no_existe"], cwd=TMP, env=env, capture_output=True)
        di(r.returncode != 0, "y una orden que sale mal lo dice")
        for version, trae in (("9.9.8", {lanza: nueva_lanza}), ("9.9.9", {lanza: larga}))[: 1 if TERMINAL else 2]:
            GitHub.prog = con(aqui, version, **trae)
            x = (pide("version?ya=1") or {}).get("nueva") or {}
            di(x.get("version") == version and bool(x.get("novedades")), f"ve que hay una versión nueva: {x}")
            t = time.time()
            r = pide("actualiza", {}, 120)
            di(r.get("version") == version and r.get("instala") is False, "se la pone")
            v = espera(lambda: (y := pide("version", t=3)).get("version") == version and y, 90)
            di(bool(v), f"y vuelve a abrirse sola con la {version}" + (f", en {time.time() - t:.0f} s" if v else ""))
            if not v:
                break
            di((prog / guia).read_bytes() == aqui[guia] and (prog / lanza).read_bytes() == trae[lanza] and not (prog / "editor/nucleo/ya_no.py").exists(), "con lo nuevo puesto y lo que sobraba, quitado")
            di(not list(prog.rglob("*.tmp.*")), "sin nada a medias por ahí")
        di((d / "lo mio.txt").read_text("utf-8") == "no me toques", "y lo del creador, sin tocar")
    finally:
        cierra()
        time.sleep(1)
        desenlaza(prog)
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"{'Todo bien' if not mal else f'{len(mal)} mal'} · {time.time() - t0:.0f} s")
    return len(mal)


if __name__ == "__main__":
    TMP = Path(tempfile.mkdtemp(prefix="vc_act_")).resolve()
    sys.exit(main())
