"""Rutas, órdenes y utilidades que usa todo el editor.

El programa (APP) y lo que hace cada creador (el taller) van separados: actualizar uno no toca lo otro.
  taller/canales/<canal>/{canal.md, marca.json, marca/, musica/, videos/V001 Título/{clips/, escenas/, montaje.json, …}}
Un repo puede llevar el editor dentro con `sitio.json` en la raíz; entonces el taller es el propio repo y hay un solo canal.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from contextlib import contextmanager, suppress
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

APP = Path(__file__).resolve().parents[2]
PROPIO = json.loads((APP / "sitio.json").read_text("utf-8")) if (APP / "sitio.json").exists() else {}  # solo si el editor va dentro del repo de alguien
CASA = Path(os.environ.get("VC_CASA") or PROPIO.get("casa") or Path.home() / ".videoclaud").expanduser()  # ajustes del ordenador y modelos de IA bajados
VIDEO, FOTO, AUDIO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".3gp", ".mts"}, {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".avif", ".tif", ".tiff"}, {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac"}
FIGURA = {".glb", ".stl"}  # modelos en 3D: el del producto, o la pieza que se va a imprimir
FPS = 30
SR = 48_000
# Medida y zona segura de cada formato: lo que no tapan los botones ni el texto de TikTok, Reels y Shorts
FORMATOS = {
    "9:16": {"ancho": 1080, "alto": 1920, "zona": {"izq": 60, "der": 960, "arriba": 220, "abajo": 1540}},
    "16:9": {"ancho": 1920, "alto": 1080, "zona": {"izq": 96, "der": 1824, "arriba": 64, "abajo": 1000}},
    "1:1": {"ancho": 1080, "alto": 1080, "zona": {"izq": 56, "der": 1024, "arriba": 56, "abajo": 1024}},
    "4:5": {"ancho": 1080, "alto": 1350, "zona": {"izq": 56, "der": 1024, "arriba": 80, "abajo": 1270}},
}


def _caminos() -> None:
    """Un programa recién instalado no está en el PATH de las ventanas que ya estaban abiertas en Windows, ni en el de lo que se abre con doble
    clic en un Mac. Sin esto, la primera vez no se encuentra ffmpeg aunque se acabe de instalar."""
    hay, mas, llano = os.environ.get("PATH", "").split(os.pathsep), [str(Path.home() / ".local/bin")], lambda x: os.path.normcase(x.strip().rstrip("\\/"))
    if os.name == "nt":
        import winreg
        for raiz, clave in ((winreg.HKEY_CURRENT_USER, "Environment"), (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            try:
                with winreg.OpenKey(raiz, clave) as k:
                    mas += os.path.expandvars(str(winreg.QueryValueEx(k, "Path")[0])).split(os.pathsep)
            except OSError:
                pass
        mas.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Microsoft\WinGet\Links"))
    elif sys.platform == "darwin":
        mas += ["/opt/homebrew/bin", "/usr/local/bin"]
    ya = {llano(x) for x in hay}
    nuevos = [x for x in dict.fromkeys(mas) if x.strip() and llano(x) not in ya and os.path.isdir(x)]
    if nuevos:
        os.environ["PATH"] = os.pathsep.join([*hay, *nuevos])


def _certificados() -> None:
    """El Python de python.org para Mac viene sin los certificados que hacen falta para fiarse de una web, y sin ellos no baja nada: valen los del sistema."""
    import ssl
    hay = ssl.get_default_verify_paths()
    if os.name != "nt" and not hay.cafile and not (hay.capath and os.listdir(hay.capath)):
        if f := next((x for x in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt") if os.path.isfile(x)), None):
            os.environ["SSL_CERT_FILE"] = f


_caminos()
_certificados()


def modelos() -> Path:
    """Donde se bajan los modelos de IA: una vez por ordenador, para todos los canales."""
    return Path(os.environ.get("VC_MODELOS") or sitio().propio.get("modelos") or CASA / "modelos").expanduser()


class Fallo(Exception):
    """Error que se le cuenta a quien usa el editor, sin traza."""


# ---------------------------------------------------------------- dónde está cada cosa
class Sitio:
    """Las carpetas del canal con el que se trabaja."""

    def __init__(self, taller: Path, canal: str, propio: dict | None = None):
        self.taller, self.canal, self.propio = taller, canal, propio or {}
        self.raiz = taller if propio else taller / "canales" / canal
        r = self.propio.get("rutas", {})
        self.videos = self.raiz / r.get("videos", "videos")
        self.trabajo = self.raiz / r["trabajo"] if "trabajo" in r else self.raiz / ".cache"
        self.publicar = self.raiz / r.get("publicar", "publicar")
        self.marca = self.raiz / "marca"
        self.musica = self.raiz / "musica"
        self.grabaciones = [self.raiz / x for x in r.get("grabaciones", [])]  # carpetas con clips de todos los vídeos, por código
        self.extension = APP / self.propio["extension"] if self.propio.get("extension") else None
        self.cifras = int(self.propio.get("cifras", 3))  # V001 o V01

    def obra(self, video: str) -> Path:
        """Donde se guarda lo intermedio de un vídeo. Se puede borrar siempre."""
        return self.trabajo / codigo_de(video)


_sitio, _cerrojo = None, threading.RLock()


def ajustes_ordenador() -> dict:
    return lee(CASA / "ordenador.json", {})


def claude() -> str | None:
    """El Claude Code instalado. En Windows, mejor el .exe que el .cmd de npm."""
    if x := os.environ.get("VC_CLAUDE"):
        return None if x == "no" else x
    casa = Path.home() / ".local/bin"
    for x in (shutil.which("claude.exe"), str(casa / "claude.exe") if (casa / "claude.exe").exists() else None, shutil.which("claude"), str(casa / "claude") if (casa / "claude").exists() else None, *(p for p in ("/opt/homebrew/bin/claude", "/usr/local/bin/claude") if os.path.exists(p))):
        if x:
            return x
    return None


def dos(es: str, en: str) -> str:
    """Lo que lee la persona, en el idioma de su app."""
    return en if ajustes_ordenador().get("idioma") == "en" else es


def sitio() -> Sitio:
    global _sitio
    with _cerrojo:
        if _sitio is None:
            if PROPIO and not os.environ.get("VC_TALLER"):
                _sitio = Sitio(APP, PROPIO.get("canal", "canal"), PROPIO)
            else:
                taller = Path(os.environ.get("VC_TALLER") or ajustes_ordenador().get("taller") or Path.home() / "VideoClaud")
                canal = os.environ.get("VC_CANAL") or lee(taller / "taller.json", {}).get("canal") or next((d.name for d in sorted((taller / "canales").glob("*")) if d.is_dir()), "mi-canal")
                _sitio = Sitio(taller, canal)
        return _sitio


def usa(taller: Path | None = None, canal: str | None = None) -> Sitio:
    """Cambia de canal (o de taller) para el resto de la sesión."""
    global _sitio
    with _cerrojo:
        s = sitio()
        if not s.propio:
            _sitio = Sitio(taller or s.taller, canal or s.canal)
        return _sitio


# ---------------------------------------------------------------- órdenes
def calla(orden: list, entrada: bytes | None = None, **k) -> subprocess.CompletedProcess:
    """Ejecuta sin enseñar nada y devuelve lo que ha dicho. Con archivos y no con tuberías: Edge deja procesos detrás en Windows
    que heredan la tubería, y esperar a que se cierre sería esperar para siempre."""
    with tempfile.TemporaryFile() as o, tempfile.TemporaryFile() as e, tempfile.TemporaryFile() as i:
        if entrada is not None:
            i.write(entrada)
            i.seek(0)
        p = subprocess.run([str(x) for x in orden], stdin=subprocess.DEVNULL if entrada is None else i, stdout=o, stderr=e, **k)
        o.seek(0)
        e.seek(0)
        return subprocess.CompletedProcess(p.args, p.returncode, o.read(), e.read())


def corre(orden: list, **k) -> subprocess.CompletedProcess:
    p = calla(orden, **k)
    if p.returncode:
        cola = p.stderr.decode("utf-8", "replace").strip().splitlines()[-12:]
        raise Fallo(f"Ha fallado {Path(str(orden[0])).name}:\n" + "\n".join(cola))
    return p


@lru_cache(maxsize=None)
def _filtros_de_archivo() -> str:
    """Cómo se le dice a este ffmpeg que lea los filtros de un archivo: cambió en la versión 7."""
    v = re.search(rb"version n?(\d+)\.\d", calla(["ffmpeg", "-version"]).stdout)
    return "-filter_complex_script" if v and int(v[1]) < 7 else "-/filter_complex"


def ffmpeg(*a, cwd: Path | None = None) -> None:
    orden, largo = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], None
    if sum(len(x) + 3 for x in orden) > 24_000 and "-filter_complex" in orden:  # Windows no admite órdenes de más de 32 000 letras
        k = orden.index("-filter_complex")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(orden[k + 1])
        orden[k:k + 2], largo = [_filtros_de_archivo(), f.name], Path(f.name)
    try:
        corre(orden, cwd=cwd)
    finally:
        if largo:
            largo.unlink(missing_ok=True)


def en_lista(p: Path, dura: float | None = None) -> str:
    """Una línea de las listas de ffmpeg para pegar archivos. Los apóstrofos hay que decírselos: «Vídeos de l'Ana»."""
    s = p.resolve().as_posix().replace("'", "'\\''")
    return f"file '{s}'\n" + (f"duration {dura:.6f}\n" if dura else "")


def a_medias(s: Path) -> Path:
    """Nombre para ir escribiendo: propio de cada hilo, porque dos pueden estar haciendo lo mismo a la vez."""
    return s.with_name(f"{s.stem}.{os.getpid()}-{threading.get_ident()}.tmp{s.suffix}")


def mueve(de: Path, a: Path, espera: float = 20) -> None:
    """Cambia un archivo o una carpeta de sitio. Windows no deja mientras alguien lo lee, y la app mira cada clip en cuanto llega: se espera un
    poco. Nunca queda a medias, con una parte en cada lado."""
    fin = time.time() + espera
    while True:
        try:
            os.rename(de, a)
            return
        except PermissionError:
            if time.time() > fin:
                raise Fallo(dos("Todavía estoy mirando esos archivos. Espera un momento y vuelve a intentarlo.", "I'm still reading those files. Wait a moment and try again.")) from None
            time.sleep(0.25)
        except OSError as e:
            if e.errno != errno.EXDEV:
                raise
            shutil.move(str(de), str(a))  # a otro disco: copiar y borrar
            return


def acaba(tmp: Path, s: Path, igual: bool = True) -> None:
    """Pone en su sitio lo que se ha ido escribiendo. En Windows no se puede pisar un archivo mientras alguien lo lee: se espera un poco.
    `igual`: si ya hay otro, es el mismo (una caché) y da lo mismo cuál se quede."""
    for i in range(60):
        try:
            tmp.replace(s)
            return
        except PermissionError:
            if igual and i > 8 and s.exists():
                break
            time.sleep(0.02)
    if not s.exists():
        tmp.replace(s)  # que se vea el fallo
        return
    if not igual:
        shutil.copyfile(tmp, s)
    tmp.unlink(missing_ok=True)


_candados, _mios = {}, threading.local()


def _coge(h) -> bool:
    """Se queda el archivo abierto `h`, si no lo tiene otro programa. Al cerrarse, o si el programa se muere, el sistema lo suelta solo."""
    try:
        if os.name == "nt":
            import msvcrt
            h.seek(0)
            msvcrt.locking(h.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except (BlockingIOError, PermissionError):
        return False


@contextmanager
def solo_uno(s: Path):
    """Para lo que tarda. La app y la IA van a la vez y a menudo piden lo mismo: si otro hilo u otro programa ya está haciendo `s`, se espera a
    que acabe en vez de hacerlo dos veces. Dentro hay que volver a mirar si ya existe."""
    k = huella(str(s))
    with _cerrojo:
        c = _candados.setdefault(k, threading.RLock())
    with c:
        mios = _mios.__dict__.setdefault("k", set())
        if k in mios:
            yield
            return
        f, h = sitio().trabajo / "esperas" / k, None
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            h, t = open(f, "a+b"), time.time()
            dice = t + 3
            while not _coge(h) and time.time() < t + 1200:
                if time.time() > dice:
                    di(dos("Esto ya se está haciendo en otro sitio: espero a que acabe.", "This is already being done elsewhere: waiting for it to finish."))
                    dice = t + 9999
                time.sleep(0.1)
        except OSError:
            pass  # un disco que no sabe hacer turnos: se hace sin ellos
        mios.add(k)
        try:
            yield
        finally:
            mios.discard(k)
            if h:
                h.close()
                try:
                    f.unlink(missing_ok=True)
                except OSError:
                    pass


class _ConAvance:
    """Lo que va llegando de internet, contando por dónde va."""

    def __init__(self, r, que: str):
        self.r, self.que, self.total, self.leido, self.dicho = r, que, int(r.headers.get("content-length") or 0), 0, 0

    def read(self, n: int = -1) -> bytes:
        b = self.r.read(n)
        self.leido += len(b)
        if self.total:
            avance(min(0.99, self.leido / self.total), self.que)
            if self.dicho < (x := self.leido * 5 // self.total * 20) < 100:
                self.dicho = x
                di(f"  {x} %")
        return b


def baja_paquete(url: str, d: Path, marca: str, que: str) -> Path:
    """Deja en la carpeta `d` un modelo que viene en un .tar.bz2. No aparece hasta que está entero: si se corta la conexión, la próxima vez empieza de cero.
    `marca` es un archivo que tiene que haber dentro."""
    if (d / marca).exists():
        return d
    import tarfile
    import urllib.request
    d.parent.mkdir(parents=True, exist_ok=True)
    for vieja in d.parent.glob("bajando-*"):  # si se apagó el ordenador a mitad
        if time.time() - vieja.stat().st_mtime > 7200:
            shutil.rmtree(vieja, ignore_errors=True)
    di(que)
    tmp = Path(tempfile.mkdtemp(prefix="bajando-", dir=d.parent))
    try:
        with urllib.request.urlopen(url, timeout=60) as r, tarfile.open(fileobj=_ConAvance(r, que), mode="r|bz2") as t:
            t.extractall(tmp, filter="data")  # se abre según llega: ocupa la mitad y tarda menos
        hecho = next(x for x in tmp.iterdir() if (x / marca).exists())
        shutil.rmtree(d, ignore_errors=True)  # por si quedó una a medias
        acaba(hecho, d)
    except (OSError, EOFError, tarfile.TarError, StopIteration) as e:
        raise Fallo(dos(f"No se ha podido bajar. Mira que haya internet y sitio en el disco, y vuelve a intentarlo. ({e})", f"The download failed. Check your connection and free disk space, then try again. ({e})")) from e
    finally:
        avance(1, que)
        shutil.rmtree(tmp, ignore_errors=True)
    return d


def lector(p: Path):
    """Abre un archivo para leerlo; en Windows, si justo lo están cambiando, espera a que acaben."""
    for i in range(60):
        try:
            return p.open("rb")
        except PermissionError:
            if i == 59:
                raise
            time.sleep(0.02)


def huella(*cosas) -> str:
    return hashlib.sha1(json.dumps(cosas, sort_keys=True, default=str).encode()).hexdigest()[:14]


def tipos_de(m: dict) -> set[str]:
    """Los tipos de pieza que usa un montaje."""
    return {str(e.get("tipo")) for p in m.get("planos") or [] for e in [p.get("escena") or {}, *(p.get("piezas") or [])]} | {str(e.get("tipo")) for e in m.get("elementos") or []}


def a_medida(codigo: str, m: dict | None = None) -> list[Path]:
    """Las piezas hechas a medida: las de este vídeo y las de su canal. Con `m`, de las del canal solo las que use."""
    canal = sorted((sitio().raiz / "marca/piezas").glob("*.js"))
    if m is not None and canal:
        usa = tipos_de(m) - set(lee(APP / "editor/capa/piezas/catalogo.json", {}))
        canal = [f for f in canal if usa and re.search(rf"\b({'|'.join(map(re.escape, sorted(usa)))})\b", f.read_text("utf-8"))]
    return [*sorted((carpeta(codigo) / "escenas").glob("*.js")), *canal]


def sello(m: dict | None, codigo: str | None = None) -> str:
    """La huella de un montaje sin lo que no cambia el vídeo: una portada o un título nuevos no lo dan por anticuado. Una animación hecha
    a medida va en su archivo, y también cuenta."""
    return huella({k: v for k, v in (m or {}).items() if k not in ("portada", "titulo", "notas", "objetivo_s")}, *(f.read_text("utf-8") for f in (a_medida(codigo, m or {}) if codigo else ())))


def vale(de: str | None, m: dict | None, codigo: str) -> bool:
    """Si lo que lleva el sello `de` salió de este montaje."""
    return de in (sello(m, codigo), sello(m), huella(m))  # los dos últimos, los de vídeos hechos con una versión anterior


def huella_archivo(p: Path) -> str:
    s = p.stat()
    return f"{p.name}:{s.st_size}:{int(s.st_mtime)}"


def nombra(p: Path) -> str:
    """La ruta como se la enseñamos a la gente: desde la carpeta del canal si está dentro."""
    for base in (sitio().raiz, sitio().taller, APP):
        try:
            return p.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            continue
    return str(p)


def lee(p: Path, defecto=None):
    for i in range(60):
        try:
            return json.loads(p.read_text("utf-8-sig"))
        except (FileNotFoundError, NotADirectoryError):
            return defecto
        except PermissionError:  # en Windows, justo cuando otro lo está cambiando
            if i == 59:
                raise
            time.sleep(0.02)
        except json.JSONDecodeError as e:
            raise Fallo(f"{p.name} no es un JSON válido: {e}") from e


def escribe(p: Path, datos) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = a_medias(p)
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", "utf-8")
    acaba(tmp, p, igual=False)


def abrevia(s, n: int) -> str:
    """Un texto en una línea y de `n` letras como mucho, sin dejar ninguna palabra a medias."""
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


# ---------------------------------------------------------------- vídeos y archivos
def plana(s: str) -> str:
    """Para comparar palabras: sin mayúsculas, tildes ni signos, pero con la ñ (año no es ano) y con cualquier alfabeto."""
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()).replace("n\u0303", "ñ") if c.isalnum())


def limpia_nombre(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def codigo_de(nombre: str) -> str:
    m = re.match(r"[vV]\s*0*(\d+)", nombre)
    if not m:
        raise Fallo(f"«{nombre}» no parece un vídeo: se llaman V{1:0{sitio().cifras}d}, V{2:0{sitio().cifras}d}…")
    return f"V{int(m[1]):0{sitio().cifras}d}"


def carpetas() -> list[Path]:
    return sorted((d for d in sitio().videos.glob("[vV]*") if d.is_dir() and re.match(r"[vV]\s*0*\d+", d.name)), key=lambda d: codigo_de(d.name))


def carpeta(video: str) -> Path:
    """videos/V007-loquesea a partir de «V7»."""
    codigo = codigo_de(video)
    for d in carpetas():
        if codigo_de(d.name) == codigo:
            return d
    raise Fallo(f"No existe el vídeo {codigo}. Mira los que hay con: vc estado")


def clips(video: str, tipos: set | None = None) -> list[Path]:
    """Los archivos grabados para un vídeo: los de su carpeta `clips/` y los que estén en una carpeta común con su código en el nombre."""
    codigo, salen, deotro = codigo_de(video), {}, {}
    propia = carpeta(video) / "clips"
    origen = lee(propia.parent / "video.json", {}).get("clips_de")  # otra versión de un vídeo usa los clips del primero
    if origen and codigo_de(origen) != codigo:
        try:
            deotro = {f.name: f for f in clips(origen, tipos)}
        except Fallo:
            pass
    for base in (propia, *sitio().grabaciones):
        if not base.exists():
            continue
        for f in sorted(base.rglob("*")):
            if f.suffix.lower() not in (tipos or VIDEO | FOTO | AUDIO) or f.name.startswith("."):
                continue
            if base == propia or any(re.match(r"[vV]\s*0*\d+", x) and codigo_de(x) == codigo for x in f.relative_to(base).parts):
                salen.setdefault(f.name, f)
    return sorted({**deotro, **salen}.values(), key=lambda f: f.name.lower())


def figuras(video: str) -> list[Path]:
    """Los modelos en 3D que se pueden usar en un vídeo: los suyos y los de la marca."""
    suyas = clips(video, FIGURA)
    return suyas + [f for f in sorted(sitio().marca.glob("*")) if f.suffix.lower() in FIGURA and f.name not in {x.name for x in suyas}]


def busca(video: str, nombre: str) -> Path:
    """Un archivo del montaje: por nombre entre los clips, o por ruta desde la carpeta del vídeo, la del canal o la del programa."""
    hay = clips(video)
    for f in (*hay, *figuras(video)):
        if f.name == nombre or f.stem == nombre:
            return f
    for base in (carpeta(video), carpeta(video) / "clips", sitio().raiz, sitio().raiz / "marca", sitio().musica, APP):
        directo = base / nombre
        if directo.is_file() and directo.resolve().is_relative_to(base.resolve()):
            return directo
    raise Fallo(f"No encuentro «{nombre}» para {codigo_de(video)}. Hay: {', '.join(f.name for f in hay) or 'nada todavía'}")


def pesan(m: dict, codigo: str) -> dict[str, int]:
    """Los archivos que nombra un montaje y lo que ocupan: si cambias un clip por otro con el mismo nombre, el vídeo hecho ya no vale."""
    hay: dict[str, int] = {}

    def mira(x, k=""):
        for a, b in x.items() if isinstance(x, dict) else ((k, y) for y in x) if isinstance(x, list) else ():
            if isinstance(b, (dict, list)):
                mira(b, a)
            elif isinstance(b, str) and b not in hay and (a in ("clip", "imagen") or Path(b[-200:]).suffix.lower() in VIDEO | FOTO | AUDIO | FIGURA):
                with suppress(Fallo, OSError, ValueError):
                    hay[b] = busca(codigo, b).stat().st_size
    mira(m)
    return hay


def url(p: Path) -> str:
    """Cómo pide la página un archivo: /editor y /node_modules son del programa, /_t lo intermedio y lo demás del canal."""
    for q in (p.resolve(), Path(os.path.abspath(p))):  # lo segundo, por si es un acceso directo a otro disco
        for prefijo, base in (("/_t/", sitio().trabajo), ("/_c/", sitio().raiz), ("/", APP)):
            for b in (base.resolve(), Path(os.path.abspath(base))):
                if q.is_relative_to(b):
                    return prefijo + quote(q.relative_to(b).as_posix())
    raise Fallo(f"{p} está fuera del taller")


def de_url(u: str) -> Path | None:
    """Lo contrario de `url`. None si se intenta salir de las carpetas permitidas."""
    from urllib.parse import unquote
    u = unquote(u.split("?")[0])
    base, resto = (sitio().trabajo, u[4:]) if u.startswith("/_t/") else (sitio().raiz, u[4:]) if u.startswith("/_c/") else (APP, u.lstrip("/"))
    if base == APP and not resto.startswith(("editor/", "node_modules/")):
        base = sitio().raiz
    if any(x.startswith(".") for x in re.split(r"[/\\]", resto)):  # ni «..» para salirse ni archivos ocultos (.git, .env)
        return None
    f = (base / resto).resolve()
    return f if f.is_relative_to(base.resolve()) and f.is_file() else None


@lru_cache(maxsize=1)
def _extension(ruta: str | None):
    if not ruta:
        return None
    import importlib.util
    f = Path(ruta) / "extension.py"
    if not f.exists():
        return None
    spec = importlib.util.spec_from_file_location("nucleo.extension", f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["nucleo.extension"] = mod
    spec.loader.exec_module(mod)
    return mod


def extension():
    """Lo particular de un repo que lleva el editor dentro (sus piezas, sus reglas, sus novedades)."""
    e = sitio().extension
    return _extension(str(e) if e else None)


_ultimo = [0.0]


def avance(x: float, que: str) -> None:
    """Por dónde va algo largo. Lo enseña la app, lo haya lanzado quien lo haya lanzado."""
    if x >= 1 or time.time() - _ultimo[0] > 0.25:
        _ultimo[0] = time.time()
        try:
            escribe(sitio().trabajo / "avance.json", {"x": round(min(1.0, x), 3), "que": que, "en": time.time(), "video": os.environ.get("VC_VIDEO")})
        except OSError:
            pass


def di(*a) -> None:
    print(*a, flush=True)


def aviso(*a) -> None:
    print("⚠", *a, file=sys.stderr, flush=True)
