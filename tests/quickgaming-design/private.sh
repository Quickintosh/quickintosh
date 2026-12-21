#!/usr/bin/env bash
set -eu
sway -c "$HOME/sway.conf" >"$HOME/sway.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for ((i=0;i<140;i++)); do
    for way in "$XDG_RUNTIME_DIR"/wayland-*; do
        if [[ -S $way ]]; then
            export WAYLAND_DISPLAY=$(basename "$way")
            if [[ ${PREVIEW_TOUR:-} == sessions ]]; then
                [[ "$HOME" == /tmp/quickgaming-design-* && "$XDG_RUNTIME_DIR" == "$HOME" && "$WLR_BACKENDS" == headless ]] || exit 2
                "$@" &
                app=$!
                sleep .45
                wf-recorder -o HEADLESS-1 --no-dmabuf -D -r 30 -c libx264 -x yuv420p \
                    -p threads=2 -p preset=ultrafast -p crf=16 -f "$HOME/tour.mkv" >"$HOME/record.log" 2>&1 &
                recorder=$!
                result=0
                wait "$app" || result=$?
                kill -INT "$recorder" 2>/dev/null || true
                wait "$recorder" || { tail -12 "$HOME/record.log"; exit 2; }
                test -s "$HOME/tour.mkv"
                exit "$result"
            fi
            "$@"
            exit
        fi
    done
    sleep .05
done
tail -10 "$HOME/sway.log"
exit 1
