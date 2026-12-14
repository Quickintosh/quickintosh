#!/usr/bin/env bash
# Run in CI after building the pinned compositor and plugins.
set -euo pipefail
umask 077
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
secret=${CACHE_SIGNING_KEY:?}
unset CACHE_SIGNING_KEY
[[ $(nix key convert-secret-to-public <<<"$secret") == "${CACHE_PUBLIC_KEY:?}" ]]
read -ra roots <<<"$(nix eval --raw --no-write-lock-file .#archCachePaths)"
(( ${#roots[@]} == 5 ))
geometry=${roots[0]}
glass=${roots[1]}
[[ $geometry == /nix/store/*-quickintosh-geometry-* && $glass == /nix/store/*-hyprglass-* ]]
# Include the custom ABI dependencies not supplied by cache.nixos.org.
# Never blindly redistribute the entire closure.
nix-store -qR "${roots[@]}" > "$tmp/paths"
mkdir -p "$tmp/sources" release
publish=("$geometry" "$glass")
while read -r path; do
    [[ $path =~ /[a-z0-9]{32}-(hyprutils|hyprgraphics|hyprlang|aquamarine|hyprcursor|hyprwire|hyprtoolkit|hyprland-guiutils|hyprland)-[0-9] ]] || continue
    name=${BASH_REMATCH[1]}
    drv=$(nix-store -qd "$path")
    [[ $(nix-store -q --binding pname "$drv") == "$name" ]]
    src=$(nix-store -q --binding src "$drv")
    if [[ $name == hyprlang ]]; then
        grep -q 'GNU LESSER GENERAL PUBLIC LICENSE' "$src/LICENSE"
    else
        grep -qi 'BSD 3-Clause' "$src/LICENSE"
    fi
    if [[ ! -d $tmp/sources/$name ]]; then
        cp -r "$src" "$tmp/sources/$name"
        chmod -R u+w "$tmp/sources/$name"
    fi
    publish+=("$path")
done < "$tmp/paths"
tar -czf release/compositor-sources.tar.gz -C "$tmp/sources" .
nix store sign --key-file /dev/stdin "${publish[@]}" <<<"$secret"
unset secret
# Nix requires references to be present when creating a binary cache.
nix copy --to "file://$tmp/full?compression=zstd" "${publish[@]}"
cp "$tmp/full/nix-cache-info" release/
echo 'Priority: 60' >> release/nix-cache-info
for path in "${publish[@]}"; do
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
    store verify "${publish[@]}"
