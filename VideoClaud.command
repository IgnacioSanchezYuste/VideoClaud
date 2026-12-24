#!/usr/bin/env bash
# VideoClaud en Mac y Linux: doble clic. La primera vez instala lo que falte / Double-click. The first time it installs whatever is missing.
f="$0"; while [ -L "$f" ]; do l="$(readlink "$f")"; case "$l" in /*) f="$l";; *) f="$(dirname "$f")/$l";; esac; done
cd "$(dirname "$f")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
if ! cmp -s .venv/listo.txt editor/requisitos.txt; then
  bash editor/instalar.sh $VC_INSTALAR || { read -r -p "Enter…" _; exit 1; }
fi
exec ./vc app "$@"
