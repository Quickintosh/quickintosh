#!/usr/bin/env bash
# Run in CI after building the two release plugins. Never upload their closure.
set -euo pipefail
umask 077
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
secret=${CACHE_SIGNING_KEY:?}
unset CACHE_SIGNING_KEY
[[ $(nix key convert-secret-to-public <<<"$secret") == "${CACHE_PUBLIC_KEY:?}" ]]
read -r geometry glass <<<"$(nix eval --raw --no-write-lock-file .#archCachePaths)"
[[ $geometry == /nix/store/*-quickintosh-geometry-* && $glass == /nix/store/*-hyprglass-* ]]
plugins=("$geometry" "$glass")
nix store sign --key-file /dev/stdin "${plugins[@]}" <<<"$secret"
unset secret
# Nix requires references to be present when creating a binary cache.
nix copy --to "file://$tmp/full?compression=zstd" "${plugins[@]}"
mkdir release
cp "$tmp/full/nix-cache-info" release/
for path in "${plugins[@]}"; do
    base=${path##*/}
    info=${base%%-*}.narinfo
    src=$tmp/full/$info
    grep -q '^Sig: quickintosh-1:' "$src"
    archive=$(sed -n 's|^URL: nar/||p' "$src")
    [[ $archive =~ ^[a-z0-9]+\.nar\.zst$ ]]
    cp "$tmp/full/nar/$archive" release/
    # Releases has no directories. URL isn't part of the signed fingerprint.
    sed 's|^URL: nar/|URL: |' "$src" >"release/$info"
done
cp LICENSE release/COPYING
cp "$glass/share/licenses/hyprglass/LICENSE" release/Hyprglass-LICENSE
(( $(du -sb release | cut -f1) < 104857600 ))
# Verification can create store subdirectories. Keep them out of the assets.
cp -r release "$tmp/check"
nix --store "file://$tmp/check" --option trusted-public-keys "$CACHE_PUBLIC_KEY" \
    store verify "${plugins[@]}"
