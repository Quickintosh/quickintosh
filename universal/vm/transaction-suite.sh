#!/usr/bin/env bash
# Run from universal/. Uses only ephemeral signing keys and guest loopback.
set -euo pipefail
id=${1:?target}
cache=$(realpath -m "${2:?image cache}")
log=$(realpath -m "${3:?serial log}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$(dirname "$log")"
# Pin the guest script before compiling its matching CLI. Image verification
# may take several minutes and the working tree can change during that time.
cp vm/transactions-guest.sh "$work/transactions-guest.sh"
python3 -B vm/fixture.py "$work/payload"
truncate -s 96M "$work/data"
mkfs.ext4 -q -F -L QIPAYLOAD -d "$work/payload" "$work/data"
if [[ $id == fedora ]]; then
    (cd vm && python3 -B - "$work" <<'PYTHON'
from pathlib import Path
import sys
from iso import label_fedora
root = Path(sys.argv[1])
label_fedora(root/'data', root/'payload')
PYTHON
    )
fi
if [[ $id == debian ]]; then export QI_DEBIAN_ARCHIVE=1; fi
case "$id" in
  arch|ubuntu|debian)
    ./vm/run-cloud.sh "$id" "$cache" "$work/data" "$work/transactions-guest.sh" "$log" ;;
  *)
    python3 -B vm/iso.py "$id" "$cache" "$work/data" "$log" --transactions --guest "$work/transactions-guest.sh" ;;
esac
python3 -B vm/report.py "$id" "$log" --transactions
