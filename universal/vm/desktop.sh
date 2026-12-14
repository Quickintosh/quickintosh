#!/usr/bin/env bash
# Run from universal/ with the output of pack.py and a 50G guest overlay.
set -euo pipefail
id=${1:?cloud target}
cache=$(realpath -m "${2:?cache}")
candidate=$(realpath "${3:?candidate}")
log=$(realpath -m "${4:?serial log}")
work=$(mktemp -d "$candidate/guest.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
args=(--candidate "$candidate")
if [[ -n ${5:-} ]]; then
    [[ $id == debian ]] || { echo 'Settings driver requires the Debian guest' >&2; exit 2; }
    args+=(--upgrade "$(realpath "$5")")
fi
python3 -B vm/fixture.py "$work/payload" "${args[@]}"
if [[ $id == debian ]]; then export QI_DEBIAN_ARCHIVE=1; fi
QI_VM_MEMORY=${QI_VM_MEMORY:-6144} QI_VM_TIMEOUT=${QI_VM_TIMEOUT:-21600} ./vm/run-cloud.sh "$id" "$cache" "$work/payload" vm/desktop-guest.sh "$log"
report=(python3 -I -B vm/desktop_report.py "$log")
if [[ -n ${5:-} ]]; then report+=(--upgrade); fi
"${report[@]}"
