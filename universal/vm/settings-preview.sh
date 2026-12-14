#!/usr/bin/env bash
set -eu
# Load the built Settings routes without inheriting the desktop or user bus.
if [[ ${1:-} != --private ]]; then
    bundle=$(realpath "${1:?bundle}")
    out=$(realpath -m "${2:?new private output directory}")
    mkdir -m700 "$out"
    nix-store -qR "$bundle" >"$out/closure"
    exec env -i HOME="$out" USER="$(id -un)" LANG=C.UTF-8 PATH="$PATH" \
        timeout 150 dbus-run-session -- bash "$(realpath "$0")" --private "$bundle"
fi
bundle=${2:?}
[[ -z ${DISPLAY:-} && -z ${WAYLAND_DISPLAY:-} && -f $HOME/closure ]]
cd "$HOME"
export XDG_CONFIG_HOME=$HOME/config XDG_STATE_HOME=$HOME/state XDG_CACHE_HOME=$HOME/cache XDG_DATA_HOME=$HOME/data
export XDG_RUNTIME_DIR=$HOME/run
mkdir -m700 "$XDG_RUNTIME_DIR"
src=$(grep quickintosh-source closure)
bin=$bundle/runtime/bin
export WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 WLR_HEADLESS_OUTPUTS=1
echo 'output HEADLESS-1 mode 1300x850' >sway.conf
"$(grep sway-unwrapped closure)/bin/sway" -c "$HOME/sway.conf" >sway.log 2>&1 &
sway=$!
trap 'kill "$sway" 2>/dev/null || true; if [[ -n ${shell:-} ]]; then kill "$shell" 2>/dev/null || true; fi' EXIT
for _ in {1..60}; do if [[ -S $XDG_RUNTIME_DIR/wayland-1 ]]; then break; fi; sleep .5; done
test -S "$XDG_RUNTIME_DIR/wayland-1"
export WAYLAND_DISPLAY=wayland-1 QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software
export QUICKINTOSH_PAGE=updates QUICKINTOSH_PORTABLE=1 QUICKINTOSH_SESSION=1 QUICKINTOSH_BIN=$bin
grep -E '^export (QT_PLUGIN_PATH|QML_IMPORT_PATH|XDG_DATA_DIRS|PATH)=' "$bin/quickintosh" > env.sh
# shellcheck disable=SC1091
source env.sh
qs="$(grep quickshell-wrapped closure)/bin/qs"
"$qs" -p "$src/settings.qml" >ui.log 2>&1 &
shell=$!
ipc(){ "$qs" -p "$src/settings.qml" ipc call settingsWindow "$@"; }
for _ in {1..40}; do
    kill -0 "$shell"
    if ipc state >state.json 2>/dev/null && grep -q '"loaded":true' state.json; then break; fi
    sleep 1
done
sleep 3
ipc state >state.json
"$bin/grim" updates.png
ipc navigate integrations
sleep 3
ipc state >integrations.json
"$bin/grim" integrations.png

python3 - <<'CHECK'
import json
from pathlib import Path
for page, source in [('updates','state'), ('integrations','integrations')]:
    state = json.loads(Path(source+'.json').read_text())
    if (state['page'] != page or not state['loaded'] or state['loadError']
            or page not in state['pages'] or not Path(page+'.png').stat().st_size):
        raise SystemExit(f'{page} failed to load, inspect ui.log')
    print(page, state['title'], 'loaded')
CHECK
