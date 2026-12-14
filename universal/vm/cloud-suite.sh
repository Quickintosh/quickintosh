#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
runtime=$(realpath "$1")
logs=$(realpath -m "$2")
mkdir -p "$logs"
size=$(du --apparent-size -sm "$runtime" | cut -f1)
truncate -s "$((size*13/10+512))M" "$work/data"
mkfs.ext4 -q -F -L QIPAYLOAD -d "$runtime" "$work/data"
failed=0
for id in arch debian ubuntu; do
  if ! ./vm/run-cloud.sh "$id" "$work/images" "$work/data" vm/loader-guest.sh "$logs/$id.log"; then
    echo "$id failed" >&2
    failed=1
  fi
done
exit "$failed"
