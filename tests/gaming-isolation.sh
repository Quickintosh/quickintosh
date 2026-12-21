#!/usr/bin/env bash
# Test a separate Hyprland inside a private headless Sway. Never inherit the
# desktop's display sockets, D-Bus, config, plugins or compositor signature.
set -euo pipefail
if [[ $1 != --private ]]; then
    hypr=$(realpath "$1")
    bundle=$(realpath "$2")
    out=$(realpath -m "$3")
    mkdir -m700 "$out"
    test_home=$(mktemp -d)
    mkdir -m700 "$test_home/run"
    trap 'rm -rf -- "$test_home"' EXIT
    repo=$(realpath "$(dirname "$0")/..")
    mkdir "$test_home/tahoedock"
    if [[ ${QI_SHELL_FIXTURE:-} == 1 ]]; then
        [[ $repo == / && -d /source && -d /results && ! -e /home/pg ]]
        repo=
        cp /source/tahoedock/gaming_session.py "$test_home/tahoedock/"
    else
        cp "$repo/modules/quickintosh/gaming/library/gaming_session.py" "$test_home/tahoedock/"
    fi
    ln -s tahoedock/gaming_session.py "$test_home/gaming_session.py"
    if [[ ${QI_SHELL_FIXTURE:-} == 1 ]]; then
        cp /checks/gaming-shell.py "$test_home/check.py"
    else
        sed 's|@python@|python3|g' "$repo/modules/quickintosh/gaming/GameSession.qml" >"$test_home/GameSession.qml"
        cp "$repo/tests/gaming-isolation.qml" "$test_home/test.qml"
        cp "$repo/tests/gaming-isolation.py" "$test_home/check.py"
    fi
    env -i QI_SHELL_FIXTURE="${QI_SHELL_FIXTURE:-}" QI_GLASS="${QI_GLASS:-}" QI_MULTI="${QI_MULTI:-}" QI_TEST_AQ="${QI_TEST_AQ:-}" HOME="$test_home" XDG_RUNTIME_DIR="$test_home/run" USER=test LANG=C.UTF-8 \
        DBUS_SYSTEM_BUS_ADDRESS="unix:path=$test_home/no-system" QUICKINTOSH_ISOLATED=1 \
        WLR_BACKENDS=headless WLR_RENDERER=gles2 QT_QPA_PLATFORM=wayland \
        PATH="$hypr/bin:$bundle/runtime/bin:$PATH" dbus-run-session -- bash "$0" --private "$bundle" "$out"
    exit
fi
bundle=$2 out=$3
[[ $WLR_BACKENDS == headless && $QUICKINTOSH_ISOLATED == 1 && $XDG_RUNTIME_DIR == "$HOME/run" ]]
[[ -z ${WAYLAND_DISPLAY:-} && -z ${DISPLAY:-} && -z ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]
cd "$HOME"
ulimit -c 0
echo 'output * mode 1280x800' >sway.conf
sway -c "$HOME/sway.conf" >"$out/sway.log" 2>&1 &
sway_pid=$!
cleanup() {
    local child
    for child in ${hypr_pid:-} "$sway_pid"; do
        kill "$child" 2>/dev/null || true
        wait "$child" 2>/dev/null || true
    done
}
trap cleanup EXIT
export WAYLAND_DISPLAY=wayland-1
for i in {1..100}; do [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] && break; sleep .1; done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
cat >hyprland.lua <<'LUA'
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1 })
hl.config({
    general = { gaps_in = 7, gaps_out = { top=12, right=16, bottom=8, left=20 }, border_size = 3 },
    decoration = { rounding = 13, blur = { enabled = true }, shadow = { enabled = true } },
    animations = { enabled = true },
    misc = { disable_hyprland_logo = true, disable_splash_rendering = true }
})
LUA
if [[ -n ${QI_GLASS:-} ]]; then
    [[ $QI_GLASS == /nix/store/*/lib/hyprglass.so && -f $QI_GLASS ]]
    cat >>hyprland.lua <<'LUA'
hl.plugin.load(os.getenv("QI_GLASS"))
if hl.plugin.hyprglass then
    hl.plugin.hyprglass.config({enabled=true,layers={enabled=true},windows={live_resample=true,background_cache=true}})
end
LUA
fi
# Only the parent Wayland transport uses this optional Aquamarine build.
# It binds wl_registry globals at min(version, supported) on older hosts.
LD_LIBRARY_PATH="$QI_TEST_AQ" AQ_BACKENDS=wayland HYPRLAND_NO_SD_NOTIFY=1 HYPRLAND_NO_RT=1 Hyprland -c "$HOME/hyprland.lua" >"$out/hypr.log" 2>&1 &
hypr_pid=$!
for i in {1..600}; do
    if ! kill -0 "$hypr_pid"; then tail "$out/hypr.log"; exit 1;fi
    [[ -S "$XDG_RUNTIME_DIR/wayland-2" ]] && break
    sleep .1
done
test -S "$XDG_RUNTIME_DIR/wayland-2"
export WAYLAND_DISPLAY=wayland-2
for i in {1..300}; do
    instances=("$XDG_RUNTIME_DIR"/hypr/*)
    [[ ${#instances[@]} == 1 && -S ${instances[0]}/.socket.sock ]] && break
    sleep .1
done
[[ ${#instances[@]} == 1 && -S ${instances[0]}/.socket.sock ]]
export HYPRLAND_INSTANCE_SIGNATURE=${instances[0]##*/}
source <(grep -E "^export (QML_IMPORT_PATH|QT_PLUGIN_PATH)=" "$bundle/runtime/bin/quickintosh")
hyprctl -j monitors >"$out/monitors.json"
python3 -u check.py "$out"
