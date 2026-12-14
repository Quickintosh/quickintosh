#!/usr/bin/env bash
set -euo pipefail
stage=$(realpath "$1")
shift
for binary in "$@"; do
  binary=$(realpath "$binary")
  [[ $binary == /nix/store/* ]]
  bwrap --unshare-all --die-with-parent --clearenv --proc /proc --dev /dev \
    --tmpfs /tmp --ro-bind "$stage" /opt/qi-rt --setenv HOME /tmp \
    --setenv XDG_RUNTIME_DIR /tmp --setenv QT_QPA_PLATFORM offscreen \
    "/opt/qi-rt/${binary#/nix/store/}" --version
done
