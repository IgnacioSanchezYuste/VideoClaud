"""La IA trabajando a la vista: lanza el Claude Code que tiene instalado la persona, con su propia cuenta, y cuenta en cristiano
cada cosa que hace. También la cola: un trabajo cada vez."""
from __future__ import annotations

import json
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from nucleo import canal, comun, entrega
from nucleo.comun import APP, Fallo, abrevia, ajustes_ordenador, carpeta, claude, codigo_de, dos, extension, lee, sitio

SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
AQUI = Path(__file__).parent

# Lo que se le pide a la IA. {v}: el vídeo; {extra}: lo que ha escrito la persona o la app; {d}: la carpeta del vídeo
ENCARGOS = {
    "direcciones": "Antes de montar {v}, propón tres maneras distintas de contarlo para que la persona elija. Lee `vc guia direcciones` y mira el material (`vc material {v}`; si no hay clips, sáltatelo). Escribe `{d}/propuestas.json` y no montes nada todavía.\n\n{extra}",
    "editar": "Edita {v} de principio a fin, siguiendo `vc guia editar`. Empieza por `vc material {v}`. Lo primero es que se entienda a la primera: quién es, de qué va y por qué importa, con la cámara quieta y sin nada en pantalla que no signifique algo. Si ya hay un `montaje.json` hecho solo por el programa, es un borrador: aprovecha los cortes buenos y mejora lo que de verdad cambia un vídeo: por dónde empieza, el orden, lo que se enseña y lo que sobra. Déjalo entregado (`vc entregar {v}`).\n\n{extra}",
    "ia": "Haz {v} entero sin que nadie grabe nada, siguiendo `vc guia sin-grabar`: guion con voz de IA, escenas dibujadas, mapas, datos, fotos y vídeos libres. Lo tiene que entender alguien que no sabe nada del tema. Si la persona ha dejado algo suyo (su producto, un modelo en 3D, fotos), es lo que quiere que salga: míralo antes con `vc material {v}`. Déjalo entregado (`vc entregar {v}`).\n\n{extra}",
    "guion": "Escribe el guion de {v} con `vc guia guion` y guárdalo en `{d}/guion.json`. No montes nada.\n\n{extra}",
    "largo": "{v} es un vídeo largo. Sigue `vc guia cortos`: saca los mejores trozos y móntalos como vídeos cortos que se entiendan solos.\n\n{extra}",
    "notas": "La persona ha dejado notas sobre la línea de tiempo de {v}. Haz todas, en orden, y nada más; marca cada una con `\"hecha\": true` en `{d}/notas.json` según la acabes. Mira cómo queda cada cambio con `vc foto {v}`.\n\n{extra}",
    "pulir": "{v} ya está montado, pero se puede mejorar. Míralo como quien lo ve por primera vez y no sabe nada (`vc montar {v} --rapido`, `vc revisar {v} --rapido --fuera` y las hojas) y apunta los cinco puntos más flojos. Primero quita: lo que no se entiende, los zooms, los efectos y los textos de más. Después añade solo lo que ayude a seguirlo. Vuelve a mirarlo antes de darlo por bueno. No cambies lo que ha tocado la persona.\n\n{extra}",
    "ganchos": "Prepara otros tres principios para {v}, distintos de verdad (pregunta, dato, conflicto, resultado antes que proceso…), siguiendo `vc guia ganchos`. Cada uno es otra versión del vídeo (`vc version {v} \"gancho B\"`) en la que solo cambian los tres primeros segundos. Entrégalos.\n\n{extra}",
    "textos": "Escribe los textos para publicar {v} con `vc guia textos` y guárdalos en `{d}/publicacion.json`.\n\n{extra}",
    "carrusel": "Haz el carrusel de {v} siguiendo `vc guia carrusel`: otra pieza que se entiende sin haber visto el vídeo, con su mismo estilo. Escribe `{d}/carrusel.json`, sácalo con `vc carrusel {v}` y mira todas las láminas.\n\n{extra}",
    "traducir": "Traduce {v} siguiendo `vc guia traducir`: {extra}",
    "ideas": "Busca ideas de vídeos para este canal con `vc guia ideas` y guárdalas en `datos/ideas.json`.\n\n{extra}",
    "nicho": "Estudia el tema de este canal con `vc guia nicho`: escribe `conocimiento/nicho.md` y las primeras ideas en `datos/ideas.json`.\n\n{extra}",
    "semanal": "Prepara la semana con `vc guia ideas`: mira los números (`datos/metricas.csv`, `datos/ahora.json`), apunta en `conocimiento/aprendido.md` lo que enseñan y deja las ideas de esta semana en `datos/ideas.json`.\n\n{extra}",
    "referencia": "Aprende el estilo de un vídeo que gusta, con `vc guia referencia`: {extra}",
    "numeros": "La persona ha dejado capturas de sus estadísticas en `.cache/capturas`. Ábrelas y pasa los números a `datos/metricas.csv` (mira las columnas que ya tiene, o `vc guia numeros`), sin inventar lo que no se vea. Di en dos frases qué se aprende.",
    "libre": "{extra}",
}


def encargos() -> dict:
    return {**ENCARGOS, **getattr(extension(), "ENCARGOS", {})}


_sesion: dict = {}


def sesion(de_nuevo: bool = False) -> dict:
    """Si está instalado y si hay una cuenta (o una clave) dentro. Se pregunta como mucho una vez por minuto."""
    if not de_nuevo and _sesion and time.time() - _sesion["en"] < 60:
        return _sesion["es"]
    c, es = claude(), {"instalado": False, "dentro": False}
    if c:
        es = {"instalado": True, "dentro": bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))}
        try:
            p = subprocess.run([c, "auth", "status"], capture_output=True, timeout=25, creationflags=SIN_VENTANA)
            es["dentro"] = es["dentro"] or bool(json.loads(p.stdout or b"{}").get("loggedIn"))
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    _sesion.update(en=time.time(), es=es)
    return es


def _regla(p: Path) -> str:
    """Una ruta absoluta como la escriben los permisos de Claude Code: //home/x o //c/Users/x."""
    s = p.resolve().as_posix()
    if m := re.match(r"([A-Za-z]):/", s):
        s = f"/{m[1].lower()}/{s[3:]}"
    return "/" + s


def permisos() -> Path:
    """Puede escribir en la carpeta del canal y usar `vc`. Lo demás se le niega sin preguntar: esta IA lee páginas de internet, y
    quien pueda cambiar lo que hace `vc` o leer tus claves puede hacer cualquier cosa."""
    si = ["Glob", "Grep", "Skill", "TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "WebSearch", "WebFetch"]
    for con, ordenes in (("Bash", ("vc", "./vc", "bash vc")), ("PowerShell", ("vc", "vc.cmd", ".\\vc.cmd", "./vc.cmd"))):
        si += [f"{con}({o} *)" for o in ordenes] + [f"{con}({o})" for o in ordenes]
    aqui = _regla(sitio().raiz)
    no = [f"Read({_regla(comun.CASA)}/**)", *(f"Edit({aqui}/{x})" for x in (".git/**", ".claude/**", "CLAUDE.md", "canal.json", "datos/publicados.json")), *([] if sitio().propio else [f"Edit({_regla(APP)}/**)"])]
    if e := extension():
        a, b = getattr(e, "permisos", lambda: ([], []))()
        si, no = si + a, no + b
    p = comun.CASA / f"permisos_{sitio().canal}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"permissions": {"allow": si, "deny": no}}, ensure_ascii=False, indent=1), "utf-8")
    return p


def _saber(v: str | None) -> Path:
    """Sus instrucciones de siempre y todo lo que se sabe del canal y del encargo, para que no gaste tiempo en buscarlo."""
    t = (AQUI / "encargo.md").read_text("utf-8")
    if e := extension():
        t += "\n" + getattr(e, "ENCARGO", "")
    t += f"\n\nHabla siempre con la persona en {dos('español', 'inglés (English)')}.\n\n---\n\n{canal.contexto(v)}"
    p = comun.CASA / f"saber_{sitio().canal}.md"
    p.write_text(t, "utf-8")
    return p


# ---------------------------------------------------------------- contarlo en cristiano
ORDENES = {
    "material": ("Mira y escucha todos los clips", "Watches and listens to every clip", "ojo"), "ver": ("Mira de cerca un trozo de {2}", "Takes a close look at {2}", "ojo"), "buscar": ("Busca una frase en los clips", "Looks for a line in the clips", "lupa"),
    "borrador": ("Prepara un primer montaje", "Prepares a first cut", "tijeras"), "limpiar": ("Quita silencios y tropiezos", "Removes silences and stumbles", "escoba"), "tocar": ("Retoca el montaje", "Tweaks the edit", "tijeras"),
    "comprobar": ("Repasa la línea de tiempo", "Goes over the timeline", "lista"), "foto": ("Mira cómo queda", "Checks how it looks", "ojo"), "montar": ("Monta el vídeo", "Renders the video", "montar"), "revisar": ("Revisa que todo esté bien", "Runs quality control", "lupa"),
    "portada": ("Hace la portada", "Makes the cover", "portada"), "entregar": ("Lo deja listo para publicar", "Gets it ready to publish", "bien"), "carrusel": ("Dibuja las láminas del carrusel", "Draws the carousel slides", "capas"), "audio": ("Saca el sonido suelto", "Exports the audio", "sonido"), "piezas": ("Busca la pieza que va mejor", "Looks for the right graphic", "lupa"), "estilos": ("Repasa los estilos", "Goes over the styles", "paleta"),
    "sonidos": ("Busca un efecto de sonido", "Looks for a sound effect", "sonido"), "iconos": ("Busca un icono", "Looks for an icon", "lupa"), "archivo": ("Busca imágenes libres: {resto}", "Searches free footage: {resto}", "lupa"), "bajar": ("Baja una imagen libre", "Downloads free footage", "guardar"),
    "guia": ("Repasa cómo se hace", "Goes over the craft", "libro"), "contexto": ("Repasa tu encargo", "Goes over your brief", "ojo"), "version": ("Abre otra versión", "Opens another version", "copiar"), "largo": ("Busca los mejores trozos", "Looks for the best moments", "lupa"), "sacar": ("Saca los cortos", "Cuts the shorts", "tijeras"),
    "referencia": ("Estudia el vídeo de referencia", "Studies the reference video", "ojo"), "pregunta": ("Te pregunta una cosa", "Asks you something", "pregunta"), "recuerda": ("Se apunta lo que te gusta", "Notes down what you like", "lapiz"), "nuevo": ("Abre un vídeo nuevo", "Opens a new video", "mas"),
    "estado": ("Mira cómo va cada vídeo", "Checks how every video is doing", "ojo"), "numeros": ("Trae las estadísticas", "Fetches the stats", "numeros"), "voces": ("Elige la voz", "Picks the voice", "sonido"), "generos": ("Elige la música", "Picks the music", "musica"), "frases": ("Repasa lo que se dice", "Goes over the script", "ojo"),
}
ARCHIVOS = [(r"montaje\.json", "el montaje", "the edit"), (r"guion\.json", "el guion", "the script"), (r"publicacion\.json", "los textos para publicar", "the captions"), (r"carrusel", "el carrusel", "the carousel"), (r"propuestas\.json", "las propuestas", "the directions"), (r"ideas\.json", "las ideas", "the ideas"), (r"notas\.json", "tus notas", "your notes"),
            (r"material\.md", "lo que se dice en los clips", "what's said in the clips"), (r"revision_cortes", "los cortes, uno a uno", "every cut, one by one"), (r"revision_planos", "un fotograma de cada plano", "a frame of every shot"), (r"material\w*\.png", "los fotogramas de los clips", "the frames of the clips"),
            (r"ver_.*\.png", "un trozo de cerca", "a close-up"), (r"fotos\.jpg|/fotos/", "cómo queda", "how it looks"), (r"portada", "la portada", "the cover"), (r"escenas/", "una animación a medida", "a custom animation"), (r"gustos\.md", "lo que te gusta", "what you like"), (r"aprendido\.md", "lo que hemos aprendido", "what we've learnt"),
            (r"nicho\.md", "lo que sabe de tu tema", "what it knows about your topic"), (r"metricas\.csv|ahora\.json", "los números", "the numbers"), (r"estilo\.json|estilo\.css|estilos/", "un estilo", "a style"), (r"CLAUDE\.md|AGENTS\.md|SKILL\.md", "sus instrucciones", "its instructions")]


def _archivo(ruta: str) -> str:
    r = ruta.replace("\\", "/")
    return next((dos(es, en) for patron, es, en in ARCHIVOS if re.search(patron, r)), Path(r).name)


def _publica(ruta: str) -> str | None:
    """Una imagen del canal, como dirección que la app sabe enseñar."""
    try:
        p = Path(ruta)
        p = (p if p.is_absolute() else sitio().raiz / p).resolve()
        return f"{comun.url(p)}?{int(p.stat().st_mtime)}" if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else None
    except (ValueError, OSError, Fallo):
        return None


def cuenta(nombre: str, d: dict) -> dict | None:
    """Lo que hace una herramienta, en una frase. None: no hace falta contarlo."""
    if nombre in ("Bash", "PowerShell"):
        o = d.get("command", "")
        if m := re.search(r"(?:^|[\s;&|/\\\"'])vc(?:\.cmd|\.py)?[\"']?\s+(\w+)((?:\s+(?:\"[^\"]*\"|'[^']*'|[^\s|&;>]+))*)", o):
            x = {**ORDENES, **getattr(extension(), "ORDENES", {})}.get(m[1])
            if x:
                args = [a.strip("\"'") for a in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", m[2])]
                clip = args[1] if len(args) > 1 and not args[1].startswith("-") else None  # sin decirlo, el del vídeo en el que está
                t = dos(x[0], x[1]).replace("{2}", clip or dos("un clip", "a clip")).replace("{resto}", abrevia(" ".join(a for a in args if not a.startswith("--")), 60))
                return {"texto": t, "icono": x[2], "orden": m[1], "clip": clip if m[1] == "ver" else None}
        return {"texto": dos("Echa un vistazo", "Has a look"), "icono": "ojo"} if re.match(r"\s*(cd|ls|cat|head|tail|grep|rg|find|sed -n|wc|jq|Get-|Select-)", o) else {"texto": dos("Hace una comprobación", "Runs a check"), "icono": "engranaje"}
    if nombre == "Read":
        r = d.get("file_path", "")
        return {"texto": f"{dos('Mira', 'Looks at')} {_archivo(r)}", "icono": "ojo", "img": _publica(r)}
    if nombre in ("Edit", "Write", "MultiEdit"):
        r = d.get("file_path", "")
        return {"texto": f"{dos('Escribe' if nombre == 'Write' else 'Cambia', 'Writes' if nombre == 'Write' else 'Changes')} {_archivo(r)}", "icono": "tijeras" if "montaje" in r else "lapiz"}
    if nombre == "WebSearch":
        return {"texto": f"{dos('Busca en internet', 'Searches the web')}: {d.get('query', '')}", "icono": "lupa"}
    if nombre == "WebFetch":
        return {"texto": f"{dos('Lee', 'Reads')} {re.sub(r'^https?://(www.)?', '', d.get('url', ''))[:60]}", "icono": "ojo"}
    if nombre == "Skill":
        return {"texto": dos("Repasa cómo se hace", "Goes over the craft"), "icono": "libro"}
    return None


# ---------------------------------------------------------------- la cola
class Cola:
    """Un trabajo cada vez. `avisa(tipo, datos)` lo manda a la pantalla."""

    def __init__(self, avisa):
        self.avisa, self.pendientes, self.actual, self.proceso = avisa, queue.Queue(), None, None
        self.lista: list[dict] = []
        self.uso = None
        self.recien = False  # la IA acaba de terminar algo
        self.cerrojo = threading.Lock()
        self.abre_canal()
        threading.Thread(target=self._trabaja, daemon=True).start()

    def abre_canal(self) -> None:
        self.archivo = comun.CASA / f"charla_{sitio().canal}_{comun.huella(str(sitio().raiz))[:6]}.json"
        try:
            self.charla = json.loads(self.archivo.read_text("utf-8"))
        except (OSError, ValueError):
            self.charla = []

    def ocupada(self) -> bool:
        return any(t["estado"] in ("espera", "en marcha") for t in self.lista)

    # -- charla
    def dice(self, quien: str, texto: str, **k) -> dict:
        m = {"id": uuid.uuid4().hex[:10], "quien": quien, "texto": texto, "cuando": time.time(), "video": (self.actual or {}).get("video"), **k}
        with self.cerrojo:
            self.charla = [*self.charla, m][-400:]
        self.avisa("charla", m)
        return m

    def corrige(self, m: dict, **k) -> None:
        m.update(k)
        self.avisa("charla", m)

    def guarda(self) -> None:
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            self.archivo.write_text(json.dumps(self.charla, ensure_ascii=False), "utf-8")
        except OSError:
            pass

    # -- trabajos
    def pon(self, tipo: str, video: str | None = None, extra: str = "", titulo: str = "", al_acabar=None, hace: str | None = None) -> dict:
        video = codigo_de(video) if video else None
        for t in self.lista:
            if t["estado"] in ("espera", "en marcha") and (t["tipo"], t["video"], t["extra"]) == (tipo, video, extra):
                return t
        t = {"id": uuid.uuid4().hex[:8], "tipo": tipo, "hace": hace or tipo, "video": video, "extra": extra, "titulo": titulo, "estado": "espera", "_fin": al_acabar}
        self.lista = [*self.lista, t][-40:]
        self.pendientes.put(t)
        self.avisa("cola", self.foto())
        return t

    def orden(self, video: str | None, ordenes: list[list], titulo: str, al_acabar=None) -> dict:
        """Órdenes de `vc` que no necesitan a la IA."""
        return self.pon("orden", video, json.dumps(ordenes, ensure_ascii=False), titulo, al_acabar, ordenes[-1][0])

    def foto(self) -> dict:
        return {"trabajos": [{k: v for k, v in t.items() if k[0] != "_" and k != "extra"} for t in self.lista if t["estado"] in ("espera", "en marcha")], "uso": self.uso}

    def para(self, id_: str | None = None) -> None:
        for t in self.lista:
            if t["estado"] == "espera" and (id_ is None or t["id"] == id_):
                t["estado"] = "quitado"
        p = self.proceso
        if p and p.poll() is None and (id_ is None or (self.actual or {}).get("id") == id_):
            self.actual["estado"] = "parado"
            if os.name == "nt":  # con sus hijos: si no, ffmpeg sigue
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, creationflags=SIN_VENTANA)
            else:
                os.killpg(p.pid, signal.SIGINT)
        self.avisa("cola", self.foto())

    def _trabaja(self) -> None:
        while True:
            t = self.pendientes.get()
            if t["estado"] != "espera":
                continue
            t["estado"], t["desde"], self.actual = "en marcha", time.time(), t
            self.avisa("cola", self.foto())
            bien = False
            try:
                bien = self._orden(t) if t["tipo"] == "orden" else self._ia(t)
            except Exception as e:  # noqa: BLE001 - que un trabajo falle no para la cola
                self.dice("fallo", dos(f"No ha podido ser: {e}", f"That didn't work: {e}"))
            if t["estado"] == "en marcha":
                t["estado"] = "hecho" if bien else "fallo"
            self.recien = self.recien or t["tipo"] != "orden" or bien
            if t["estado"] == "parado":
                self.dice("aviso", dos("Parado. Lo que ya estaba guardado se queda como estaba.", "Stopped. Whatever was already saved stays as it was."))
            self.actual = self.proceso = None
            self.guarda()
            self.avisa("cola", self.foto())
            self.avisa("tablero", {"videos": [t["video"]] if t["video"] else []})
            self.avisa("hecho", {"tipo": t["tipo"], "hace": t["hace"], "video": t["video"], "bien": t["estado"] == "hecho"})
            if t["_fin"]:
                try:
                    t["_fin"](t["estado"] == "hecho")
                except Exception as e:  # noqa: BLE001
                    self.dice("fallo", str(e))

    def _abre(self, orden: list, video: str | None, entrada=subprocess.DEVNULL) -> subprocess.Popen:
        s = sitio()
        s.raiz.mkdir(parents=True, exist_ok=True)
        entorno = {**os.environ, "PATH": str(APP) + os.pathsep + os.environ.get("PATH", ""), "PYTHONUTF8": "1", "DISABLE_AUTOUPDATER": "1", "BASH_DEFAULT_TIMEOUT_MS": "900000", "BASH_MAX_TIMEOUT_MS": "1800000", "VC_APP": "1", "VC_VIDEO": video or "",
                   "VC_IA": "" if entrada is subprocess.DEVNULL else "1"}
        entorno.pop("CLAUDECODE", None)
        if not s.propio:
            entorno |= {"VC_TALLER": str(s.taller), "VC_CANAL": s.canal}
        self.proceso = subprocess.Popen([str(x) for x in orden], cwd=s.raiz, stdin=entrada, stdout=subprocess.PIPE, stderr=subprocess.STDOUT if entrada is subprocess.DEVNULL else subprocess.PIPE,
                                        env=entorno, creationflags=SIN_VENTANA, start_new_session=os.name != "nt")
        return self.proceso

    def _orden(self, t: dict) -> bool:
        m, todo = self.dice("vc", t["titulo"], estado="haciendo", icono="montar"), []
        for orden in json.loads(t["extra"]):
            p = self._abre([sys.executable, APP / "editor/vc.py", *orden], t["video"])
            salida = p.communicate()[0].decode("utf-8", "replace").strip()
            todo.append(salida)
            if p.returncode:
                self.corrige(m, estado="mal")
                if t["estado"] == "en marcha":
                    mal = [l for l in salida.splitlines() if "✗" in l] or salida.splitlines()[-3:]
                    self.dice("fallo", "\n".join(l.replace("✗", "").strip() for l in mal))
                return False
        self.corrige(m, estado="hecho")
        if ojo := [l.strip(" ·✗") for l in "\n".join(todo).splitlines() if l.startswith(("  ·", "  ✗"))]:
            self.dice("aviso", dos("Hecho. Por si quieres mirarlo:", "Done. In case you want to check:") + "\n" + "\n".join(f"– {x}" for x in ojo[:8]))
        return True

    def _ia(self, t: dict, de_cero: bool = False) -> bool:
        c = claude()
        if not c:
            raise Fallo(dos("falta Claude Code. Se instala desde Ajustes → Este ordenador.", "Claude Code is missing. Install it from Settings → This computer."))
        v = t["video"]
        d = f"videos/{carpeta(v).name}" if v else ""
        texto = encargos()[t["tipo"]].format(v=v or "", extra=t["extra"], d=d).strip()
        if v and t["tipo"] == "libre":
            texto = f"Sobre {v} (`{d}/montaje.json`): {texto}"
        charlas = comun.CASA / "sesiones.json"
        sesiones, cual = lee(charlas, {}), f"{sitio().canal}/{v or 'general'}"
        orden = [c, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--permission-mode", "acceptEdits", "--permission-prompts", "none", "--strict-mcp-config",
                 "--settings", permisos(), "--append-system-prompt-file", _saber(v)]
        if not de_cero and sesiones.get(cual):
            orden += ["--resume", sesiones[cual]]
        if modelo := ajustes_ordenador().get("modelo"):
            orden += ["--model", modelo]
        p = self._abre(orden, v, subprocess.PIPE)
        fallos: list[bytes] = []
        threading.Thread(target=lambda: fallos.append(p.stderr.read()), daemon=True).start()
        p.stdin.write(texto.encode("utf-8"))
        p.stdin.close()
        escribe_, pasos, fin = None, {}, None
        for l in p.stdout:
            try:
                e = json.loads(l)
            except ValueError:
                continue
            tipo = e.get("type")
            if e.get("parent_tool_use_id"):
                continue
            if tipo == "stream_event":
                ev = e["event"]
                if ev.get("type") == "content_block_start" and ev["content_block"]["type"] == "text":
                    escribe_ = self.dice("ia", "", estado="escribiendo")
                elif (dl := ev.get("delta") or {}).get("type") == "text_delta" and escribe_:
                    self.corrige(escribe_, texto=escribe_["texto"] + dl["text"])
                elif ev.get("type") == "content_block_stop" and escribe_:
                    self.corrige(escribe_, estado=None)
                    escribe_ = None
            elif tipo == "assistant":
                for b in e["message"]["content"]:
                    if b["type"] == "tool_use" and (x := cuenta(b["name"], b.get("input") or {})):
                        pasos[b["id"]] = self.dice("vc", x.pop("texto"), estado="haciendo", **x)
            elif tipo == "user" and isinstance(e["message"].get("content"), list):
                for b in e["message"]["content"]:
                    if b.get("type") == "tool_result" and (m := pasos.pop(b.get("tool_use_id"), None)):
                        r = b.get("content")
                        r = r if isinstance(r, str) else " ".join(x.get("text", "") for x in r or [] if isinstance(x, dict))
                        img = m.get("img") or next((u for x in re.findall(r"\.cache/[^\n,]+?\.(?:png|jpg)", r.replace("\\", "/")) if (sitio().raiz / x).exists() and (u := _publica(x))), None)
                        self.corrige(m, estado="mal" if b.get("is_error") else "hecho", img=img)
            elif tipo == "rate_limit_event":
                w = (e.get("rate_limit_info") or {}).get("unifiedWindows") or {}
                self.uso = {k: round(x["utilization"] * 100) for k, x in w.items() if isinstance(x, dict) and "utilization" in x} or self.uso
                self.avisa("cola", self.foto())
            elif tipo == "result":
                fin = e
        p.wait()
        for m in pasos.values():
            self.corrige(m, estado="mal")
        if fin and fin.get("session_id") and (t["estado"] == "parado" or not fin.get("is_error")):
            comun.escribe(charlas, {**lee(charlas, {}), cual: fin["session_id"]})
        if t["estado"] == "parado":
            return False
        malo = b"".join(fallos).decode("utf-8", "replace")
        if (not fin or fin.get("is_error")) and "--resume" in orden and re.search(r"No conversation found|session", malo + str((fin or {}).get("result")) + str((fin or {}).get("errors")), re.I) and (fin or {}).get("num_turns", 0) == 0:
            return self._ia(t, de_cero=True)  # la charla de antes ya no existe: se empieza otra
        if not fin or fin.get("is_error"):
            que = str((fin or {}).get("result") or malo or dos("se ha cortado", "it was cut off")).strip()[-600:]
            if re.search(r"log ?in|authenticat|credential|API key", que, re.I):
                que = dos("Claude no tiene tu cuenta. Entra desde Ajustes → Este ordenador.", "Claude isn't signed in. Do it from Settings → This computer.")
            elif re.search(r"limit", que, re.I):
                que = dos("Se ha llegado al límite de uso de tu plan de Claude: ", "You've reached the usage limit of your Claude plan: ") + que
            self.dice("fallo", que)
            return False
        return True


def orden_final(cola: Cola, video: str, formatos: list[str] | None = None) -> dict:
    v = codigo_de(video)
    return cola.orden(v, [["entregar", v, "--igual", *(["--formatos", ",".join(formatos)] if formatos else [])]], dos("Hace el vídeo final, lo revisa y prepara la portada", "Renders the final video, checks it and makes the cover"))


def en_marcha(cola: Cola, video: str) -> bool:
    return any(t["video"] == video and t["estado"] in ("espera", "en marcha") for t in cola.lista)


__all__ = ["Cola", "claude", "encargos", "en_marcha", "orden_final", "sesion", "entrega"]
