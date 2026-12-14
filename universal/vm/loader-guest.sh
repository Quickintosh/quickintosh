check_store() {
    if grep -Eq '^ID="?nixos"?$' /etc/os-release; then
        echo QI_STORE=native-nixos
    else
        test ! -e /nix/store
        echo QI_STORE=absent
    fi
}
mkdir -p /opt
check_store
test ! -e /opt/qi-rt
ln -s /mnt/qi /opt/qi-rt
export LANG=C.UTF-8 QT_QPA_PLATFORM=offscreen
shopt -s nullglob
bundles=(/opt/qi-rt/*-quickintosh-arch-bundle)
if (( ${#bundles[@]} == 1 )); then
    runtime=${bundles[0]}/runtime
    for name in Hyprland quickintosh quickintosh-finder quickintosh-quicklook quickintosh-calculator quickintosh-activity-monitor quickintosh-intelligence quickintosh-recognize-music kitty rclone; do
        test -x "$runtime/bin/$name" || { echo "Missing $name"; exit 1; }
    done
    "$runtime/bin/Hyprland" --version
    "$runtime/bin/qs" --version
else
    hypr=(/opt/qi-rt/*-hyprland-[0-9]*/bin/Hyprland)
    shell=(/opt/qi-rt/*-quickshell-*/bin/qs)
    (( ${#hypr[@]} == 1 && ${#shell[@]} == 1 ))
    "${hypr[0]}" --version
    "${shell[0]}" --version
fi
check_store
