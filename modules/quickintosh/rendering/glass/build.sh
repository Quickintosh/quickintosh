#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
options=(--glsl '100 es,120,150,300 es' --hlsl 50 --msl 12)
"${QSB:-qsb}" "${options[@]}" -o Prism.frag.qsb Prism.frag
"${QSB:-qsb}" "${options[@]}" -D SEARCH=1 -o SearchPrism.frag.qsb Prism.frag
