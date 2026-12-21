#!/usr/bin/env bash
# Tests the packaged video surface without a Microsoft account. The player
# directory must contain renderer.js, the .cjs helpers and pinned node_modules.
set -euo pipefail
if [[ ${1:-} != --isolated ]]; then
    player=$(realpath "$1")
    electron=$(command -v "${2:-electron}")
    test -f "$player/renderer.js"
    home=$(mktemp -d /tmp/qi-review-gaming-xbox.XXXXXXXX)
    trap 'rm -rf -- "$home"' EXIT
    umask 077
    mkdir -p "$home/run/quickgaming-streaming/xbox"
    python3 -B - "$home" "${4:-}" <<'PY'
import json, sys
from pathlib import Path
home=Path(sys.argv[1])
scene = {"language":"pt-BR","textScale":1,"motion":1,"safe":1,"back":"○"}
if sys.argv[2]:
    source=Path(sys.argv[2])
    for name,pattern,ext in (("scenery","still0-*.webp","webp"), ("logo","logo-*.png","png")):
        image=next(source.glob(pattern))
        target=home/"run/quickgaming-streaming/xbox"/(name+"."+ext)
        target.write_bytes(image.read_bytes())
        scene[name]=target.as_uri()
launch={"account":"a"*32,"title":"test","name":"Firewatch","uiLanguage":"pt-BR","scene":scene,
    "settings":{"keyboard":True,"stats":True,"muteBackground":True,"deadzone":10,
                "bitrate":15,"vibration":50,"profile":"auto","microphone":True,"rightDeadzone":40,
                "swapAB":True,"statsScale":125,"statsOpacity":70,"statsPosition":"bottom-left"}}
(home/"launch.json").write_text(json.dumps(launch))
PY
    env -i QUICKINTOSH_ISOLATED=1 HOME="$home" USER=test PATH="$PATH" LANG=C.UTF-8 \
        XDG_RUNTIME_DIR="$home/run" TMPDIR="$home" DBUS_SYSTEM_BUS_ADDRESS=unix:path="$home/no-system" \
        QI_XBOX_TEST_PLAYER="$player" WLR_BACKENDS=headless WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 \
        QI_NET_PARENT="$(readlink /proc/self/ns/net)" \
        unshare --map-current-user --keep-caps --net -- bash -ec '
            # WebRTC skips loopback-only adapters. This private adapter has
            # no external route. Drop namespace capabilities before playback.
            test "$(readlink /proc/self/ns/net)" != "$QI_NET_PARENT"
            ip link set lo up
            ip link add qi-test type dummy
            ip addr add 192.0.2.1/24 dev qi-test
            ip link set qi-test up
            ip route add default dev qi-test
            exec setpriv --inh-caps=-all --ambient-caps=-all bwrap --die-with-parent --unshare-user --cap-drop ALL --ro-bind / / --tmpfs /tmp \
                --tmpfs /run/user --bind "$HOME" "$HOME" --dev /dev --proc /proc -- "$@"
        ' isolated dbus-run-session -- bash "$0" --isolated "$electron" || {
            cat "$home/result" 2>/dev/null || true
            tail -4 "$home/sway.log" >&2 || true
            tail -12 "$home/app.log" >&2 || true
            exit 1
        }
    cat "$home/result"
    grep -q '^PASS close exactly once$' "$home/result"
    if [[ ${3:-} != "" ]]; then cp "$home/launch.png" "$3"; fi
    exit
fi
test "$QUICKINTOSH_ISOLATED" = 1
test "$WLR_BACKENDS" = headless
test "$XDG_RUNTIME_DIR" = "$HOME/run"
here=$(dirname "$(realpath "$0")")
cd "$HOME"
printf '%s\n' 'output * mode 1600x900' 'seat seat0 fallback true' 'default_border none' >sway.conf
sway -c "$HOME/sway.conf" >sway.log 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true;wait "$server" || true' EXIT
export WAYLAND_DISPLAY=wayland-1
for ((n=0;n<120;n++));do
    if [[ -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY ]];then break;fi
    sleep .05
done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" || { tail -8 sway.log; exit 1; }
python3 -B "$here/fixtures/gaming_seat.py" --keyboard &
seat=$!
trap 'kill "$server" "$seat" 2>/dev/null || true; wait || true' EXIT
export QUICKGAMING_XBOX_RUNTIME="$XDG_RUNTIME_DIR/quickgaming-streaming/xbox"
export QUICKGAMING_INPUT_SOCKET="$XDG_RUNTIME_DIR/quickgaming-streaming/input-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
timeout -k 4 45 "$2" --ozone-platform=wayland --disable-gpu --disable-dev-shm-usage \
    --allow-loopback-in-peer-connection --disable-features=WebRtcHideLocalIpsWithMdns \
    --use-fake-device-for-media-stream --disable-background-networking \
    "$here/fixtures/xbox-loopback.cjs" >app.log 2>&1 <launch.json
