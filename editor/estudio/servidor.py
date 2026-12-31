"""La app: se abre en una ventana del navegador y vive en el ordenador de quien la usa. Solo escucha en este ordenador; la página
del móvil va aparte, con su llave, y solo sirve para ver qué grabar y subir clips."""
from __future__ import annotations

import datetime as dt
import hmac
import json
import mimetypes
import os
import queue
import re
import secrets
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from nucleo import archivo, canal, comun, efectos, ejemplo, entrega, estilos, generos, guias, largo, marcaweb, montar, musica, redes, referencia, texto, version, vistas, voz
from nucleo.comun import APP, FORMATOS, Fallo, ajustes_ordenador, calla, carpeta, carpetas, clips, codigo_de, de_url, di, dos, escribe, extension, lector, lee, sitio, url, vale

from . import agente, piloto as mod_piloto, tablero

PRODUCTO = version.esta()
CASERO = int(comun.PROPIO.get("puerto", 4848))
PUERTO = int(os.environ.get("VC_PUERTO") or CASERO)
WEB = Path(__file__).parent / "web"
VUELVE = comun.CASA / "vuelve.json"
VALE = comun.VIDEO | comun.FOTO | comun.AUDIO | comun.FIGURA
for tipo, ext in (("text/javascript", ".js"), ("text/javascript", ".mjs"), ("font/woff2", ".woff2"), ("model/gltf-binary", ".glb"), ("image/webp", ".webp"), ("application/wasm", ".wasm"), ("image/svg+xml", ".svg")):
    mimetypes.add_type(tipo, ext)


# ---------------------------------------------------------------- lo que ven todas las pantallas
class Estudio:
    def __init__(self):
        self.oyentes: list[queue.Queue] = []
        self.versiones = tablero.Versiones(self.version)
        self.figura = threading.Lock()  # los modelos en 3D se dibujan de uno en uno
        self.cola = agente.Cola(self.avisa)
        self.piloto = mod_piloto.Piloto(self.cola)
        self.ayudante = tablero.Ayudante(self.avisa)
        self.movil = None
        self._vistos: dict | None = None  # lo que había en el disco la última vez; None: aún no se ha mirado
        self._ultima = 0.0

    def avisa(self, tipo: str, datos) -> None:
        if tipo == "charla" and datos.get("estado") == "escribiendo":  # llega letra a letra: con 20 veces por segundo sobra
            if time.time() - self._ultima < 0.05:
                return
            self._ultima = time.time()
        m = json.dumps({"tipo": tipo, "datos": datos}, ensure_ascii=False, default=str)
        for q in list(self.oyentes):
            try:
                q.put_nowait(m)
            except queue.Full:
                pass

    def abre_canal(self, nombre: str, nuevo: bool = False) -> str:
        if self.cola.ocupada():
            raise Fallo(dos("Espera a que acabe lo que está en marcha, o páralo, antes de cambiar de canal.", "Wait for the current job to finish, or stop it, before switching channels."))
        c = canal.abre_canal(nombre, nuevo)
        self._vistos = None
        self.cola.abre_canal()
        self.piloto.abre_canal()
        self.avisa("canal", {"id": c})
        return c

    def version(self, c: str, v: dict, desde: str | None = None) -> None:
        self.avisa("montaje", {"video": c, "version": v["id"], "quien": v["quien"], "cambios": v["cambios"], "n": v["n"], "cuando": v["cuando"], "desde": desde})

    def vigila(self) -> None:
        """Lo que cambie en el disco (la IA, un editor de texto, una copia) sale en la pantalla al momento."""
        avance, preguntas, vuelta = 0, set(), 0
        while True:
            try:
                s = sitio()
                if vuelta % 8 == 0:
                    escribe(s.trabajo / "app.json", {"latido": time.time()})
                vuelta += 1
                ahora = {}
                for p in [*s.videos.glob("[vV]*/*.*"), *s.videos.glob("[vV]*/clips/*"), *s.videos.glob("[vV]*/escenas/*.js"), *(s.raiz / "marca/piezas").glob("*.js"), *(s.raiz / "estilos").glob("*/*.*"), *s.publicar.glob("[vV]*/*.*"), *(f for g in s.grabaciones for f in g.glob("*/*")), *(s.raiz / "datos").glob("*.*")]:
                    if p.is_file() and p.suffix not in (".subiendo", ".tmp") and ".tmp." not in p.name:
                        ahora[p] = p.stat().st_mtime_ns
                if self._vistos is not None:
                    toca = {p for p in ahora.keys() ^ self._vistos.keys()} | {p for p in ahora if self._vistos.get(p, 0) != ahora[p]}
                    videos = set()
                    for p in toca:
                        c = next((codigo_de(x) for x in (p.parent.name, p.parent.parent.name) if re.match(r"[vV]\s*\d", x)), None)
                        if p.parent.name in ("escenas", "piezas") or p.parent.parent.name == "estilos":
                            self.avisa("dibujo", {"video": c})  # una animación o un estilo hechos a medida
                        if not c:
                            continue
                        videos.add(c)
                        if p.name == "montaje.json" and p.exists():
                            self.versiones.mira(c, "ia")
                        if p.name == "publicacion.json" and p.exists():
                            entrega.hoja_de_textos(c)
                        if p.suffix.lower() in VALE and p.exists() and s.publicar not in p.parents:
                            self.ayudante.pon(c, p)
                    if toca:
                        self.avisa("tablero", {"videos": sorted(videos)})
                        if any(p.name == "ideas.json" for p in toca):
                            self.avisa("ideas", {})
                self._vistos = ahora
                f = s.trabajo / "avance.json"
                if f.exists() and (m := f.stat().st_mtime_ns) != avance:
                    avance = m
                    a = lee(f, {})
                    if time.time() - a.get("en", 0) < 5:
                        self.avisa("avance", a)
                hay = {p.stem for p in (s.trabajo / "preguntas").glob("*.json")}
                if hay != preguntas:
                    preguntas = hay
                    self.avisa("preguntas", las_preguntas())
            except (OSError, Fallo, ValueError):
                pass
            time.sleep(0.4)


E_: Estudio


def las_preguntas() -> list[dict]:
    return [x for f in sorted((sitio().trabajo / "preguntas").glob("*.json")) if (x := lee(f, {})) and "respuesta" not in x and time.time() - x.get("en", 0) < 700]


# ---------------------------------------------------------------- el ordenador
def sistema() -> list[dict]:
    s = agente.sesion(True)
    hay = lambda x: bool(shutil.which(x))
    try:
        import sherpa_onnx  # noqa: F401
        oye = True
    except ImportError:
        oye = False
    nav = calla(["node", APP / "editor/capa/navegador.mjs"], cwd=APP).returncode == 0 if hay("node") else False
    return [
        {"id": "ffmpeg", "nombre": "ffmpeg", "para": dos("cortar y mezclar", "cutting and mixing"), "ok": hay("ffmpeg") and hay("ffprobe")},
        {"id": "node", "nombre": dos("Node y navegador", "Node and browser"), "para": dos("dibujar los gráficos", "drawing the graphics"), "ok": nav},
        {"id": "voz", "nombre": dos("Oído", "Hearing"), "para": dos("entender lo que se dice, sin mandar tu voz a nadie", "understanding speech without sending your voice anywhere"), "ok": oye and tablero.texto_listo(), "boton": dos("Bajar (490 MB)", "Download (490 MB)") if oye and not tablero.texto_listo() else None},
        {"id": "claude", "nombre": "Claude Code", "para": dos("la IA que edita, con tu propia cuenta", "the AI that edits, with your own account"), "ok": s["instalado"] and s["dentro"], "boton": dos("Entrar con mi cuenta", "Sign in") if s["instalado"] and not s["dentro"] else dos("Instalar", "Install") if not s["instalado"] else None},
    ]


def consola(titulo: str, orden: str) -> None:
    """Abre una ventana de verdad para lo que pide contestar algo (entrar en una cuenta, instalar)."""
    if os.name == "nt":
        subprocess.Popen(f'start "{titulo}" cmd /k "{orden}"', shell=True)
    elif sys.platform == "darwin":
        guion = orden.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.Popen(["osascript", "-e", f'tell app "Terminal" to do script "{guion}"', "-e", 'tell app "Terminal" to activate'])
    else:
        t = next((x for x in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "xterm") if shutil.which(x)), None)
        if not t:
            raise Fallo(dos(f"Abre una terminal y escribe: {orden}", f"Open a terminal and type: {orden}"))
        subprocess.Popen([t, *(["--"] if t == "gnome-terminal" else ["-e"]), "bash", "-c", f"{orden}; exec bash"])


def instala(que: str) -> dict:
    if que == "voz":
        E_.cola.orden(None, [["preparar"]], dos("Baja lo que hace falta para entender lo que se dice", "Downloads what's needed to understand speech"))
        return {"que": dos("Bajando. Verás cuándo acaba en el panel de la derecha.", "Downloading. The panel on the right will tell you when it's done.")}
    if que == "claude":
        c = agente.claude()
        if c:
            consola("Claude", f'"{c}" auth login')
        elif os.name == "nt":
            consola("Claude", "winget install -e --id Anthropic.ClaudeCode")
        else:
            consola("Claude", "curl -fsSL https://claude.ai/install.sh | bash")
        return {"que": dos("Se ha abierto una ventana. Sigue lo que diga y vuelve aquí.", "A window has opened. Follow the steps and come back here.")}
    raise Fallo(dos("Cierra la app y vuelve a abrirla con su acceso directo: instala lo que falte.", "Close the app and open it again from its shortcut: it installs whatever is missing."))


def ip_local() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.1.1", 9))  # no manda nada: solo pregunta por dónde saldría
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def muestra_de(e: dict) -> dict:
    """Lo que enseña la galería de un estilo: su vídeo de muestra, si lo tiene, y sus colores."""
    d = next((x for x in e["carpetas"] if (x / "muestra.mp4").exists()), None)
    v = d and next((x for x in ((d / "muestra.en.mp4",) if ajustes_ordenador().get("idioma") == "en" else ()) if x.exists()), d / "muestra.mp4")
    return {"id": e["id"], "nombre": e["nombre"], "lema": e["lema"], "grupo": e.get("grupo", "propio"), "paletas": e["paletas"], "fuentes": e.get("fuentes", {}), "musica": (e.get("musica") or {}).get("genero"), "voz": e.get("voz"), "propio": not any(x.is_relative_to(APP / "editor/estilos") for x in e["carpetas"][-1:]),
            "video": tablero.web(v) if d else None, "foto": tablero.web(d / "muestra.jpg") if d and (d / "muestra.jpg").exists() else None, "ejemplo": (APP / "editor/estilos" / e["id"] / "guia.md").exists()}


# ---------------------------------------------------------------- las direcciones
RUTAS: list[tuple[str, re.Pattern, object]] = []


def ruta(metodo: str, patron: str):
    def pon(f):
        RUTAS.append((metodo, re.compile(patron.replace("{v}", r"([vV]\d+)")), f))
        return f
    return pon


BIEN = {"bien": True}


@ruta("GET", "/api/todo")
def _todo(p):
    a = ajustes_ordenador()
    s = sitio()
    hay = bool(canal.canales()) and (s.raiz / "canal.json").exists()
    return {"producto": {**PRODUCTO, "repo": PRODUCTO.get("repo") if version.puede() else None}, "idioma": a.get("idioma"), "canal": s.canal if hay else None, "canales": canal.canales(), "propio": bool(s.propio), "perfil": canal.perfil() if hay else None, "marca": marca_(), "faltan": canal.faltan() if hay else ["nombre"], "tablero": tablero.tablero() if hay else [],
            "charla": E_.cola.charla[-150:], "cola": E_.cola.foto(), "piloto": E_.piloto.proximo() if hay else [], "problema": E_.piloto.error, "preguntas": las_preguntas() if hay else [], "conectado": bool(redes.clave()) if hay else False, "listo": bool(a.get("listo")),
            "so": "windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux", "puerto": PUERTO, "estilos": [muestra_de(e) for e in estilos.todos()], "formatos": FORMATOS, "redes": canal.REDES, "ia": agente.sesion()}


def marca_() -> dict:
    m = canal.marca()
    return {**m, **{k: tablero.web(sitio().raiz / m[k]) if m.get(k) and (sitio().raiz / m[k]).exists() else None for k in ("logo", "logo_claro") if m.get(k)}}


@ruta("GET", "/api/version")
def _version(p):
    return {"version": PRODUCTO["version"], "nueva": version.nueva(p.q.get("ya") == "1")}


@ruta("POST", "/api/actualiza")
def _actualiza(p):
    """Pone la versión nueva y se vuelve a abrir. La página espera y se recarga sola."""
    if E_.cola.foto()["trabajos"]:
        raise Fallo(dos("Hay algo en marcha. Espera a que acabe y actualiza después.", "Something is still running. Wait for it to finish, then update."))
    r = version.pon()
    threading.Timer(0.8, _reabre).start()
    return r


def _reabre() -> None:
    p = version.esta()
    escribe(VUELVE, {"en": time.time()})
    lanza, mas = APP / (p.get("lanza", p["nombre"]) + (".cmd" if os.name == "nt" else ".command")), ["--callado", *(["--puerto", str(PUERTO)] if PUERTO != CASERO else [])]
    if os.name == "nt":  # en su propia ventana, que se va sola cuando se cierra la app
        subprocess.Popen(f'cmd /d /c ""{lanza}" {" ".join(mas)}"', cwd=APP, creationflags=subprocess.CREATE_NEW_CONSOLE)  # type: ignore[attr-defined]
    elif sys.platform == "darwin" and PUERTO == CASERO:
        subprocess.Popen(["open", str(lanza)])
    else:
        subprocess.Popen([str(lanza), *mas], cwd=APP, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os._exit(0)


@ruta("GET", "/api/tablero")
def _tablero(p):
    return {"tablero": tablero.tablero(), "problema": E_.piloto.error, "piloto": E_.piloto.proximo()}


@ruta("GET", "/api/catalogo")
def _catalogo(p):
    cat = montar._catalogo()
    return {"piezas": cat, "ayudas": {} if ajustes_ordenador().get("idioma", "es") == "es" else lee(APP / "editor/capa/piezas/ayudas.en.json", {}), "formas": guias.formas(), "sonidos": {k: {x: v.get(x) for x in ("g", "d", "que", "para")} for k, v in efectos.catalogo().items()}, "voces": {k: list(v[1:3]) for k, v in voz.VOCES.items()}, "generos": generos.NOMBRES, "transiciones": montar.TRANSICIONES}


@ruta("GET", "/api/voz")
def _voz(p):
    """Cómo suena una voz: una frase, que se guarda para la próxima."""
    i = "en" if p.q.get("idioma") == "en" else "es"
    v = p.q["voz"]
    with tablero.pesado:
        x = voz.habla(p.q.get("texto", "")[:300] or {"es": f"Hola, soy {v.capitalize()}. Así sonaría tu próximo vídeo, sin que tengas que grabar nada.", "en": f"Hi, I'm {v.capitalize()}. This is how your next video would sound, without recording a thing."}[i], v, i)
    return p.archivo(x["ruta"], True)


@ruta("GET", "/api/musica")
def _musica(p):
    """Doce segundos de un género, compuestos aquí."""
    g = p.q["genero"]
    if g not in generos.GENEROS:
        raise Fallo("?")
    f = sitio().trabajo / f"musica/muestra_{g}.wav"
    with tablero.pesado:
        if not f.exists():
            import numpy as np
            import wave
            x = musica.compon({"genero": g}, 14.0, [])
            f.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(f), "wb") as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(comun.SR)
                w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return p.archivo(f, True)


@ruta("GET", "/api/ordenador")
def _ordenador(p):
    a = ajustes_ordenador()
    return {"taller": str(sitio().taller), "carpeta": str(sitio().raiz), "modelo": a.get("modelo", ""), "claves": {k: bool(a.get(k)) for k in ("pexels", "pixabay")} | {"zernio": bool(redes.clave())}, "copia": a.get(f"copia_{sitio().canal}", ""), "ocupa": tablero.ocupa(), "arranque": bool(a.get("arranque")), "espectador": a.get("espectador", True)}


@ruta("GET", "/api/sistema")
def _sistema(p):
    return sistema()


@ruta("GET", "/api/cuentas")
def _cuentas(p):
    return redes.cuentas()


@ruta("GET", "/api/numeros")
def _numeros(p):
    return redes.resumen()


@ruta("GET", "/api/ideas")
def _ideas(p):
    return lee(sitio().raiz / "datos/ideas.json", [])


@ruta("GET", "/api/conocimiento")
def _conocimiento(p):
    d = sitio().raiz / "conocimiento"
    return {f.stem: f.read_text("utf-8") for f in sorted(d.glob("*.md"))} if d.exists() else {}


@ruta("GET", "/api/video/{v}")
def _video(p, v):
    E_.ayudante.todo(codigo_de(v))
    return {**tablero.video(v, E_.versiones), "en_marcha": agente.en_marcha(E_.cola, codigo_de(v))}


@ruta("GET", "/api/vista/{v}")
def _vista(p, v):
    return tablero.vista(codigo_de(v), ya=p.q.get("ya") == "1")


@ruta("GET", "/api/dibujos/{v}")
def _dibujos(p, v):
    return tablero.dibujos(codigo_de(v), p.q.get("ya") != "1")


@ruta("GET", "/api/limpieza/{v}")
def _limpieza(p, v):
    return tablero.limpieza(codigo_de(v), float(p.q.get("silencio", 0.35)))


@ruta("GET", "/api/portadas/{v}")
def _portadas(p, v):
    c = codigo_de(v)
    f = sitio().obra(c) / f"{c}.mp4"
    f = f if f.exists() else sitio().obra(c) / f"{c}_rapido.mp4"
    try:
        return [{**x, "img": url(tablero.mini(f, x["t"]))} for x in entrega.mejores(c)]
    except FileNotFoundError:  # justo cuando se está haciendo de nuevo, o se ha liberado el espacio
        return []


@ruta("GET", "/api/candidatos/{v}")
def _candidatos(p, v):
    """Los trozos de un vídeo largo que prometen."""
    c = codigo_de(v)
    f = max((x for x in clips(c) if x.suffix.lower() in comun.VIDEO), key=lambda x: x.stat().st_size, default=None)
    if not f:
        raise Fallo(dos("Sube antes el vídeo largo", "Upload the long video first"))
    ya = [x for d in carpetas() if (x := canal.ficha(d.name).get("sale_de") or {}).get("video") == c]
    trozos = [dict(t, ya=any(min(t["a"], x["a"]) - max(t["de"], x["de"]) > 0.6 * (t["a"] - t["de"]) for x in ya)) for t in largo.candidatos(f)]
    return {"clip": f.name, "ruta": url(f), "trozos": trozos}


@ruta("GET", "/api/archivo")
def _archivo(p):
    return archivo.busca(p.q["que"], p.q.get("tipo", "foto"), p.q.get("forma") or None, 24) | {"pexels": bool(archivo.clave("pexels"))}


@ruta("GET", "/api/mini")
def _mini(p):
    return p.archivo(tablero.mini(tablero.ruta_clip(p.q["ruta"]), float(p.q["t"]) if p.q.get("t") else None, 840 if p.q.get("grande") else 280), True)


@ruta("GET", "/api/figura/{v}")
def _figura(p, v):
    """Un modelo en 3D: su foto, o la hoja con todos los lados. La primera vez hay que dibujarla."""
    with E_.figura:
        s = vistas.hoja_figura(codigo_de(v), tablero.ruta_clip(p.q["ruta"]))
    return p.archivo(s if p.q.get("grande") else s.with_suffix(".mini.jpg"), True)


@ruta("GET", "/api/ligero")
def _ligero(p):
    return p.archivo(tablero.ligero(tablero.ruta_clip(p.q["ruta"]), *(float(p.q[k]) for k in ("de", "a") if p.q.get("a"))), True)


# -- canal, marca y ordenador
@ruta("POST", "/api/canal")
def _canal(p):
    return {"canal": E_.abre_canal(p.d["nombre"], bool(p.d.get("nuevo")))}


@ruta("POST", "/api/perfil")
def _perfil(p):
    return canal.guarda_perfil(p.d)


@ruta("POST", "/api/marca")
def _marca(p):
    d = dict(p.d)
    for k in ("logo", "logo_claro"):  # lo que se ve en pantalla es una dirección; lo que se guarda, un archivo
        if isinstance(d.get(k), str) and d[k].startswith("/"):
            d.pop(k)
    canal.guarda_marca(d)
    return marca_()


@ruta("POST", "/api/marcaweb")
def _marcaweb(p):
    r = marcaweb.mira(p.d["url"])
    r["logos"] = [url(x) if isinstance(x, Path) else url(Path(x)) if not str(x).startswith(("http", "/_")) else x for x in r.get("logos", [])]
    return r


@ruta("POST", "/api/usalogo")
def _usalogo(p):
    f = tablero.ruta_clip(p.d["ruta"])
    s = sitio().marca / f"logo{f.suffix.lower()}"
    s.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(f, s)
    canal.guarda_marca({p.d.get("como", "logo"): f"marca/{s.name}"})
    return {**marca_(), "colores": marcaweb.de_imagen(s)}


@ruta("POST", "/api/ordenador")
def _pon_ordenador(p):
    d = p.d
    if sobra := set(d) - {"idioma", "modelo", "pexels", "pixabay", "zernio", "copia", "listo", "arranque", "taller", "espectador"}:
        raise Fallo(f"No conozco {', '.join(sorted(sobra))}")
    sale, c = {}, sitio().canal
    if d.get("zernio"):
        sale["cuentas"] = redes.cuentas(d["zernio"].strip())
    if "copia" in d and d["copia"] and not re.match(r"(https://|git@)[\w.-]+[:/][\w./-]+$", d["copia"].strip()):
        raise Fallo(dos("Eso no parece un repositorio: https://github.com/tu-usuario/tu-repo", "That doesn't look like a repository: https://github.com/you/your-repo"))
    if "arranque" in d:
        arranque(bool(d["arranque"]))
    if "taller" in d:
        t = Path(d["taller"]).expanduser()
        if not t.is_absolute():
            raise Fallo(dos("Escribe la ruta entera", "Type the full path"))
        t.mkdir(parents=True, exist_ok=True)
    canal.ajusta_ordenador(**{{"zernio": f"zernio_{c}", "copia": f"copia_{c}"}.get(k, k): v.strip() if isinstance(v, str) else v for k, v in d.items()})
    return {**sale, **BIEN}


def arranque(si: bool) -> None:
    """Que la app se abra sola al encender el ordenador."""
    n = PRODUCTO["nombre"]
    if os.name == "nt":
        f, t = Path(os.environ["APPDATA"]) / f"Microsoft/Windows/Start Menu/Programs/Startup/{n}.cmd", f'@echo off\r\nstart "" /min "{APP / "vc.cmd"}" app --callado\r\n'
    elif sys.platform == "darwin":
        f, t = Path.home() / "Library/LaunchAgents/app.videoclaud.plist", f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict><key>Label</key><string>app.videoclaud</string><key>ProgramArguments</key><array><string>{APP / "vc"}</string><string>app</string><string>--callado</string></array><key>RunAtLoad</key><true/></dict></plist>\n'
    else:
        f, t = Path.home() / f".config/autostart/{n}.desktop", f"[Desktop Entry]\nType=Application\nName={n}\nExec={APP / 'vc'} app --callado\n"
    if si:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t, "utf-8")
    else:
        f.unlink(missing_ok=True)


@ruta("POST", "/api/libera")
def _libera(p):
    if E_.cola.ocupada():
        raise Fallo(dos("Espera a que acabe lo que está en marcha", "Wait for the current job to finish"))
    return {"bytes": tablero.libera(bool(p.d.get("papelera")))}


@ruta("POST", "/api/instalar")
def _instalar(p):
    return instala(p.d.get("que"))


@ruta("POST", "/api/movil")
def _movil(p):
    return enciende_movil()


@ruta("POST", "/api/abrir")
def _abrir(p):
    """Una carpeta del canal, en el explorador de archivos."""
    base = sitio().raiz.resolve()
    d = (base / p.d["ruta"]).resolve()
    if not d.is_relative_to(base) or not d.is_dir():
        raise Fallo(dos("Esa carpeta no se puede abrir desde aquí", "That folder can't be opened from here"))
    os.startfile(d) if os.name == "nt" else subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(d)])  # type: ignore[attr-defined]
    return BIEN


@ruta("POST", "/api/recuerda")
def _recuerda(p):
    canal.recuerda(p.d["que"])
    return BIEN


@ruta("POST", "/api/conocimiento")
def _pon_conocimiento(p):
    f = re.sub(r"\W", "", p.d["nombre"])
    (sitio().raiz / "conocimiento").mkdir(parents=True, exist_ok=True)
    (sitio().raiz / f"conocimiento/{f}.md").write_text(p.d["texto"], "utf-8")
    return BIEN


@ruta("POST", "/api/ideas")
def _pon_ideas(p):
    escribe(sitio().raiz / "datos/ideas.json", p.d["ideas"])
    return BIEN


@ruta("POST", "/api/estilopropio")
def _estilopropio(p):
    """Un estilo tuyo a partir de otro: mismos movimientos, tus colores y letras."""
    id_ = comun.limpia_nombre(p.d["nombre"])[:40]
    base = p.d["parte_de"]
    if not id_ or id_ in estilos.carpetas():
        raise Fallo(dos("Ponle un nombre que no exista ya", "Give it a name that isn't taken"))
    estilos.lee_estilo(base)
    e = {"parte_de": base, "nombre": {"es": p.d["nombre"], "en": p.d["nombre"]}, **{k: p.d[k] for k in ("paletas", "fuentes", "lema") if p.d.get(k)}}
    escribe(sitio().raiz / f"estilos/{id_}/estilo.json", e)
    estilos.lee_estilo(id_)
    return {"id": id_, "estilos": [muestra_de(x) for x in estilos.todos()]}


# -- vídeos
@ruta("POST", "/api/nuevo")
def _nuevo(p):
    d = p.d
    c = canal.nuevo(d["titulo"], d.get("tipo", "clips"), d.get("encargo"))
    return {"id": c}


@ruta("POST", "/api/ejemplo")
def _ejemplo(p):
    """El vídeo de muestra de un estilo, ya montado, como uno más del canal."""
    c = ejemplo.crea(p.d["estilo"])
    E_.versiones.mira(c, "programa")
    return {"id": c}


@ruta("POST", "/api/ficha/{v}")
def _ficha(p, v):
    c = codigo_de(v)
    k = {x: p.d[x] for x in ("titulo", "tipo", "estado") if x in p.d}
    if "dia" in p.d:  # el día en el que se quiere que salga
        k["dia"] = dt.date.fromisoformat(p.d["dia"]).isoformat() if p.d["dia"] else None
    if "espera" in p.d:  # lo que tiene que pasar antes de poder grabarlo
        k["espera"] = " ".join(str(p.d["espera"] or "").split())[:200] or None
    if "voces" in p.d:
        k["voces"] = {str(int(a)): " ".join(str(b).split())[:80] for a, b in p.d["voces"].items() if str(b).strip()} or None
    if "encargo" in p.d:
        k["encargo"] = {**canal.ficha(c)["encargo"], **p.d["encargo"]}
        k["encargo"] = {a: b for a, b in k["encargo"].items() if b not in (None, "")}
    return canal.pon(c, **k)


@ruta("POST", "/api/guion/{v}")
def _guion(p, v):
    escribe(carpeta(v) / "guion.json", p.d["guion"])
    return BIEN


@ruta("POST", "/api/notas/{v}")
def _notas(p, v):
    escribe(carpeta(v) / "notas.json", [{"t": round(float(n["t"]), 2), "texto": str(n["texto"])[:600], "hecha": bool(n.get("hecha"))} for n in p.d["notas"]])
    return BIEN


@ruta("POST", "/api/borra/{v}")
def _borra(p, v):
    if agente.en_marcha(E_.cola, codigo_de(v)):
        raise Fallo(dos("Páralo antes de tirarlo", "Stop it before you bin it"))
    canal.borra(v)
    E_.versiones.memo.pop((sitio().canal, codigo_de(v)), None)
    return BIEN


@ruta("POST", "/api/hermano/{v}")
def _hermano(p, v):
    d = p.d
    return {"id": canal.hermano(v, d["que"], d.get("titulo"), d["montaje"] if isinstance(d.get("montaje"), dict) else None, **(d.get("encargo") or {}))}


@ruta("POST", "/api/borrador/{v}")
def _borrador(p, v):
    """Un primer montaje en menos de un minuto, para tener algo delante mientras la IA piensa."""
    c = codigo_de(v)
    e = p.d.get("estilo") or canal.ficha(c)["encargo"].get("estilo")
    return {"id": E_.cola.orden(c, [["borrador", c, "--pisa", *(["--estilo", e] if e and e != "auto" else [])]], dos("Prepara un primer montaje para que veas algo ya", "Prepares a first cut so you can see something right away"))["id"]}


@ruta("POST", "/api/montaje/{v}")
def _montaje(p, v):
    c = codigo_de(v)
    x = E_.versiones.guarda(c, p.d["montaje"], p.d.get("base"))
    E_.version(c, x, p.d.get("desde"))
    return {"version": x["id"], "montaje": x["montaje"]}


@ruta("POST", "/api/toque/{v}")
def _toque(p, v):
    c = codigo_de(v)
    x, marca = E_.versiones.toca(c, p.d["ops"], p.d.get("base"))
    E_.version(c, x, p.d.get("desde"))
    return {"version": x["id"], "montaje": x["montaje"], "marca": marca}


@ruta("POST", "/api/version/{v}")
def _version(p, v):
    c = codigo_de(v)
    x = next((x for x in E_.versiones.lista(c) if x["n"] == p.d["n"]), None)
    if not x:
        raise Fallo(dos("Esa versión ya no está", "That version is gone"))
    E_.version(c, E_.versiones.guarda(c, x["montaje"], None))
    return BIEN


@ruta("POST", "/api/palabra")
def _palabra(p):
    """Algo que se ha oído mal: se corrige aquí y en todos los vídeos que vengan."""
    f, mal = sitio().raiz / "diccionario.json", p.d["mal"].strip(".,;:!?¡¿«»\"' ").lower()
    if not mal:
        raise Fallo(dos("Escribe la palabra", "Type the word"))
    escribe(f, {**lee(f, {}), mal: p.d["bien"].strip()})
    return BIEN


@ruta("GET", "/api/pronuncia")
def _pronunciadas(p):
    return lee(sitio().raiz / "pronuncia.json", {})


@ruta("POST", "/api/pronuncia")
def _pronuncia(p):
    """Cómo suena un nombre: así lo dirán las voces de IA en todos los vídeos del canal. Vacío, como se escribe."""
    f, que, suena = sitio().raiz / "pronuncia.json", p.d["que"].strip().lower(), p.d["suena"].strip()
    escribe(f, {k: v for k, v in {**lee(f, {}), que: suena}.items() if k and v and k != v.lower()})
    return BIEN


@ruta("POST", "/api/final/{v}")
def _final(p, v):
    fs = [f for f in p.d.get("formatos", []) if f in FORMATOS]
    return {"id": agente.orden_final(E_.cola, v, fs)["id"]}


@ruta("POST", "/api/fuera/{v}")
def _fuera(p, v):
    """Que lo vea alguien que no sabe nada y cuente lo que ha entendido."""
    c = codigo_de(v)
    if not agente.sesion()["dentro"]:
        raise Fallo(dos("Para esto hace falta Claude. Entra desde Ajustes → Este ordenador.", "This needs Claude. Sign in from Settings → This computer."))
    ya = (sitio().obra(c) / f"{c}.mp4").exists() and vale(lee(sitio().obra(c) / "final.json", {}).get("de"), lee(carpeta(c) / "montaje.json"), c)
    return {"id": E_.cola.orden(c, [["revisar", c, "--fuera", "--siempre"]] if ya else [["montar", c, "--rapido"], ["revisar", c, "--rapido", "--fuera", "--siempre"]], dos("Lo mira alguien que no sabe nada del vídeo", "Someone who knows nothing about it is watching the video"))["id"]}


@ruta("POST", "/api/portada/{v}")
def _portada(p, v):
    c, d = codigo_de(v), p.d
    m = lee(carpeta(c) / "montaje.json")
    m["portada"] = {k: x for k, x in {**(m.get("portada") or {}), **{k: d[k] for k in ("en", "texto", "detras", "sub", "sobre", "pos", "tam") if k in d}}.items() if x is not None and (x != "" or k == "texto")}
    E_.version(c, E_.versiones.guarda(c, m, None))
    with tablero.pesado:
        f = entrega.portada(c)
    fin = sitio().publicar / carpeta(c).name
    if fin.exists():
        shutil.copy(f, fin / "portada.jpg")
    return {"img": tablero.web(f)}


@ruta("POST", "/api/paquete/{v}")
def _paquete(p, v):
    c = codigo_de(v)
    return {"id": E_.cola.orden(c, [["paquete", c]], dos("Prepara la carpeta para Premiere, DaVinci o Final Cut", "Prepares the folder for Premiere, DaVinci or Final Cut"), lambda bien: bien and E_.cola.dice("bien", dos(f"{c}: el paquete está en la carpeta «exportar».", f"{c}: the package is in the “exportar” folder.")))["id"], "ruta": f"exportar/{carpeta(c).name}"}


@ruta("POST", "/api/carrusel/{v}")
def _carrusel(p, v):
    c, f = codigo_de(v), p.d.get("formato")
    return {"id": E_.cola.orden(c, [["carrusel", c, *(["--de-nuevo"] if p.d.get("nuevo") else []), *(["--formato", f] if f in FORMATOS else [])]], dos("Saca un carrusel de fotos del vídeo", "Turns the video into a photo carousel"))["id"]}


@ruta("POST", "/api/audio/{v}")
def _audio(p, v):
    return {"url": tablero.web(entrega.audio(codigo_de(v)))}


@ruta("GET", "/api/subtitulos/{v}")
def _subtitulos(p, v):
    f = entrega.subtitulos(codigo_de(v), "vtt" if p.q.get("ext") == "vtt" else "srt")
    return p.manda(f.read_bytes(), "text/plain; charset=utf-8", Content_Disposition=f'attachment; filename="{f.name}"')


@ruta("POST", "/api/textos/{v}")
def _textos(p, v):
    escribe(carpeta(v) / "publicacion.json", {**entrega.textos(v), **{k: p.d[k] for k in ("titulo", "texto", "redes", "descripcion", "etiquetas", "comentario") if k in p.d}})
    return BIEN


@ruta("POST", "/api/sacar/{v}")
def _sacar(p, v):
    c = codigo_de(v)
    return {"videos": largo.saca(c, p.d["trozos"], p.d.get("estilo"))}


@ruta("POST", "/api/baja/{v}")
def _baja(p, v):
    return {"nombre": archivo.baja(v, p.d["clave"]).name}


@ruta("POST", "/api/clip/{v}")
def _clip(p, v):
    """Asignar un clip a un plano del guion, o quitarlo (va a la papelera, no se borra)."""
    c, d = codigo_de(v), p.d
    f = tablero.ruta_clip(d["ruta"])
    if f not in [x.resolve() for x in (*clips(c), *comun.figuras(c))]:
        raise Fallo(dos("Ese clip no es de este vídeo", "That clip isn't from this video"))
    limpio = tablero.PLANO.sub("", f.name)
    destino = sitio().trabajo / "papelera" / f"{int(time.time())}-{c}" / f.name if d.get("quita") else f.with_name((f"p{int(d['plano'])}_" if d.get("plano") else "") + limpio)
    if destino.exists() and destino != f:
        raise Fallo(dos("Ya hay un clip con ese nombre", "There's already a clip with that name"))
    destino.parent.mkdir(parents=True, exist_ok=True)
    comun.mueve(f, destino)
    if (m := lee(carpeta(c) / "montaje.json")) and not d.get("quita") and destino != f:  # que el montaje siga encontrándolo
        t = json.dumps(m, ensure_ascii=False).replace(json.dumps(f.name, ensure_ascii=False), json.dumps(destino.name, ensure_ascii=False))
        escribe(carpeta(c) / "montaje.json", json.loads(t))
    return {"nombre": destino.name}


@ruta("POST", "/api/referencia")
def _referencia(p):
    f = tablero.ruta_clip(p.d["ruta"])
    return {**referencia.estudia(f), "archivo": comun.nombra(f)}


# -- la IA
@ruta("POST", "/api/pide")
def _pide(p):
    d = p.d
    tipo, v = d.get("tipo", "libre"), d.get("video")
    if tipo not in agente.encargos():
        raise Fallo(dos("No sé hacer eso", "I don't know how to do that"))
    if dicho := d.get("dicho"):
        E_.cola.dice("tú", dicho, video=v)
    return {"id": E_.cola.pon(tipo, v, d.get("extra") or d.get("dicho") or "", al_acabar=_rehace(v) if v and tipo == "pulir" else None)["id"]}


def _rehace(v: str):
    """Si el vídeo ya estaba hecho y la IA lo arregla, se vuelve a hacer solo: nadie tiene que acordarse de sacarlo otra vez."""
    c, donde = codigo_de(v), sitio().canal
    if not entrega.al_dia(c):
        return None

    def fin(bien: bool) -> None:
        if bien and sitio().canal == donde and entrega.al_dia(c) is False and not any(t["video"] and codigo_de(t["video"]) == c for t in E_.cola.foto()["trabajos"]):
            agente.orden_final(E_.cola, c)
    return fin


@ruta("POST", "/api/para")
def _para(p):
    E_.cola.para(p.d.get("id"))
    return BIEN


@ruta("POST", "/api/respuesta")
def _respuesta(p):
    f = sitio().trabajo / "preguntas" / f"{int(p.d['id'])}.json"
    x = lee(f)
    if not x:
        raise Fallo(dos("Esa pregunta ya no hace falta", "That question is no longer needed"))
    escribe(f, {**x, "respuesta": str(p.d["respuesta"])[:800]})
    E_.cola.dice("tú", f"{x['texto']}\n**{p.d['respuesta']}**", video=x.get("video"))
    E_.avisa("preguntas", las_preguntas())
    return BIEN


# -- publicar
@ruta("POST", "/api/numeros")
def _trae_numeros(p):
    return redes.numeros()


@ruta("POST", "/api/publicar/{v}")
def _publicar(p, v):
    d = p.d
    if d.get("visto") is not True:
        raise Fallo(dos("Antes de publicar hay que verlo entero", "Watch it through before publishing"))
    x = redes.programa(codigo_de(v), [k for k in d["redes"] if k in redes.REDES], d.get("cuando"), bool(d.get("promocion")), d.get("zona"))
    E_.avisa("tablero", {"videos": [codigo_de(v)]})
    return x


@ruta("POST", "/api/apunta/{v}")
def _apunta(p, v):
    u = (p.d.get("url") or "").strip()
    if u and not re.match(r"https://[\w.-]+/", u):
        raise Fallo(dos("Pega el enlace entero, con https://", "Paste the full link, with https://"))
    x = redes.publicado_a_mano(codigo_de(v), p.d["red"], u or None)
    E_.avisa("tablero", {"videos": [codigo_de(v)]})
    return x


# ---------------------------------------------------------------- las respuestas
class Peticion(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = PRODUCTO["nombre"], ""
    alguien = False  # ¿ha pedido algo ya alguna ventana?

    def log_message(self, *a):
        pass

    # -- piezas
    def manda(self, cuerpo, tipo="application/json; charset=utf-8", codigo=200, **cab):
        b = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        for k, v in cab.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def archivo(self, p: Path, fijo: bool = False):
        """Con trozos (Range): sin eso el navegador no puede saltar por un vídeo."""
        if not p.is_file():
            return self.manda({"error": "No existe"}, codigo=404)
        n, ini, fin, cod = p.stat().st_size, 0, None, 200
        if m := re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "")):
            if m[1] or m[2]:
                ini = int(m[1]) if m[1] else max(0, n - int(m[2]))
                fin, cod = min(int(m[2]), n - 1) if m[1] and m[2] else n - 1, 206
                if ini >= n:
                    return self.manda(b"", codigo=416, Content_Range=f"bytes */{n}")
        fin = n - 1 if fin is None else fin
        self.send_response(cod)
        self.send_header("Content-Type", (mimetypes.guess_type(p.name)[0] or "application/octet-stream") + ("; charset=utf-8" if p.suffix in (".html", ".js", ".mjs", ".css") else ""))
        self.send_header("Content-Length", str(max(0, fin - ini + 1)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "max-age=31536000, immutable" if fijo else "no-cache")
        if cod == 206:
            self.send_header("Content-Range", f"bytes {ini}-{fin}/{n}")
        self.end_headers()
        if self.command == "HEAD":
            return None
        with lector(p) as f:
            f.seek(ini)
            quedan = fin - ini + 1
            while quedan > 0 and (b := f.read(min(1 << 18, quedan))):
                self.wfile.write(b)
                quedan -= len(b)

    def json(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 5_000_000:
            raise Fallo("Demasiado grande")
        return json.loads(self.rfile.read(n) or b"{}")

    def recibe(self, d: Path, nombre: str) -> Path:
        """Escribe el archivo según llega: un vídeo de 4K no cabe en la memoria."""
        nombre = re.sub(r"[^\w.\- ()]", "_", Path(nombre.replace("\\", "/")).name).strip(". ")[-90:]
        if Path(nombre).suffix.lower() not in VALE:
            raise Fallo(dos(f"«{nombre}» no es un vídeo, una foto, un audio ni un modelo 3D (.glb o .stl)", f"“{nombre}” isn't a video, a photo, audio or a 3D model (.glb or .stl)"))
        n = int(self.headers.get("Content-Length") or 0)
        d.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(d).free < n + 500_000_000:
            raise Fallo(dos("No queda sitio en el disco", "The disk is full"))
        s, k = d / nombre, 2
        while s.exists():
            s, k = d / f"{Path(nombre).stem}_{k}{Path(nombre).suffix}", k + 1
        tmp = s.with_name(s.name + ".subiendo")
        try:
            with tmp.open("wb") as f:
                while n > 0:
                    b = self.rfile.read(min(1 << 20, n))
                    if not b:
                        raise Fallo(dos("Se ha cortado la subida", "The upload was cut off"))
                    f.write(b)
                    n -= len(b)
            tmp.replace(s)
        finally:
            tmp.unlink(missing_ok=True)
        return s

    def guarda_clip(self, c: str, nombre: str, plano: str | None) -> Path:
        g = sitio().grabaciones
        d = g[0] / codigo_de(c) if g else carpeta(c) / "clips"
        return self.recibe(d, (f"p{int(plano)}_" if plano and plano.isdigit() else "") + nombre)

    def intenta(self, que):
        try:
            que()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True
        except (Fallo, KeyError) as e:
            self.close_connection = True
            self.manda({"error": str(e) if isinstance(e, Fallo) else f"Falta {e}"}, codigo=400)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self.close_connection = True
            try:
                self.manda({"error": f"{type(e).__name__}: {e}"}, codigo=500)
            except OSError:
                pass

    # -- quién puede
    def de_casa(self) -> str | None:
        """«app»: la página, en 127.0.0.1. «previa»: la vista previa, en localhost, que es otro origen y no puede pedir nada: ahí
        corren animaciones escritas por la IA. Otra web abierta en el navegador no puede mandar nada."""
        aqui = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") == f"localhost:{self.server.server_port}":
            return "previa" if self.command in ("GET", "HEAD") else None
        if self.headers.get("Host") != aqui:
            return None
        if self.command in ("GET", "HEAD"):
            return "app" if self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin") or not self.path.startswith("/api/") else None
        return "app" if self.headers.get("X-VC") == "1" and self.headers.get("Origin", f"http://{aqui}") == f"http://{aqui}" else None

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        self.quien = self.de_casa()
        if not self.quien:
            return self.manda({"error": "No"}, codigo=403)
        Peticion.alguien = True
        u = urllib.parse.urlsplit(self.path)
        self.q = dict(urllib.parse.parse_qsl(u.query))
        self.intenta(lambda: self.lee_(urllib.parse.unquote(u.path), u.path))

    def do_POST(self):
        if self.de_casa() != "app":
            self.close_connection = True
            return self.manda({"error": "No"}, codigo=403)
        u = urllib.parse.urlsplit(self.path)
        self.q = dict(urllib.parse.parse_qsl(u.query))
        self.intenta(lambda: self.haz(urllib.parse.unquote(u.path)))

    def lee_(self, r: str, cruda: str):
        if r.startswith(("/editor/", "/node_modules/", "/_t/", "/_c/")):
            if r.startswith("/_c/") and any(x.startswith(".") for x in r[4:].split("/")):
                return self.manda({"error": "No"}, codigo=403)
            f = de_url(cruda)
            return self.archivo(f, r.startswith("/_t/")) if f else self.manda({"error": "No existe"}, codigo=404)
        if self.quien != "app":
            return self.manda({"error": "No"}, codigo=403)
        if r == "/":
            return self.archivo(WEB / "index.html")
        if r.startswith("/web/"):
            f = (WEB / r[5:]).resolve()
            return self.archivo(f) if f.is_relative_to(WEB.resolve()) else self.manda({"error": "No"}, codigo=403)
        if r == "/api/eventos":
            return self.eventos()
        return self.reparte("GET", r)

    def reparte(self, metodo: str, r: str):
        for m, patron, f in RUTAS:
            if m == metodo and (x := patron.fullmatch(r)):
                sale = f(self, *x.groups())
                return self.manda(sale) if sale is not None else None
        return self.manda({"error": "No existe"}, codigo=404)

    def eventos(self):
        q: queue.Queue = queue.Queue(2000)
        E_.oyentes.append(q)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            self.wfile.write(b": hola\n\n")
            self.wfile.flush()
            while True:
                try:
                    m = q.get(timeout=15)
                    self.wfile.write(f"data: {m}\n\n".encode("utf-8"))
                except queue.Empty:
                    self.wfile.write(b": sigo\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            E_.oyentes.remove(q)

    # -- hacer
    def haz(self, r: str):
        if r == "/api/subir":
            return self.manda(self.sube())
        self.d = self.json()
        return self.reparte("POST", r)

    def sube(self) -> dict:
        """Un clip para un vídeo; o, con `para`, un logo, una canción, una letra, una captura o un vídeo de referencia."""
        n, para, s = self.q["nombre"], self.q.get("para"), sitio()
        if para:
            d = {"logo": s.marca, "logo_claro": s.marca, "musica": s.musica, "captura": s.trabajo / "capturas", "referencia": s.trabajo / "referencias", "largo": s.trabajo / "referencias"}.get(para)
            if not d:
                raise Fallo("?")
            f = self.recibe(d, n)
            if para.startswith("logo"):
                canal.guarda_marca({para: f"marca/{f.name}"})
                return {**marca_(), "colores": marcaweb.de_imagen(f)}
            return {"nombre": f.name, "ruta": url(f)}
        c = codigo_de(self.q["video"])
        if self.q.get("grabado"):  # viene de la grabadora de la app
            tmp = self.recibe(s.trabajo / "tmp", n)
            d = s.grabaciones[0] / c if s.grabaciones else carpeta(c) / "clips"
            d.mkdir(parents=True, exist_ok=True)
            base, k = (f"p{int(self.q['plano'])}_" if self.q.get("plano") else "") + Path(n).stem, 1
            while (f := d / f"{base}_{k}.mp4").exists():
                k += 1
            f = tablero.convierte(tmp, f)
        else:
            f = self.guarda_clip(c, n, self.q.get("plano"))
        E_.ayudante.pon(c, f)
        return {"nombre": f.name, "ruta": url(f)}


# ---------------------------------------------------------------- el móvil
class _Callado(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # en Windows dejaría abrir dos a la vez en la misma puerta

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)  # el de siempre pregunta además cómo se llama el ordenador, y en un Mac eso puede tardar medio minuto
        self.server_name, self.server_port = self.server_address[:2]

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], OSError):  # que el navegador corte una descarga es lo normal
            super().handle_error(request, client_address)


class Movil(Peticion):
    """Otra puerta, abierta a la wifi de casa. Solo con la llave, y solo lo de grabar."""

    def permitido(self) -> str | None:
        u = urllib.parse.urlsplit(self.path)
        self.q = dict(urllib.parse.parse_qsl(u.query))
        m = re.fullmatch(r"/m/([\w-]+)(/.*)", urllib.parse.unquote(u.path))
        return m[2] if m and hmac.compare_digest(m[1].encode(), self.server.llave.encode()) else None

    def do_GET(self):
        r = self.permitido()
        if r is None:
            return self.manda(b"No", "text/plain", 403)
        self.intenta(lambda: self.pide(r))

    @staticmethod
    def listo(v: dict) -> dict:
        """Lo que hace falta para publicarlo a mano desde el móvil. `textos`: [lo que pone el botón, lo que copia]."""
        suyas, c, s = [k for k in canal.REDES if canal.perfil()["redes"].get(k)] or ["tiktok", "instagram", "youtube"], v["id"], []
        for k in suyas:
            if x := entrega.texto_para(c, k):
                s += [[dos("Copiar el título de YouTube", "Copy the YouTube title"), entrega.titulo_youtube(c)]] if k == "youtube" else []
                s.append([dos("Copiar para ", "Copy for ") + canal.REDES[k], x])
        if s and (x := entrega.textos(c).get("comentario")):
            s.append([dos("Copiar el primer comentario", "Copy the first comment"), x])
        return {"id": c, "titulo": v["titulo"], "portada": bool(v["portada"]), "textos": s}

    def pide(self, r: str):
        if r == "/":
            return self.archivo(WEB / "movil.html")
        if r == "/fuente.woff2":
            return self.archivo(APP / "editor/capa/fuentes/inter-tight.woff2", True)
        if r == "/lista":
            t = tablero.tablero()
            grabar = []
            for v in t:
                if v["estado"] in ("idea", "guion", "grabado") or (v["estado"] == "montando" and v["planos"] > v["hechos"]) or v["id"] == self.q.get("video"):
                    g = canal.guion(v["id"])
                    hechos = [x["plano"] for x in tablero.lista_clips(v["id"])]
                    grabar.append({k: v[k] for k in ("id", "titulo", "clips", "espera")} | {k: g.get(k) for k in ("necesita", "donde", "ojo")} | {"planos": [{"n": i, "clips": hechos.count(i), **{k: x.get(k) for k in ("ve", "dice", "consejo", "tipo", "segundos")}} for i, x in enumerate(g.get("planos", []), 1) if x.get("tipo") != "dibujo"]})
            grabar = sorted(grabar[::-1], key=lambda x: bool(x["espera"]))  # lo que aún no se puede grabar, al final
            return self.manda({"nombre": PRODUCTO["nombre"], "idioma": ajustes_ordenador().get("idioma", "es"), "color": canal.marca().get("color"), "grabar": grabar, "ver": [self.listo(v) for v in t if v["final"]][::-1]})
        if m := re.fullmatch(r"/(video|portada)/(V\d+)\.(mp4|jpg)", r):
            return self.archivo(sitio().publicar / carpeta(m[2]).name / ("portada.jpg" if m[1] == "portada" else f"{m[2]}.mp4"))
        return self.manda(b"No", "text/plain", 404)

    def do_POST(self):
        if self.permitido() != "/subir":
            self.close_connection = True
            return self.manda(b"No", "text/plain", 403)
        self.intenta(self.sube_movil)

    def sube_movil(self):
        c = codigo_de(self.q["video"])
        f = self.guarda_clip(c, self.q["nombre"], self.q.get("plano"))
        E_.ayudante.pon(c, f)
        u, que = E_.cola.charla[-1] if E_.cola.charla else {}, canal.ficha(c)["titulo"]
        if u.get("movil") == c and time.time() - u["cuando"] < 1800:  # de veinte clips seguidos, un solo aviso
            n = u["n"] + 1
            E_.cola.corrige(u, n=n, texto=dos(f"Han llegado {n} clips del móvil para «{que}».", f"{n} clips have arrived from your phone for “{que}”."))
        else:
            plano = dos(f", plano {self.q['plano']}", f", shot {self.q['plano']}") if self.q.get("plano") else ""
            E_.cola.dice("aviso", dos(f"Ha llegado un clip del móvil para «{que}»", f"A clip has arrived from your phone for “{que}”") + plano + ".", video=c, movil=c, n=1)
        self.manda({"nombre": f.name})


def enciende_movil() -> dict:
    if not E_.movil:
        llave = ajustes_ordenador().get("llave_movil") or secrets.token_urlsafe(18)
        canal.ajusta_ordenador(llave_movil=llave)
        for n in range(1, 30):  # la puerta de al lado; si la tiene cogida otro programa, la siguiente
            try:
                s = _Callado(("0.0.0.0", PUERTO + n), Movil)
                break
            except OSError:
                continue
        else:
            raise Fallo(dos("No encuentro por dónde conectar el móvil: reinicia el ordenador y prueba otra vez.", "Can't find a way to connect your phone: restart your computer and try again."))
        s.llave = llave
        threading.Thread(target=s.serve_forever, daemon=True).start()
        E_.movil = s
    return {"url": f"http://{ip_local()}:{E_.movil.server_address[1]}/m/{E_.movil.llave}/"}


# ---------------------------------------------------------------- abrir
def abre_ventana(u: str) -> None:
    """Como una app, sin barras, si hay Edge o Chrome."""
    import webbrowser
    if os.name == "nt":
        hay = [os.path.expandvars(b) for b in (r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%LocalAppData%\Google\Chrome\Application\chrome.exe")]
    elif sys.platform == "darwin":
        hay = [f"{b}/Applications/{x}.app/Contents/MacOS/{x}" for x in ("Google Chrome", "Microsoft Edge", "Chromium", "Brave Browser") for b in ("", str(Path.home()))]
    else:
        hay = [p for x in ("google-chrome", "google-chrome-stable", "microsoft-edge", "chromium", "chromium-browser", "brave-browser") if (p := shutil.which(x))]
    for p in hay:
        if os.path.exists(p):
            subprocess.Popen([p, f"--app={u}", "--window-size=1560,960"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "NORMAL_PRIORITY_CLASS", 0))
            return
    webbrowser.open(u)


def _sin_estorbar() -> None:
    """Dibujar un vídeo usa el ordenador entero. Que lo haga con lo que sobre: la ventana y lo demás que la persona tenga abierto van primero."""
    try:
        if os.name == "nt":
            import ctypes
            k = ctypes.WinDLL("kernel32")
            k.GetCurrentProcess.restype, k.SetPriorityClass.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint32]
            k.SetPriorityClass(k.GetCurrentProcess(), subprocess.BELOW_NORMAL_PRIORITY_CLASS)  # lo que lance lo hereda
        else:
            os.setpriority(os.PRIO_PROCESS, 0, 6)
    except (OSError, AttributeError):
        pass


def abre(callado: bool = False, puerto: int | None = None) -> None:
    global E_, PUERTO
    PUERTO = puerto or PUERTO
    if e := extension():
        for metodo, patron, f in getattr(e, "RUTAS", []):
            ruta(metodo, patron)(f)
    u = f"http://127.0.0.1:{PUERTO}/"
    vuelve = time.time() - lee(VUELVE, {}).get("en", 0) < 3600  # se acaba de actualizar: la ventana de antes sigue abierta, esperándola
    VUELVE.unlink(missing_ok=True)
    for i in range(40 if vuelve else 1):
        try:
            s = _Callado(("127.0.0.1", PUERTO), Peticion)
            break
        except OSError:
            if vuelve:  # la de antes aún se está yendo
                time.sleep(0.25)
    else:
        di(dos("Ya está abierta.", "It's already open."))
        if not callado:
            abre_ventana(u)
        return
    try:  # «localhost» puede ir por IPv6
        class Seis(_Callado):
            address_family = socket.AF_INET6
        threading.Thread(target=Seis(("::1", PUERTO), Peticion).serve_forever, daemon=True).start()
    except OSError:
        pass
    if vuelve:
        threading.Timer(8, lambda: Peticion.alguien or abre_ventana(u)).start()  # y si la han cerrado, otra
    elif not callado:
        abre_ventana(u)  # lo que tarde el navegador en abrirse le sobra a esto para estar listo
    _sin_estorbar()
    E_ = Estudio()
    threading.Thread(target=E_.vigila, daemon=True).start()
    if not os.environ.get("VC_SIN_PILOTO"):
        E_.piloto.arranca()
    di(dos(f"{PRODUCTO['nombre']} está en {u}\nDeja esta ventana abierta mientras trabajas. Para cerrarlo, ciérrala.", f"{PRODUCTO['nombre']} is running at {u}\nKeep this window open while you work. Close it to quit."))
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        E_.cola.para()


__all__ = ["abre", "carpetas", "texto"]
