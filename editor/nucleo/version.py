"""La versión del programa: saber si hay una nueva y ponerla. Lo del creador vive en otra carpeta, así que no se le toca nada."""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import time
import urllib.request
import zipfile
from pathlib import PurePosixPath

from . import comun
from .comun import APP, PROPIO, Fallo, a_medias, acaba, calla, dos, escribe, extension, lee, sitio

RAW, ZIP = os.environ.get("VC_RAW") or "https://raw.githubusercontent.com", os.environ.get("VC_ZIP") or "https://codeload.github.com"
PIEZAS = ("editor/requisitos.txt", "package-lock.json")  # si cambian, hay que volver a instalar


def _baja(url: str, t: int) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "video-studio/1"}), timeout=t) as r:
        return r.read()


def _num(v) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(v or 0))[:3])


def esta() -> dict:
    return {**lee(APP / "editor/producto.json", {"nombre": "VideoClaud", "version": "1"}), **{k: PROPIO[k] for k in ("nombre", "icono", "acento", "lanza") if k in PROPIO}}


def puede() -> bool:
    """¿Se puede actualizar solo? Dentro de otro repositorio, solo si él sabe cómo."""
    return bool(esta().get("repo")) and (not sitio().propio or hasattr(extension(), "actualiza"))


def nueva(ya: bool = False) -> dict | None:
    """{version, novedades} si hay una más nueva. Se mira una vez al día; si no se puede (sin internet, o el repositorio es privado), no dice nada."""
    p = esta()
    if not puede():
        return None
    f = comun.CASA / "version.json"
    g = lee(f, {})
    if ya or time.time() - g.get("mirado", 0) > 86400 or g.get("repo") != p["repo"]:
        g = {"mirado": time.time(), "repo": p["repo"], "hay": g.get("hay") if g.get("repo") == p["repo"] else None}
        try:
            g["hay"] = json.loads(_baja(f"{RAW}/{p['repo']}/main/editor/producto.json", 10))
        except (OSError, ValueError) as e:
            if ya:
                raise Fallo(dos("Ahora no se puede mirar si hay versión nueva. ¿Hay internet?", "Can't check for a new version right now. Are you online?")) from e
        escribe(f, g)
    hay = g.get("hay") or {}
    return {"version": hay["version"], "novedades": (hay.get("novedades") or {}).get(dos("es", "en"), [])} if _num(hay.get("version")) > _num(p.get("version")) else None


def _de_zip(repo: str, version: str) -> None:
    """Archivo a archivo y solo los que cambian. Lo que dice qué versión es, lo último: si se corta, se puede repetir."""
    with zipfile.ZipFile(io.BytesIO(_baja(f"{ZIP}/{repo}/zip/refs/heads/main", 600))) as z:
        trae = {i.filename.split("/", 1)[1]: i for i in z.infolist() if not i.is_dir() and "/" in i.filename}
        if any(".." in PurePosixPath(n).parts or PurePosixPath(n).is_absolute() or "\\" in n or ":" in n for n in trae) or z.testzip() or json.loads(z.read(trae["editor/producto.json"])).get("version") != version:
            raise Fallo(dos("La versión nueva ha llegado mal. Prueba otra vez en un rato.", "The new version arrived damaged. Try again in a while."))
        for n in sorted(trae, key=lambda n: n == "editor/producto.json"):
            s, crudo = APP / n, z.read(trae[n])
            if not s.exists() or s.read_bytes() != crudo:
                s.parent.mkdir(parents=True, exist_ok=True)
                tmp = a_medias(s)
                tmp.write_bytes(crudo)
                acaba(tmp, s, False)
            if os.name != "nt" and trae[n].external_attr >> 16 & 0o111:
                s.chmod(0o755)
        for f in list((APP / "editor").rglob("*")):  # lo que ya no se usa
            n = f.relative_to(APP).as_posix()
            if f.is_file() and n not in trae and "__pycache__" not in n and not n.startswith("editor/pruebas/salida/"):
                f.unlink()


def pon() -> dict:
    """Cambia el programa por el nuevo. `instala`: al abrirlo tendrá que bajar alguna pieza."""
    p, hay = esta(), nueva(True)
    if not hay:
        raise Fallo(dos("Ya tienes la última versión", "You already have the latest version"))
    piezas = lambda: [(APP / n).read_bytes() if (APP / n).exists() else b"" for n in PIEZAS]
    antes = piezas()
    if sitio().propio:  # el programa va dentro de otro repositorio: cómo se cambia lo sabe él
        extension().actualiza()
    elif (APP / ".git").exists() and shutil.which("git"):
        r = calla(["git", "pull", "--ff-only"], cwd=APP, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        if r.returncode:
            raise Fallo(dos("La carpeta del programa tiene cambios que la versión nueva pisaría: ", "The program folder has changes the new version would overwrite: ") + (r.stderr or r.stdout).decode("utf-8", "replace").strip()[-300:])
    else:
        _de_zip(p["repo"], hay["version"])
    if cambian := piezas() != antes:
        (APP / ".venv/listo.txt").unlink(missing_ok=True)
    return {**hay, "instala": cambian}


__all__ = ["esta", "nueva", "pon", "puede"]
