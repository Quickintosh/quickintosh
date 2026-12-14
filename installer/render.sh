#!/usr/bin/env bash
set -euo pipefail
revision=$(git rev-parse --verify "${1:-HEAD}^{commit}")
key=${CACHE_PUBLIC_KEY:-}
[[ $revision =~ ^[a-f0-9]{40}$ ]]
[[ -z $key || $key =~ ^quickintosh-1:[A-Za-z0-9+/]{43}=$ ]]
paths=''
if [[ -n $key ]]; then
    # Bind the output hashes to the exact commit being distributed.
    [[ $(git rev-parse HEAD) == "$revision" && -z $(git status --porcelain --untracked-files=no) ]]
    paths=$(nix eval --raw --no-write-lock-file .#archCachePaths)
    [[ $paths =~ ^/nix/store/[a-z0-9]{32}-quickintosh-geometry-[0-9.]+[[:blank:]]/nix/store/[a-z0-9]{32}-hyprglass-[0-9.]+([[:blank:]]/nix/store/[a-z0-9]{32}-hyprland-[a-zA-Z0-9._+=-]+){3}([[:blank:]]/nix/store/[a-z0-9]{32}-quickshell-[a-zA-Z0-9._+=-]+){2}[[:blank:]]/nix/store/[a-z0-9]{32}-noctalia-[0-9.]+$ ]]
fi
git show "$revision:installer/install.sh.in" |
    sed "s/@REVISION@/$revision/g; s|@CACHE_KEY@|$key|g; s|@CACHE_PATHS@|$paths|g"
