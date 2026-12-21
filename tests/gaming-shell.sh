#!/usr/bin/env bash
# Run the *assembled* shell. Only disposable, nested compositors see any IPC.
# Usage: gaming-shell.sh <bundle> <shell-source> <new-result-dir> [hyprland]
set -euo pipefail
if [[ ${1:-} != --inside ]]; then
    bundle=$(realpath "$1")
    source_tree=$(realpath "$2")
    out=$(realpath -m "$3")
    mkdir -m700 "$out"
    test_dir=$(realpath "$(dirname "$0")")
    # No host home, devices, D-Bus, network, display sockets, X authority, or systemd.
    args=(--unshare-all --die-with-parent --new-session --ro-bind /nix/store /nix/store
          --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run --tmpfs /var
          --ro-bind-try /run/current-system/sw /run/current-system/sw
          --ro-bind-try /run/opengl-driver /run/opengl-driver
          --ro-bind-try /sys /sys --ro-bind-try /etc/fonts /etc/fonts
          --ro-bind-try /etc/dbus-1 /etc/dbus-1 --ro-bind-try /etc/localtime /etc/localtime
          --ro-bind /bin/sh /bin/sh --ro-bind "$test_dir" /checks
          --ro-bind "$source_tree" /source --bind "$out" /results --chdir /tmp)
    if [[ -n ${QI_TEST_AQ:-} ]]; then args+=(--ro-bind "$QI_TEST_AQ" /transport); fi
    for node in /dev/dri/renderD*; do
        if [[ -r $node && -w $node ]]; then args+=(--dev-bind "$node" "$node");fi
    done
    runner=$(command -v bwrap)
    paths="$(dirname "$(command -v sway)"):$(dirname "$(command -v qs)"):$bundle/runtime/bin:/run/current-system/sw/bin"
    exec env -i PATH="$paths" USER=test LANG=C.UTF-8 QI_TEST_AQ=/transport QI_GLASS="${QI_GLASS:-}" \
        QI_SHELL_FIXTURE=1 WLR_BACKENDS=headless WLR_RENDERER=gles2 QT_QPA_PLATFORM=wayland \
        QUICKINTOSH_ISOLATED=1 "$runner" "${args[@]}" -- bash /checks/gaming-shell.sh --inside "$bundle" "${4:-}"
fi
[[ $QI_SHELL_FIXTURE == 1 && $PWD == /tmp && ! -e /home/pg && -d /results && -e /source/shell.qml ]]
bundle=$2
printf '%s\n' "test:x:$(id -u):$(id -g)::/tmp/test:/bin/sh" >/etc/passwd
printf '%s\n' "test:x:$(id -g):" >/etc/group
dbus-uuidgen >/etc/machine-id
if [[ -n $3 ]]; then
    exec bash /checks/gaming-isolation.sh "$3" "$bundle" /results/nested
fi
export HOME=/tmp/test XDG_RUNTIME_DIR=/tmp/test/run DBUS_SYSTEM_BUS_ADDRESS=unix:path=/tmp/no-system
mkdir -m700 -p "$XDG_RUNTIME_DIR"
exec dbus-run-session -- bash -eu -c '
    cd "$HOME"
    ulimit -c 0
    echo "output * mode 1600x900" >sway.conf
    sway -c "$HOME/sway.conf" >/results/sway.log 2>&1 &
    export WAYLAND_DISPLAY=wayland-1
    for i in {1..160}; do [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] && break; sleep .1; done
    test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
    source <(grep -E "^export (QML_IMPORT_PATH|QT_PLUGIN_PATH)=" "$1/runtime/bin/quickintosh")
    python3 -u /checks/gaming-shell.py /results
' shell-test "$bundle"
