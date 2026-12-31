"""El piloto automático: lo que pasa sin que nadie lo pida mientras la app está abierta."""
from __future__ import annotations

import datetime as dt
import re
import subprocess
import threading
import time
from pathlib import Path

from nucleo import canal, comun, redes
from nucleo.comun import Fallo, ajustes_ordenador, dos, escribe, extension, lee, sitio

from . import tablero
from .agente import SIN_VENTANA, sesion

IGNORA = "# Los vídeos y lo que se puede volver a hacer no se suben\n.cache/\nvideos/*/clips/*\n!videos/*/clips/creditos.json\nexportar/\npublicar/**/*.mp4\nmusica/\n"
CABE = 95 << 20  # GitHub no admite archivos de más de 100 MB


# ---------------------------------------------------------------- copia de seguridad en un repositorio privado
def git(*a, t: int = 180) -> tuple[int, str]:
    p = subprocess.run(["git", *a], cwd=sitio().raiz, capture_output=True, timeout=t, creationflags=SIN_VENTANA)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace").strip()


def sin_gigantes(raiz: Path) -> str | None:
    """Con un solo archivo demasiado grande, GitHub rechaza la copia entera, esa y todas las que vengan: se queda fuera él, y se dice."""
    def g(*a) -> str:
        return subprocess.run(["git", *a], cwd=raiz, capture_output=True, creationflags=SIN_VENTANA).stdout.decode("utf-8", "replace").strip("\n")
    fuera = [x for x in g("diff", "--cached", "--name-only", "--diff-filter=d", "-z").split("\0") if x and (raiz / x).is_file() and (raiz / x).stat().st_size > CABE]
    if not fuera:
        return None
    g("reset", "-q", "--", *fuera)
    aparte = raiz / g("rev-parse", "--git-path", "info/exclude")
    aparte.parent.mkdir(exist_ok=True)
    with aparte.open("a", encoding="utf-8") as f:
        f.writelines("\n/" + re.sub(r"([\\*?\[\]!# ])", r"\\\1", x) for x in fuera if not g("ls-files", "--", ":(literal)" + x))
    cual = ", ".join(x.rpartition("/")[2] for x in fuera)
    return dos(f"{cual} pesa más de 100 MB y GitHub no lo admite: se queda solo en este ordenador. Lo demás está guardado.", f"{cual} is over 100 MB and GitHub won't take it: it stays on this computer only. Everything else is saved.")


def copia() -> str | None:
    """Sube guiones, montajes, marca y números (no los vídeos). Devuelve el problema, si lo hay."""
    if e := getattr(extension(), "guarda", None):
        return e()
    s, a = sitio(), ajustes_ordenador()
    remoto = a.get(f"copia_{s.canal}")
    if not remoto:
        return None
    if not (s.raiz / ".git").exists():
        git("init", "-b", "main")
        git("remote", "add", "origin", remoto)
    git("remote", "set-url", "origin", remoto)
    if not (s.raiz / ".gitignore").exists():
        (s.raiz / ".gitignore").write_text(IGNORA, "utf-8")
    git("add", "-A")
    dice = sin_gigantes(s.raiz)
    if git("diff", "--cached", "--quiet")[0]:
        quien = [] if git("config", "user.email")[0] == 0 else ["-c", "user.name=VideoClaud", "-c", "user.email=app@localhost"]
        git(*quien, "commit", "-m", f"Copia del {dt.datetime.now():%d/%m/%Y %H:%M}")
    if git("fetch", "origin", "main")[0] == 0 and git("merge", "--no-edit", "--allow-unrelated-histories", "FETCH_HEAD")[0]:
        git("merge", "--abort")
        return dos("La copia tiene cambios de otro ordenador que chocan con los de este.", "The backup has changes from another computer that clash with this one.")
    n, sale = git("push", "-u", "origin", "HEAD:main")
    return dos("No se ha podido subir la copia: ", "The backup could not be uploaded: ") + (sale.splitlines()[-1] if sale else "") if n else dice


class Piloto:
    def __init__(self, cola):
        self.cola, self.error, self.quieto = cola, None, None
        self.abre_canal()

    def abre_canal(self) -> None:
        self.archivo = comun.CASA / f"piloto_{sitio().canal}.json"
        self.e, self.quieto = lee(self.archivo, {}), None

    def arranca(self) -> None:
        threading.Thread(target=self._gira, daemon=True).start()

    def _apunta(self, **k) -> None:
        self.e.update(k)
        escribe(self.archivo, self.e)

    def _gira(self) -> None:
        time.sleep(4)
        while True:
            try:
                self.paso()
            except Exception as e:  # noqa: BLE001 - mañana será otro día
                self.error = str(e)
            time.sleep(30)

    def proximo(self) -> list[dict]:
        """Lo que va a hacer solo, para enseñarlo."""
        p, s = canal.perfil(), []
        if p["auto.montar"]:
            s.append({"que": dos("Montar cada vídeo en cuanto tenga todos sus clips", "Edit each video as soon as it has all its clips"), "icono": "montar"})
        if p["auto.ideas"]:
            s.append({"que": dos("Traerte ideas nuevas", "Bring you fresh ideas"), "dia": p["auto.dia"], "icono": "idea"})
        if p["auto.numeros"] and redes.clave():
            s.append({"que": dos("Recoger las estadísticas cada tres horas", "Collect your stats every three hours"), "icono": "numeros"})
        if p["auto.copia"] and ajustes_ordenador().get(f"copia_{sitio().canal}"):
            s.append({"que": dos("Guardar una copia de tu trabajo", "Back up your work"), "icono": "guardar"})
        return s + getattr(extension(), "proximo", list)()

    def paso(self, ahora: dt.datetime | None = None) -> None:
        if canal.faltan() or not canal.canales():
            return
        p, ahora, s = canal.perfil(), ahora or dt.datetime.now(), sitio()

        # Lo programado que ya tenía que haber salido, y los números
        if redes.clave():
            pub = lee(s.raiz / "datos/publicados.json", {})
            toca = [c for c, x in pub.items() if any(d.get("estado") == "programado" and d.get("post") and redes.fecha(d["cuando"]) < redes.ahora() for d in x["redes"].values())]
            if toca and time.time() - self.e.get("repasado", 0) > 300:
                self._apunta(repasado=time.time())
                for c in toca:
                    for r, d in redes.repasa(c)["redes"].items():
                        if d["estado"] == "publicado":
                            self.cola.dice("bien", dos(f"{c} ya está en {redes.REDES[r]}.", f"{c} is live on {redes.REDES[r]}."), url=d.get("url"))
                        elif d["estado"] == "fallo":
                            self.cola.dice("fallo", dos(f"{c} no ha salido en {redes.REDES[r]}: ", f"{c} failed on {redes.REDES[r]}: ") + str(d.get("error") or "?"))
                self.cola.avisa("tablero", {})
            if p["auto.numeros"] and pub and time.time() - self.e.get("numeros", 0) > 3 * 3600:
                self._apunta(numeros=time.time())
                redes.numeros()
                self.cola.avisa("numeros", {})

        if p["auto.montar"] and sesion()["dentro"]:
            for d in comun.carpetas():
                c = comun.codigo_de(d.name)
                if c not in self.e.get("montados", []) and tablero.listo_para_montar(c):
                    self._apunta(montados=[*self.e.get("montados", []), c])
                    self.cola.dice("aviso", dos(f"{c} ya tiene todos sus clips. Me pongo a montarlo.", f"{c} has all its clips. I'm starting the edit."))
                    self.cola.pon("editar", c)
                    return
        if self.cola.ocupada():
            self.quieto = None
            return
        if e := getattr(extension(), "paso", None):
            e(self, ahora)
        semana = "{}-{}".format(*ahora.isocalendar()[:2])
        if p["auto.ideas"] and canal.DIAS[ahora.weekday()] == p["auto.dia"] and self.e.get("semanal") != semana and ahora.hour >= 7 and sesion()["dentro"]:
            self._apunta(semanal=semana)
            self.cola.pon("semanal")
            return
        if p["auto.copia"] and (ajustes_ordenador().get(f"copia_{s.canal}") or s.propio):  # cuando lleva cinco minutos quieto, o al acabar la IA
            sucio = git("status", "--porcelain")[1] if (s.raiz / ".git").exists() else "nuevo"
            if not sucio:
                self.quieto = None
            elif self.cola.recien or (self.quieto and self.quieto[0] == sucio and time.time() - self.quieto[1] > 300):
                self.cola.recien, self.quieto = False, None
                self.error = copia()
            elif self.quieto is None or self.quieto[0] != sucio:
                self.quieto = (sucio, time.time())


__all__ = ["Piloto", "copia", "Fallo"]
