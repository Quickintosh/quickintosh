#!/usr/bin/env bash
# Diagnose a failed first Debian login in a new overlay. Never a release test.
set -euo pipefail
cd "$(dirname "$0")"
source_dir=$(realpath "${1:?saved first boot directory}")
out=$(realpath -m "${2:?new output directory}")
test -f "$source_dir/disk" && test -f "$source_dir/data"
grep -Fqx 'instance-id: quickintosh-vm-1' "$source_dir/meta-data"
test ! -e "$source_dir/qemu.pid"
backing=$source_dir
pass=1
if [[ -n ${4:-} ]]; then
    backing=$(realpath "$4")
    test ! -e "$backing/qemu.pid"
    grep -q '^QI_DIAGNOSTIC_DONE' "$backing/result"
    grep -q '^QI_GUEST_EXIT=0' "$backing/result"
    if grep -q '^QI_TTY_SUCCESS=1' "$backing/result"; then
        grep -q '^QI_SETTINGS_UPDATED' "$backing/result"
        pass=2
    else
        grep -q '^QI_UPDATED_BOOT=2' "$backing/result"
        pass=3
    fi
    test -z "${3:-}"
fi
mkdir -m 700 "$out"
extra=()
if [[ -n ${3:-} ]]; then
    mkdir "$out/tools"
    install -m 0755 "$3" "$out/tools/helper"
    cp settings-guest.py "$out/tools/"
    truncate -s 64M "$out/diagnostics"
    mkfs.ext4 -q -L QIDIAG -d "$out/tools" "$out/diagnostics"
    extra=(-drive "file=$out/diagnostics,if=virtio,format=raw,readonly=on")
fi
qemu-img create -q -f qcow2 -F qcow2 -b "$backing/disk" "$out/disk"
echo "instance-id: quickintosh-diagnostic-$(cat /proc/sys/kernel/random/uuid)" > "$out/meta-data"
{
    cat <<'GUEST'
#!/bin/bash
exec >/dev/ttyS1 2>&1
set -euo pipefail
test "$(cat /sys/class/dmi/id/product_serial)" = qi-disposable
trap 'echo QI_GUEST_EXIT=$?; sync; systemctl poweroff' EXIT
echo QI_DIAGNOSTIC_RETRY
GUEST
    echo "pass=$pass"
    cat <<'GUEST'
mount -o ro LABEL=QIPAYLOAD /mnt/qi
cd /mnt/qi
test -f settings-guest.py
test -x /opt/quickintosh/bin/quickintosh-update
touch /run/qi-virgl /run/qi-diagnostic
if (( pass > 1 )); then
    test -f "/home/qiuser/desktop-$((pass-1)).png"
else
    test ! -e /home/qiuser/desktop-1.png
fi
install -m 0444 /sys/class/dmi/id/product_serial /run/qi-guest-marker
echo 2 >/run/qi-feed
./feed >/run/qi-log 2>&1 &
GUEST
    sed -n '1,/^upgrade=/p' desktop-guest.sh
    if (( ${#extra[@]} )); then
        cat <<'GUEST'
mkdir /mnt/diag
mount -o ro LABEL=QIDIAG /mnt/diag
/mnt/diag/helper verify /mnt/qi/release/1.json
install -m0755 /mnt/diag/helper "$helper"
upgrade=/mnt/diag/settings-guest.py
echo QI_DIAGNOSTIC_HELPER
GUEST
    fi
    if (( pass == 1 )); then
        sed -n '/^cat >"[$]home\/.bash_profile"/,/^PROFILE$/p' desktop-guest.sh
        echo 'chown qiuser "$home/.bash_profile"'
    fi
    sed -n '/^uid=$(id -u qiuser)/,$p' desktop-guest.sh
    echo 'echo QI_DIAGNOSTIC_DONE'
} > "$out/user-data"
if (( pass == 1 )); then grep -q '^PROFILE$' "$out/user-data"; fi
grep -q '^echo "QI_TTY_SUCCESS=' "$out/user-data"
bash -n "$out/user-data"
truncate -s 16M "$out/seed"
mkfs.vfat -n CIDATA "$out/seed"
mcopy -i "$out/seed" "$out/meta-data" "$out/user-data" ::
cpu=max
accel=tcg
if [[ -w /dev/kvm ]]; then accel=kvm; cpu=host; fi
clock=()
if [[ $accel == tcg && ${QI_DIAGNOSTIC_ICOUNT:-0} == 1 ]]; then
    clock=(-icount shift=1,sleep=on)
    echo QI_VM_ICOUNT=1
fi
if (( pass == 3 )); then export QI_IDLE_SERIAL="$out/result"; fi
timeout 18000 ./virgl.sh "${clock[@]}" -machine "accel=$accel" -cpu "$cpu" -m 4608 -smp 2 -rtc clock=vm \
    -smbios type=1,serial=qi-disposable -pidfile "$out/qemu.pid" -nic none -no-reboot \
    -serial "file:$out/boot" -serial "file:$out/result" \
    -drive "file=$out/disk,if=virtio,format=qcow2" \
    -drive "file=$out/seed,if=virtio,format=raw,readonly=on" \
    "${extra[@]}" \
    -drive "file=$source_dir/data,if=virtio,format=raw,readonly=on"
grep -q '^QI_DIAGNOSTIC_DONE' "$out/result"
grep -q '^QI_GUEST_EXIT=0' "$out/result"
