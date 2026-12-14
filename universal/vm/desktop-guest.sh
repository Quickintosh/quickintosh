# Run only as NoCloud user-data, in a disposable VM with a real desktop candidate.
set -euo pipefail
test "$(cat /sys/class/dmi/id/product_serial)" = qi-disposable
test "$(id -u)" = 0
test ! -e /nix/store
echo "QI_BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
home=/home/qiuser
helper=/opt/quickintosh/bin/quickintosh-update
upgrade=/mnt/qi/settings-guest.py
if [[ ${pass:?} == 1 ]]; then
test ! -e /opt/quickintosh
test ! -e /var/lib/quickintosh
test ! -e /opt/qi-rt
test ! -e /etc/pam.d/quickintosh-lock
test ! -e /usr/local/bin/start-quickintosh
test ! -e /usr/share/wayland-sessions/quickintosh.desktop
test -c /dev/tty1
useradd -m -s /bin/bash qiuser
runuser -u qiuser -- bash <<'PROFILE_DATA'
set -eu
umask 077
cd "$HOME"
mkdir -p .config/{hypr,kitty/themes,gtk-3.0,gtk-4.0,nautilus,spicetify/Themes/Comfy,Vencord/themes}
echo preserved >.config/hypr/hyprland.conf
echo '# previous terminal' >.config/kitty/kitty.conf
echo '# previous palette' >.config/kitty/themes/noctalia.conf
echo '/* gtk3 */' >.config/gtk-3.0/noctalia.css
echo '/* gtk4 */' >.config/gtk-4.0/noctalia.css
echo '[Settings]' >.config/gtk-3.0/settings.ini
echo '<bookmarks/>' >.config/nautilus/servers
echo '[existing]' >.config/spicetify/Themes/Comfy/color.ini
echo '/* existing */' >.config/Vencord/themes/noctalia.theme.css
PROFILE_DATA
(cd "$home" && sha256sum .config/{hypr/hyprland.conf,kitty/kitty.conf,kitty/themes/noctalia.conf,gtk-3.0/noctalia.css,gtk-4.0/noctalia.css,gtk-3.0/settings.ini,nautilus/servers,spicetify/Themes/Comfy/color.ini,Vencord/themes/noctalia.theme.css}) >/var/lib/qi-profiles.sha256
cd /mnt/qi
echo 1 >/run/qi-feed
./feed >/run/qi-log 2>&1 &
server=$!
for _ in {1..60}; do
    if (echo > /dev/tcp/127.0.0.1/18714) 2>/dev/null; then break; fi
    kill -0 "$server"
    sleep 1
done
if [[ -n ${APT_CONFIG:-} ]]; then
    ./installer install --yes 2>&1 | tee /run/qi-install.log | tr "\r" "\n" | awk 'NR%100==1 {print; fflush()}'
    command -v pkexec
    echo QI_PACKAGES_SUCCESS
else
    ./installer install --yes --skip-packages 2>&1 | tee /run/qi-install.log | tr "\r" "\n" | awk 'NR%100==1 {print; fflush()}'
fi
test -x /opt/quickintosh/current/desktop/runtime/bin/Hyprland
test -f /usr/share/wayland-sessions/quickintosh.desktop
test -f /etc/pam.d/quickintosh-lock
if [[ -f $upgrade ]]; then
    "$helper" status | grep -F '"installed":"2026.12.13.1"'
    apt-get install -y --no-remove python3-pyatspi at-spi2-core dbus-bin
    install -m 0444 /sys/class/dmi/id/product_serial /run/qi-guest-marker
    usermod -aG sudo qiuser
    echo QI_PREVIOUS_INSTALLED
    echo 2 >/run/qi-feed
fi
cat >"$home/.bash_profile" <<'PROFILE'
if [[ $(tty) == /dev/tty1 ]]; then
    if [[ -f /mnt/qi/settings-guest.py ]]; then
        export QUICKINTOSH_PAGE=updates QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1 LANG=C.UTF-8
        /usr/bin/gsettings set org.gnome.desktop.interface toolkit-accessibility true || true
        if [[ ! -f "$HOME/desktop-1.png" ]]; then
            dbus-monitor --session "type='method_call',interface='org.freedesktop.Notifications',member='Notify'" >"$HOME/.notices.log" 2>&1 &
        fi
    fi
    if [[ -e /run/qi-virgl ]]; then
        export AQ_NO_MODIFIERS=1
    else
        export LIBGL_ALWAYS_SOFTWARE=1
        export WLR_RENDERER_ALLOW_SOFTWARE=1
        export AQ_NO_ATOMIC=1
    fi
    exec /usr/local/bin/start-quickintosh >"$HOME/.desktop.log" 2>&1
fi
PROFILE
chown qiuser "$home/.bash_profile"
else
    test -x /opt/quickintosh/bin/quickintosh-update
    test -f /usr/share/wayland-sessions/quickintosh.desktop
    test -f /etc/pam.d/quickintosh-lock
    test -f "$home/desktop-$((pass-1)).png"
    if [[ -f $upgrade ]]; then
        cd /mnt/qi
        echo 2 >/run/qi-feed
        ./feed >/run/qi-log 2>&1 &
    fi
fi
uid=$(id -u qiuser)
check_profiles() {
    test "$(cat "$home/.config/hypr/hyprland.conf")" = preserved
    if [[ -e /var/lib/qi-profiles.sha256 ]]; then
        (cd "$home" && sha256sum --quiet -c /var/lib/qi-profiles.sha256)
    else
        # Older saved disks predate the extended profile fixtures.
        test -e /run/qi-diagnostic
    fi
}
check_profiles
# Exercise the real desktop in separate boots, before the test login starts.
# Never inject faults into a running session or a saved diagnostic image.
if (( pass >= 4 )); then
    test -f "$upgrade"
    test ! -e /run/qi-diagnostic
    test -f /var/lib/qi-profiles.sha256
    test "$(cat /sys/class/dmi/id/product_serial)" = qi-disposable
    current=/opt/quickintosh/current
    previous=/opt/quickintosh/previous
    case $pass in
        4)
            test "$(readlink "$current")" = releases/2026.12.13.2
            test "$(readlink "$previous")" = releases/2026.12.13.1
            file="$current/desktop/hypr/hyprland.lua"
            test -s "$file" && test ! -L "$file" || exit 1
            [[ $(realpath -e "$file") == /opt/quickintosh/runtime/*/hypr/hyprland.lua ]]
            cmp "$current/manifest.json" /mnt/qi/release/2.json
            sha256sum "$file" > /run/qi-before-damage
            # Replace the guest file rather than writing through a hard link.
            printf 'deliberate damage\n' > "$file.damaged"
            mv -f "$file.damaged" "$file"
            if "$helper" diagnose >/run/qi-diagnose 2>&1; then exit 1; fi
            grep -F 'damaged component' /run/qi-diagnose
            echo QI_DAMAGE_DETECTED
            printf 'damaged index\n' > "$current/manifest.json"
            "$helper" repair
            cmp "$current/manifest.json" /mnt/qi/release/2.json
            sha256sum -c /run/qi-before-damage
            "$helper" diagnose
            echo QI_REPAIR_VERIFIED
            ;;
        5)
            test "$(readlink "$current")" = releases/2026.12.13.2
            "$helper" rollback
            test "$(readlink "$previous")" = releases/2026.12.13.2
            cmp "$current/manifest.json" /mnt/qi/release/1.json
            "$helper" diagnose
            echo QI_ROLLBACK_VERIFIED
            ;;
        6)
            test "$(readlink "$current")" = releases/2026.12.13.1
            "$helper" uninstall
            for path in /opt/quickintosh /opt/qi-rt /var/lib/quickintosh /etc/pam.d/quickintosh-lock \
                        /usr/local/bin/start-quickintosh /usr/share/wayland-sessions/quickintosh.desktop; do
                test ! -e "$path" && test ! -L "$path" || exit 1
            done
            check_profiles
            test ! -e /nix/store
            echo QI_UNINSTALL_SUCCESS
            ;;
        *) exit 1 ;;
    esac
    check_profiles
fi
if (( pass != 6 )); then
run=/run/user/$uid
mkdir -p /run/systemd/system/getty@tty1.service.d
cat >/run/systemd/system/getty@tty1.service.d/guest.conf <<'UNIT'
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin qiuser --noclear %I linux
Restart=no
UNIT
systemctl daemon-reload
cut -d" " -f1 /proc/uptime >/run/qi-session-start
systemctl restart getty@tty1.service
bin=$run/quickintosh-desktop/runtime/bin
guest() {
    runuser -u qiuser -- env HOME="$home" XDG_RUNTIME_DIR="$run" DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" \
        QUICKINTOSH_PORTABLE=1 QUICKINTOSH_BIN="$bin" HYPRLAND_INSTANCE_SIGNATURE="$signature" \
        WAYLAND_DISPLAY="$display" PATH="$bin:$PATH" timeout 120 "$@"
}
diagnostics() {
    if [[ -s /run/qi-client.log ]]; then tail -n 10 /run/qi-client.log; fi
    tail -n 80 "$home/.desktop.log" "$home/.local/state/quickintosh/rice/shell.log" || true
    for log in "$run"/hypr/*/hyprland.log; do
        if [[ -f $log ]]; then tail -n 60 "$log"; fi
    done
    ps -u qiuser -o pid,etime,comm || true
    journalctl -b -u getty@tty1.service -n 30 --no-pager || true
}
trap 'echo QI_TEST_FAILED_LINE=$LINENO; diagnostics' ERR
ready=0
router_polls=0
for attempt in {1..1800}; do
    sleep 5
    if (( attempt % 60 == 1 )); then
        echo "QI_WAIT_SESSION=$attempt"
        ps -u qiuser -o pid,etime,comm || true
    fi
    if ! systemctl is-active --quiet getty@tty1.service; then break; fi
    [[ -x $bin/quickintosh ]] || continue
    sockets=("$run"/hypr/*/.socket.sock)
    [[ -S ${sockets[0]} ]] || continue
    signature=$(basename "$(dirname "${sockets[0]}")")
    display=
    for socket in "$run"/wayland-*; do
        if [[ -S $socket ]]; then display=${socket##*/}; break; fi
    done
    [[ -n $display ]] || continue
    if [[ ! -f $home/.local/state/quickintosh/rice/shell.log ]]; then
        if [[ -f $home/.local/state/quickintosh/rice/shell.lock ]]; then
            (( ++router_polls ))
            if (( router_polls >= 60 )); then
                echo QI_ROUTER_STALLED
                guest rice-shell status || true
                break
            fi
        fi
        continue
    fi
    if guest quickintosh ipc call rice status | grep -Fxq ready; then ready=1; break; fi
done
test "$ready" = 1
cut -d" " -f1 /proc/uptime >/run/qi-session-ready
guest hyprctl -j monitors | guest jq -e 'length > 0 and .[0].width > 0'
config_errors=$(guest hyprctl configerrors)
if [[ -n $config_errors ]]; then
    printf '%s\n' "$config_errors"
    diagnostics
    exit 1
fi
echo QI_HYPR_CONFIG_SUCCESS
guest hyprctl plugin list | tee /run/qi-plugins
grep -qi hyprglass /run/qi-plugins
grep -qi quickintosh-geometry /run/qi-plugins
guest quickintosh ipc call rice state | guest jq -e '.dock and .bar'
guest quickintosh ipc call dock state | guest jq -e '.monitor and .rectangle'
guest hyprctl -j instances | guest jq -e 'length == 1'
if guest env -u WAYLAND_DISPLAY -u DISPLAY /usr/local/bin/start-quickintosh > /run/qi-duplicate.log 2>&1; then exit 1; fi
grep -Fq 'already running' /run/qi-duplicate.log
guest grim "$home/desktop-$pass.png"
test -s "$home/desktop-$pass.png"
check_profiles
test ! -e /nix/store
if [[ $pass == 3 ]]; then
    guest hyprctl systeminfo | grep -Ei 'renderer|Mesa|llvmpipe|virgl|GPU' || echo QI_RENDERER_UNKNOWN
    /usr/bin/python3 -I /mnt/qi/metrics.py
fi
if [[ -f $upgrade && $pass == 1 ]]; then
    for _ in {1..60}; do
        if grep -Fq 'Quickintosh 2026.12.13.2' "$home/.notices.log"; then break; fi
        sleep 2
    done
    test "$(grep -Fc 'Quickintosh 2026.12.13.2' "$home/.notices.log")" = 1
    echo QI_NOTIFICATION_REQUESTED
    # Launch an actual GUI client outside the Settings process tree. Track
    # its mapped Wayland window, process identity and kernel start time.
    client_identity() {
        local row pid started
        row=$(guest hyprctl -j clients | guest jq -er '
            [.[] | select(.class=="qi-update-probe" and .mapped and (.xwayland | not))]
            | select(length==1) | .[0] | [.pid,.address] | @tsv') || return 1
        read -r pid _ <<<"$row"
        [[ $pid =~ ^[1-9][0-9]*$ ]] || return 1
        test "$(stat -c %u "/proc/$pid")" = "$uid" || return 1
        started=$(awk '{print $22}' "/proc/$pid/stat") || return 1
        [[ $started =~ ^[0-9]+$ ]] || return 1
        printf '%s %s\n' "$row" "$started"
    }
    runuser -u qiuser -- env HOME="$home" XDG_RUNTIME_DIR="$run" WAYLAND_DISPLAY="$display" \
        DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" PATH="$bin:$PATH" \
        "$run/quickintosh-desktop/graphics/bin/nixGLIntel" "$bin/kitty" --config NONE \
        --class qi-update-probe --override linux_display_server=wayland \
        /bin/sleep infinity </dev/null >/run/qi-client.log 2>&1 &
    client_job=$!
    for _ in {1..90}; do
        kill -0 "$client_job"
        if before=$(client_identity); then break; fi
        sleep 2
    done
    test -n "$before"
    echo QI_KITTY_MAPPED
    guest quickintosh ipc call rice settings
    source_qml=(/opt/qi-rt/*-quickintosh-source-*/settings.qml)
    qs=(/opt/qi-rt/*-quickshell-wrapped-*/bin/qs)
    for _ in {1..30}; do
        if guest "${qs[0]}" -p "${source_qml[0]}" ipc call settingsWindow state >/run/qi-settings-state 2>/dev/null &&
            grep -q '"loaded":true' /run/qi-settings-state; then break; fi
        sleep 3
    done
    guest jq '{page,loaded,loadError}' </run/qi-settings-state
    guest grim "$home/.software-update.png"
    guest jq -e '.loaded and .page=="updates"' </run/qi-settings-state
    secret=$(cat /proc/sys/kernel/random/uuid)
    printf 'qiuser:%s\n' "$secret" | chpasswd
    printf '%s\n' "$secret" | runuser -u qiuser -- env XDG_RUNTIME_DIR="$run" DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" \
        WAYLAND_DISPLAY="$display" timeout 1350 /usr/bin/python3 -I "$upgrade"
    unset secret
    for _ in {1..1800}; do
        if "$helper" status | grep -Fq '"installed":"2026.12.13.2"'; then break; fi
        sleep 5
    done
    "$helper" status | grep -F '"installed":"2026.12.13.2"'
    test "$(readlink -f "$run/quickintosh-desktop")" = "$(readlink -f /opt/quickintosh/current/desktop)"
    guest quickintosh ipc call rice status | grep -Fxq ready
    guest hyprctl -j instances | guest jq -e 'length == 1'
    check_profiles
    kill -0 "$client_job"
    after=$(client_identity)
    test "$before" = "$after"
    echo QI_APP_PRESERVED_SUCCESS
    if [[ -e /var/lib/qi-profiles.sha256 ]]; then echo QI_CONFIG_PRESERVED_SUCCESS; fi
    echo QI_SETTINGS_UPDATED_SUCCESS
elif [[ -f $upgrade ]]; then
    version=2
    if (( pass == 5 )); then version=1; fi
    "$helper" status | grep -F '"installed":"2026.12.13.'"$version"'"'
    cmp /opt/quickintosh/current/manifest.json "/mnt/qi/release/$version.json"
    test "$(readlink -e "$run/quickintosh-desktop")" = "$(readlink -e /opt/quickintosh/current/desktop)"
    case $pass in
        2|3) echo "QI_UPDATED_BOOT=$pass" ;;
        4) echo QI_REPAIR_SUCCESS ;;
        5) echo QI_ROLLBACK_SUCCESS ;;
    esac
fi
echo "QI_TTY_SUCCESS=$pass"
fi
