#!/usr/bin/env bash
# Build a private test kit from an already packed candidate. Never publishes.
set -euo pipefail
cd "$(dirname "$0")"
source_dir=$(realpath "$1")
out=$(realpath -m "$2")
mkdir -m 700 "$out"
mkdir "$out/release"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
export CGO_ENABLED=0
cp "$source_dir/payload" "$temp/manifest"
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$temp/manifest")
[[ $version =~ ^[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*$ ]]
go build -trimpath -o "$temp/sign" ./vm/feed
key=$("$temp/sign" sign "$temp/manifest")
go build -trimpath -ldflags "-s -w -X main.publicKey=$key -X main.localVersion=$version" -o "$out/quickintosh-install" .
cp "$temp/manifest.json" "$out/release/"
for pack in "$source_dir"/release/runtime-*.pack; do
    test -f "$pack" && test ! -L "$pack"
    cp --reflink=auto "$pack" "$out/release/"
done
cp media-install.sh "$out/install.sh"
cp MEDIA.md "$out/LEIA-ME.md"
cd "$out"
./quickintosh-install inspect
sha256sum quickintosh-install install.sh release/manifest.json release/runtime-*.pack >SHA256SUMS
