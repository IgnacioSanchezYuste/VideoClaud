"""Baja las piezas de Python que dice requisitos.txt. Si alguna marcada como «opcional» no existe para este ordenador, sigue sin ella."""
import subprocess
import sys
from pathlib import Path


def pip(*que: str) -> bool:
    return subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", *que]).returncode == 0


lista = Path(__file__).with_name("requisitos.txt")
if not pip("-r", str(lista)):
    piezas = [x.partition("#") for x in lista.read_text("utf-8").splitlines() if x.strip()]
    if not pip(*(p.strip() for p, _, nota in piezas if "opcional" not in nota)):
        sys.exit(1)
    for p, _, nota in piezas:
        if "opcional" in nota and not pip(p.strip()):
            print(f"  {p.strip()}: no hay para este ordenador, se sigue sin ella / not available for this computer, going on without it")
