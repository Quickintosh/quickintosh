#!/usr/bin/env bash
set -euo pipefail
revision=$(git rev-parse --verify "${1:-HEAD}^{commit}")
[[ $revision =~ ^[a-f0-9]{40}$ ]]
bundle='' mesa=''
if [[ ${CACHE_OUTPUTS:-} == 1 ]]; then
    # Bind the pinned store paths to the exact commit being distributed.
    [[ $(git rev-parse HEAD) == "$revision" && -z $(git status --porcelain --untracked-files=no) ]]
    outputs=$(nix eval --json --no-write-lock-file .#archOutputs)
    values=$(printf '%s' "$outputs" | python3 -I -c '
import json, re, sys
outputs = json.load(sys.stdin)
bundle, mesa = outputs["bundle"], outputs["arch-mesa"]
if not (isinstance(bundle, str) and re.fullmatch(r"/nix/store/[a-z0-9]{32}-quickintosh-arch-bundle", bundle)
        and isinstance(mesa, str) and re.fullmatch(r"/nix/store/[a-z0-9]{32}-nixGL[A-Za-z]+", mesa)):
    sys.exit("unexpected archOutputs")
print(bundle, mesa)
')
    read -r bundle mesa <<<"$values"
    [[ $bundle =~ ^/nix/store/[a-z0-9]{32}-quickintosh-arch-bundle$ ]]
    [[ $mesa =~ ^/nix/store/[a-z0-9]{32}-nixGL[A-Za-z]+$ ]]
fi
git show "$revision:installer/install.sh.in" |
    sed "s/@REVISION@/$revision/g; s|@BUNDLE_PATH@|$bundle|g; s|@MESA_PATH@|$mesa|g"
