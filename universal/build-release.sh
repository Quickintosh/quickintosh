#!/usr/bin/env bash
# Called from universal/ after the Nix build. The signing seed is read on stdin.
set -euo pipefail
: "${QI_PUBLIC_KEY:?missing pinned Ed25519 public key}"
: "${QI_SEQUENCE:?missing sequential build number}"
: "${QI_COMMIT:?missing source commit}"
[[ $QI_SEQUENCE =~ ^[1-9][0-9]{0,15}$ && $QI_COMMIT =~ ^[0-9a-f]{40}$ ]]
bundle=$(realpath "$1")
notes=$(realpath "$2")
out=$(realpath -m "$3")
[[ $bundle == /nix/store/* && -f $bundle/hypr/hyprland.lua ]]
version=$(date -u +%Y.%m.%d).$QI_SEQUENCE
mkdir "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Hold the pipe away from external build tools.
exec 3<&0 </dev/null
python3 portable.py "$work/stage" "$bundle" --output "$work/components" 3<&-
python3 audit.py "$work/stage" "$work/components/components.json" --reviews "${QI_REVIEWS:?missing license reviews}" --require-approval > "$out/license-inventory.json" 3<&-
python3 pack.py "$work/components" "$out" "$bundle" "$version" "$QI_SEQUENCE" "$QI_COMMIT" "$notes" > "$work/payload" 3<&-
export CGO_ENABLED=0
go build -trimpath -o "$work/sign" ./cmd/sign 3<&-
go build -trimpath -ldflags "-s -w -X main.publicKey=$QI_PUBLIC_KEY" -o "$out/quickintosh-install" . 3<&-
"$work/sign" "$work/payload" "$QI_PUBLIC_KEY" <&3 > "$out/manifest.json"
exec 3<&-
"$out/quickintosh-install" verify "$out/manifest.json"
sha=$(sha256sum "$out/quickintosh-install" | cut -d' ' -f1)
sed -e "s/@VERSION@/$version/g" -e "s/@SHA256@/$sha/g" install.sh.in > "$out/install.sh"
(cd "$out" && sha256sum quickintosh-install install.sh manifest.json license-inventory.json runtime-*.pack > SHA256SUMS)
