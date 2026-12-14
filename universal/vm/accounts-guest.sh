#!/usr/bin/env bash
# Execute only inside a guest with a disposable overlay and restricted or absent networking.
set -euo pipefail
test "$(cat /sys/class/dmi/id/product_serial)" = qi-disposable
test "$(id -u)" = 0
test ! -e /nix/store
helper=/opt/quickintosh/bin/quickintosh-update
profiles=(hypr/hyprland.conf gtk-3.0/settings.ini nautilus/servers kitty/kitty.conf quickintosh/preferences.json)
case "${1:?phase}" in
    prepare)
        for account in qitest1 qitest2; do
            useradd -m -s /bin/bash "$account"
            runuser -u "$account" -- bash -s -- "${profiles[@]}" <<'PROFILE'
set -eu
umask 077
for path; do
    mkdir -p "$HOME/.config/${path%/*}"
    printf "%s %s\n" "$USER" "$path" >"$HOME/.config/$path"
done
PROFILE
        done
        ;;
    pam)
        test -f /etc/pam.d/quickintosh-lock
        test -x /usr/bin/python3
        test -f /usr/share/wayland-sessions/quickintosh.desktop
        test "$(readlink /usr/local/bin/start-quickintosh)" = "$helper"
        for account in qitest1 qitest2; do
            runuser -u "$account" -- "$helper" status | grep -F '"installed":'
            # Test the installed policy as the logged-in user using a fresh
            # guest-only secret. Keep it off command lines and the serial log.
            secret=$(cat /proc/sys/kernel/random/uuid)
            printf '%s:%s\n' "$account" "$secret" | chpasswd
            printf '{"password":"%s"}\n' "$secret" | runuser -u "$account" -- /usr/bin/python3 -I /mnt/qi/host-pam.py > /run/qi-pam-result
            unset secret
            grep -q '"success": true' /run/qi-pam-result
        done
        echo QI_HOST_PAM_SUCCESS
        ;;
    verify)
        for account in qitest1 qitest2; do
            for path in "${profiles[@]}"; do
                value=$(runuser -u "$account" -- cat "/home/$account/.config/$path")
                test "$value" = "$account $path"
            done
        done
        if runuser -u qitest2 -- test -r /home/qitest1/.config/quickintosh/preferences.json; then exit 1; fi
        echo QI_PRIVATE_PROFILES_SUCCESS
        ;;
    removed)
        for path in /etc/pam.d/quickintosh-lock /usr/share/wayland-sessions/quickintosh.desktop /usr/local/bin/start-quickintosh; do
            test ! -e "$path"
            test ! -L "$path"
        done
        ;;
    *) exit 2 ;;
esac
