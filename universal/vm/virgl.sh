#!/usr/bin/env bash
# Private framebuffer for Mesa VirGL, with no host display, audio or bus.
set -euo pipefail
if [[ ${1:-} != --private ]]; then
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    env -i PATH="$PATH" HOME="$work" XDG_RUNTIME_DIR="$work" XAUTHORITY="$work/auth" \
        LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 \
        QI_IDLE_SERIAL="${QI_IDLE_SERIAL:-}" SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy bash "$0" --private "$@"
    exit
fi
shift
umask 077
touch "$XAUTHORITY"
cookie=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
printf 'add :0 . %s\n' "$cookie" | xauth -q
Xvfb -displayfd 3 -auth "$XAUTHORITY" -nolisten tcp -screen 0 1920x1200x24 3>"$HOME/number" &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true' EXIT
for _ in {1..100}; do
    if [[ -s $HOME/number ]]; then break; fi
    kill -0 "$server"
    sleep .1
done
read -r number < "$HOME/number"
[[ $number =~ ^[0-9]+$ ]]
export DISPLAY=":$number"
printf 'add %s . %s\n' "$DISPLAY" "$cookie" | xauth -q
unset cookie
vm=(qemu-system-x86_64 -display sdl,gl=on -vga none -device virtio-vga-gl)
if [[ -n $QI_IDLE_SERIAL ]]; then
    "${vm[@]}" "$@" &
    child=$!
    # The child may still be executing a Nix wrapper at the first poll.
    for _ in {1..100}; do
        if [[ -f $QI_IDLE_SERIAL ]]; then break; fi
        kill -0 "$child"
        sleep .1
    done
    python3 -I "$(dirname "$0")/renderer.py" "$child" "$QI_IDLE_SERIAL" >"$QI_IDLE_SERIAL.mesa" &
    monitor=$!
    status=0
    wait "$child" || status=$?
    wait "$monitor" || echo 'Mesa worker metrics unavailable' >&2
    exit "$status"
fi
"${vm[@]}" "$@"
