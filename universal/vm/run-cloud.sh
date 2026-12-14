#!/usr/bin/env bash
set -euo pipefail
distro=${1:?distro}
cache=$(realpath -m "${2:?cache}")
payload=$(realpath "${3:?payload}")
guest=$(realpath "${4:?guest test}")
log=$(realpath -m "${5:?log}")
cd "$(dirname "$0")"
case "$distro" in arch|ubuntu|debian) ;; *) echo "Expected cloud image" >&2; exit 2 ;; esac
image=$(python3 -B image.py "$distro" "$cache")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
if [[ $distro == arch ]]; then
  ./arch-boot.sh "$image" "$work"
  export QI_GUEST_KERNEL="$work/kernel" QI_GUEST_INITRD="$work/initrd" QI_ROOT=/dev/vda3 QI_MOUNT_OPTIONS="rw rootflags=compress=zstd:1 net.ifnames=0"
  if [[ ! -w /dev/kvm ]]; then
    # The emulated namespace manager can spend more than three minutes
    # starting. Keep the outer timeout and record this diagnostic mode.
    export QI_TCG_CPU=Nehalem
    QI_MOUNT_OPTIONS+=" systemd.service_watchdogs=no"
  fi
elif [[ $distro == ubuntu && ! -w /dev/kvm ]]; then
  python3 -B ubuntu-boot.py "$image" "$work"
  export QI_GUEST_KERNEL="$work/kernel" QI_GUEST_INITRD="$work/initrd"
fi
./cloud.sh "$image" "$(sha256sum "$image" | cut -d' ' -f1)" "$payload" "$guest" "$log"
if [[ $(basename "$guest") == loader-guest.sh ]]; then python3 -B report.py "$distro" "$log"; fi
