#!/usr/bin/env bash
# Boot a verified NoCloud-capable x86_64 image with a read-only ext4 payload.
# Arguments: image, expected SHA-256, directory to expose, guest test script, log
set -euo pipefail
image=$(realpath "$1")
[[ $2 =~ ^[a-f0-9]{64}$ ]]
printf '%s  %s\n' "$2" "$image" | sha256sum -c -
payload=$(realpath "$3")
testscript=$(realpath "$4")
log=$(realpath -m "$5")
vm_dir=$(dirname "$(realpath "$0")")
if [[ -n ${QI_VM_SAVE_DIR:-} ]]; then
  work=$(realpath -m "$QI_VM_SAVE_DIR")
  mkdir -m 700 "$work"
else
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
fi
cd "$work"
qemu-img create -q -f qcow2 -F qcow2 -b "$image" disk 50G
if [[ -f $payload ]]; then
  ln -s "$payload" data
else
size=$(du --apparent-size -sm "$payload" | cut -f1)
truncate -s "$((size*13/10+512))M" data
mkfs.ext4 -q -F -L QIPAYLOAD -d "$payload" data
fi
truncate -s 16M seed
mkfs.vfat -n CIDATA seed
network=(-nic none)
if [[ ${QI_DEBIAN_ARCHIVE:-0} == 1 ]]; then
  cp "$vm_dir/debian-mirror.py" ./debian-mirror.py
  network=(-netdev "user,id=apt,restrict=on,ipv6=off,guestfwd=tcp:10.0.2.100:8080-cmd:python3 -I -B ./debian-mirror.py" -device "virtio-net-pci,netdev=apt")
fi
graphics=(qemu-system-x86_64 -display none -vga none -device virtio-vga)
if [[ ${QI_VM_VIRGL:-0} == 1 ]]; then
  graphics=("$vm_dir/virgl.sh")
fi
boots=1
if [[ ${testscript##*/} == desktop-guest.sh ]]; then
  boots=3
  if [[ -f $payload/settings-guest.py ]]; then boots=6; fi
fi
: >"$log"
for ((pass=1; pass<=boots; pass++)); do
  echo "instance-id: quickintosh-vm-$pass" >meta-data
  cat >user-data <<'GUEST'
#!/bin/bash
# Keep protocol markers off the kernel and login console.
exec >/dev/ttyS1 2>&1
set -euo pipefail
trap 'echo QI_GUEST_EXIT=$?; sync; systemctl poweroff' EXIT
mkdir -p /mnt/qi
mount -o ro LABEL=QIPAYLOAD /mnt/qi
cat /etc/os-release
GUEST
  {
  if [[ ${QI_VM_VIRGL:-0} == 1 ]]; then echo 'touch /run/qi-virgl'; fi
  printf 'pass=%d\n' "$pass"
  if [[ ${QI_DEBIAN_ARCHIVE:-0} == 1 ]]; then cat "$vm_dir/debian-apt.sh"; fi
  cat "$testscript"
  printf '\necho QI_GUEST_SUCCESS\n'
  } >>user-data
  mcopy -o -i seed meta-data user-data ::
  accel=tcg
  cpu=${QI_TCG_CPU:-max}
  if [[ -w /dev/kvm ]]; then accel=kvm; cpu=host; fi
  boot=()
  if [[ -n ${QI_GUEST_KERNEL:-} ]]; then
    boot=(-kernel "$QI_GUEST_KERNEL" -initrd "${QI_GUEST_INITRD:?}" -append "root=${QI_ROOT:-/dev/vda1} ${QI_MOUNT_OPTIONS:-ro} console=ttyS0 systemd.mask=systemd-time-wait-sync.service systemd.mask=systemd-networkd-wait-online.service rd.systemd.default_device_timeout_sec=600s systemd.default_device_timeout_sec=600s systemd.default_timeout_start_sec=600s systemd.udev_log_level=info modprobe.blacklist=floppy")
  fi
  printf 'QI_VM_ACCEL=%s QI_VM_CPU=%s QI_VM_OPTIONS=%s\n' "$accel" "$cpu" "${QI_MOUNT_OPTIONS:-}" | tee -a "$log"
  export QI_IDLE_SERIAL=
  if [[ ${QI_VM_VIRGL:-0} == 1 && $pass == 3 ]]; then
    echo QI_RENDERER=virgl-llvmpipe | tee -a "$log"
    export QI_IDLE_SERIAL="$log.result-$pass"
    : >"$QI_IDLE_SERIAL.mesa"
  fi
  status=0
  timeout "${QI_VM_TIMEOUT:-1800}" "${graphics[@]}" "${boot[@]}" -machine "accel=$accel" -cpu "$cpu" -m "${QI_VM_MEMORY:-2560}" -smp "${QI_VM_CPUS:-2}" -rtc clock=vm \
   -smbios type=1,serial=qi-disposable -pidfile "$work/qemu.pid" -serial "file:$log.boot-$pass" -serial "file:$log.result-$pass" -no-reboot "${network[@]}" \
   -drive file=disk,if=virtio,format=qcow2 -drive file=seed,format=raw,if=virtio,readonly=on \
   -drive file=data,format=raw,if=virtio,readonly=on || status=$?
  cat "$log.boot-$pass" >>"$log"
  printf '\n' >>"$log"
  tee -a "$log" <"$log.result-$pass"
  if [[ -n $QI_IDLE_SERIAL ]]; then tee -a "$log" <"$QI_IDLE_SERIAL.mesa"; fi
  test "$status" = 0 || exit "$status"
  test "$(grep -c '^QI_GUEST_SUCCESS' "$log")" = "$pass"
  test "$(grep -c '^QI_GUEST_EXIT=0' "$log")" = "$pass"
done
