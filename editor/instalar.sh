#!/usr/bin/env bash
# Deja un Mac o un Linux listo para VideoClaud. Se puede repetir: solo instala lo que falte.
#   editor/instalar.sh [--sin-claude] [--sin-voz] [--si]      --si: no pregunta nada
cd "$(dirname "$0")/.." || exit 1
es() { case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in es*) return 0;; esac; [ "$(uname)" = Darwin ] && defaults read -g AppleLanguages 2>/dev/null | sed -n 2p | grep -q '"es'; }
if es; then dos() { echo "$1"; }; else dos() { echo "$2"; }; fi
di() { printf '\033[36m%s\033[0m\n' "$(dos "$1" "$2")"; }
muere() { printf '\n\033[31m%s\033[0m\n' "$(dos "$1" "$2")" >&2; exit 1; }
hay() { command -v "$1" >/dev/null 2>&1; }
CLAUDE=1; VOZ=1; SI=
# El nombre y con qué se abre: los del programa o, si va dentro del repositorio de alguien, los suyos
saca() { sed -n "s/.*\"$1\" *: *\"\([^\"]*\)\".*/\1/p" "$2" 2>/dev/null | head -1; }
APP="$(saca nombre sitio.json)"; APP="${APP:-$(saca nombre editor/producto.json)}"; ABRE="$(saca lanza sitio.json)"; ABRE="${ABRE:-$APP}"
for a in "$@"; do case "$a" in --sin-claude) CLAUDE=;; --sin-voz) VOZ=;; --si) SI=1;; esac; done
pregunta() { [ -n "$SI" ] && return 0; read -r -p "$(dos "$1 [S/n] " "$2 [Y/n] ")" r; case "$r" in n*|N*) return 1;; esac; }
# Con uno más nuevo que 3.14 se puede trabajar, pero aún no existen todas las piezas (la que recorta a las personas, la de las fotos de iPhone)
python_bueno() { for p in python3.13 python3.12 python3.14 python3.11 python3.10 python3 python; do hay "$p" && "$p" -c "import sys, venv, ensurepip; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, ${1:-99}))" >/dev/null 2>&1 && { command -v "$p"; return; }; done; }
node_bueno() { hay node && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ] 2>/dev/null; }

di "Preparando $APP. La primera vez tarda unos minutos." "Getting $APP ready. The first time takes a few minutes."
faltan=
if [ -z "$(python_bueno 14)" ]; then { [ "$(uname)" = Darwin ] || [ -z "$(python_bueno)" ]; } && faltan="$faltan python"; fi
node_bueno || faltan="$faltan node"
hay ffmpeg && hay ffprobe || faltan="$faltan ffmpeg"
if [ -n "$faltan" ]; then
  if [ "$(uname)" = Darwin ]; then
    if ! hay brew; then
      pregunta "Hace falta Homebrew (brew.sh), el instalador de programas del Mac. ¿Lo instalo? Te pedirá tu contraseña." "Homebrew (brew.sh), the Mac package installer, is needed. Install it? It will ask for your password." || muere "Sin él no puedo seguir. Instala a mano:$faltan" "I can't go on without it. Install by hand:$faltan"
      /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || muere "Homebrew no se ha podido instalar." "Homebrew could not be installed."
      for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
    fi
    # shellcheck disable=SC2086
    brew install ${faltan/python/python@3.13} || { [ "$faltan" = " python" ] && [ -n "$(python_bueno)" ]; } || muere "No se ha podido instalar:$faltan" "Could not install:$faltan"
  else
    di "Falta:$faltan. Puede pedirte tu contraseña." "Missing:$faltan. It may ask for your password."
    SUDO=; [ "$(id -u)" = 0 ] || SUDO=sudo
    if hay apt-get; then $SUDO apt-get update -qq; $SUDO apt-get install -y -qq $(echo "$faltan" | sed 's/python/python3 python3-venv python3-pip/; s/node/nodejs npm/')
    elif hay dnf; then $SUDO dnf install -y $(echo "$faltan" | sed 's/python/python3 python3-pip/; s/node/nodejs npm/; s/ffmpeg/ffmpeg-free/')
    elif hay pacman; then $SUDO pacman -S --noconfirm --needed $(echo "$faltan" | sed 's/node/nodejs npm/')
    elif hay zypper; then $SUDO zypper -n install $(echo "$faltan" | sed 's/python/python3 python3-pip/; s/node/nodejs npm/')
    fi
  fi
fi
py="$(python_bueno 14)"; py="${py:-$(python_bueno)}"
[ -n "$py" ] || muere "Hace falta Python 3.10 o más nuevo: https://www.python.org/downloads/" "Python 3.10 or newer is needed: https://www.python.org/downloads/"
node_bueno || muere "Hace falta Node 20 o más nuevo: https://nodejs.org" "Node 20 or newer is needed: https://nodejs.org"
hay ffmpeg && hay ffprobe || muere "Hace falta ffmpeg: https://ffmpeg.org/download.html" "ffmpeg is needed: https://ffmpeg.org/download.html"

di "Preparando el editor…" "Setting up the editor…"
sirve() { "$1" -c 'import sys; sys.exit(sys.version_info[:2] > (3, 14))' >/dev/null 2>&1; }
[ -x .venv/bin/python ] && sirve "$py" && ! sirve .venv/bin/python && rm -rf .venv
[ -x .venv/bin/python ] || "$py" -m venv .venv || muere "No se ha podido preparar Python." "Python could not be set up."
.venv/bin/python editor/instalar.py || muere "No se han podido bajar las piezas de Python. Mira si hay internet." "The Python parts could not be downloaded. Check your connection."
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci --no-audit --no-fund --loglevel=error || muere "No se han podido bajar las piezas de Node. Mira si hay internet." "The Node parts could not be downloaded. Check your connection."
di "Bajando el navegador que dibuja los gráficos…" "Downloading the browser that draws the graphics…"
node node_modules/playwright/cli.js install chromium-headless-shell || dos "No se ha podido bajar. Se usará Chrome o Edge si lo tienes, que va más lento." "It could not be downloaded. Chrome or Edge will be used if you have it, which is slower."
if [ "$(uname)" = Linux ] && ! node editor/capa/navegador.mjs >/dev/null 2>&1; then
  di "Al navegador le faltan piezas del sistema. Puede pedirte tu contraseña." "The browser needs some system parts. It may ask for your password."
  node node_modules/playwright/cli.js install-deps chromium-headless-shell || dos "Si los gráficos no salen: npx playwright install-deps" "If graphics don't show up: npx playwright install-deps"
fi
if [ -n "$CLAUDE" ] && ! hay claude; then
  pregunta "¿Instalo Claude Code? Es la IA que edita y entras con tu propia cuenta." "Install Claude Code? It's the AI that edits; you sign in with your own account." && curl -fsSL https://claude.ai/install.sh | bash
fi
if [ -n "$VOZ" ]; then
  di "Bajando lo que hace falta para entender lo que se dice (490 MB)…" "Downloading what's needed to understand speech (490 MB)…"
  ./vc preparar
fi
if [ "$(uname)" = Darwin ]; then ln -sf "$PWD/$ABRE.command" "$HOME/Desktop/$APP.command" 2>/dev/null
else
  d="$HOME/.local/share/applications"; mkdir -p "$d"
  printf '[Desktop Entry]\nType=Application\nName=%s\nExec="%s"\nPath=%s\nIcon=%s\nTerminal=false\nCategories=AudioVideo;Video;\n' "$APP" "$PWD/$ABRE.command" "$PWD" "$PWD/editor/estudio/web/icono.png" > "$d/$(echo "$ABRE" | tr 'A-Z ' 'a-z-').desktop"
fi
cp editor/requisitos.txt .venv/listo.txt
printf '\033[32m%s\033[0m\n' "$(dos "Listo." "All set.")"
