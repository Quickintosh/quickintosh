#!/usr/bin/env bash
# Read the pinned Arch cloud image without mounting it on the host.
set -euo pipefail
image=$(realpath "$1")
dest=$(realpath "$2")
cd "$dest"
7z x -so "$image" '2.Arch Linux root.img' | dd bs=1M conv=sparse of=arch-root status=none
test "$(stat -c %s arch-root)" = 1829765120
mkdir arch
btrfs restore --path-regex '^/(|boot(|/(vmlinuz-linux|initramfs-linux.img)))$' arch-root arch
mv arch/boot/vmlinuz-linux kernel
mv arch/boot/initramfs-linux.img initrd
test -s kernel
test -s initrd
rm arch-root
