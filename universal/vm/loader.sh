#!/usr/bin/env bash
set -euo pipefail
# Run from universal/ with the staged runtime, kernel, Hyprland and qs paths.
stage=$(realpath "$1")
kernel=$(realpath "$2")
shift 2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
root=$work/root
mkdir -p "$root"/{dev,proc,sys,tmp,opt/qi-rt}
CGO_ENABLED=0 go build -o "$root/init" ./vm/init
for exe in "$@"; do
  path=/opt/qi-rt/$(realpath --relative-to=/nix/store "$exe")
  bwrap --unshare-user --unshare-pid --die-with-parent --clearenv --proc /proc --dev /dev \
    --tmpfs /tmp --ro-bind "$stage" /opt/qi-rt --setenv HOME /tmp \
    --setenv XDG_RUNTIME_DIR /tmp --setenv QT_QPA_PLATFORM offscreen --setenv LD_DEBUG libs \
    "$path" --version 2>>"$work/trace"
  dir=$(dirname "$path")
  mkdir -p "$root$dir"
  cp -a "$stage/${dir#/opt/qi-rt/}/." "$root$dir"
done
python3 - "$stage" "$root" "$work/trace" <<'PYTHON'
from pathlib import Path
import os, shutil, sys
stage, root, trace = map(Path, sys.argv[1:])
for line in set(trace.read_text().splitlines()):
    if 'calling init: /opt/qi-rt/' not in line:
        continue
    path = line.split()[-1]
    dest = root / path.lstrip('/')
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = stage / path.removeprefix('/opt/qi-rt/')
    for _ in range(40):
        if not src.is_symlink():
            break
        target = os.readlink(src)
        src = stage / target[11:] if target.startswith('/opt/qi-rt/') else src.parent / target
    shutil.copy(src, dest)
PYTHON
(cd "$root" && find . -print0 | cpio -o -0 -H newc | zstd -1 > "$work/initrd")
timeout 180 qemu-system-x86_64 -machine accel=tcg -cpu max -smp 2 -m 1024 -nodefaults -no-reboot \
  -display none -serial stdio -nic none -kernel "$kernel" -initrd "$work/initrd" \
  -append 'console=ttyS0 quiet panic=1 rdinit=/init' | tee "$work/serial"
grep -q '^QI_LOADER_OK' "$work/serial"
