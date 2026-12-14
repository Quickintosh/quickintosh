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
(( ${#roots[@]} == 8 ))
group=${1:?select compositor, shell or noctalia}
case "$group" in
    compositor) roots=("${roots[@]:0:5}") ;;
    shell) roots=("${roots[@]:5:2}") ;;
    noctalia) roots=("${roots[7]}") ;;
    *) exit 2 ;;
esac
# Include the custom ABI dependencies not supplied by cache.nixos.org.
# Never blindly redistribute the entire closure.
nix-store -qR "${roots[@]}" > "$tmp/paths"
mkdir -p "$tmp/sources" release
publish=()
while read -r path; do
    case $group in
        compositor)
            if [[ $path == "${roots[0]}" || $path == "${roots[1]}" ]]; then
                publish+=("$path")
                continue
            fi
            [[ $path =~ /[a-z0-9]{32}-(hyprutils|hyprgraphics|hyprlang|aquamarine|hyprcursor|hyprwire|hyprtoolkit|hyprland-guiutils|hyprland)-[0-9] ]] || continue ;;
        noctalia)
            [[ $path == "${roots[0]}" && $path =~ /[a-z0-9]{32}-(noctalia)-[0-9] ]] || continue ;;
        shell)
            [[ $path =~ /[a-z0-9]{32}-(cpptrace|quickshell)-[0-9] ]] || continue ;;
    esac
    name=${BASH_REMATCH[1]}
    drv=$(nix-store -qd "$path")
    [[ $(nix-store -q --binding pname "$drv") == "$name" ]]
    src=$(nix-store -q --binding src "$drv")
    case $name in
        quickshell)
            # The legacy derivation filters its source. Ship the full input.
            if [[ $path == "${roots[0]}" ]]; then
                src=$(nix eval --raw --no-write-lock-file .#archLegacySources)
            fi
            grep -q 'GNU LESSER GENERAL PUBLIC LICENSE' "$src/LICENSE"
            test -f "$src/LICENSE-GPL" ;;
        hyprlang) grep -q 'GNU LESSER GENERAL PUBLIC LICENSE' "$src/LICENSE" ;;
        cpptrace|noctalia) grep -q 'MIT License' "$src/LICENSE" ;;
        *) grep -qi 'BSD 3-Clause' "$src/LICENSE" ;;
    esac
    dest="$tmp/sources/${drv##*/}"
    if [[ ! -d $dest ]]; then
        cp -r "$src" "$dest"
        chmod -R u+w "$dest"
    fi
    publish+=("$path")
done < "$tmp/paths"
for path in "${roots[@]}"; do
    printf '%s\n' "${publish[@]}" | grep -Fx "$path" >/dev/null
done
tar -czf "release/$group-sources.tar.gz" -C "$tmp/sources" .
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
if [[ $group == compositor ]]; then
    cp LICENSE release/COPYING
    cp "${roots[1]}/share/licenses/hyprglass/LICENSE" release/Hyprglass-LICENSE
fi
du -sh release
(( $(du -sb release | cut -f1) < 201326592 )) || { echo "Cache group exceeds 192 MiB" >&2; exit 1; }
# Verification can create store subdirectories. Keep them out of the assets.
cp -r release "$tmp/check"
nix --store "file://$tmp/check" --option trusted-public-keys "$CACHE_PUBLIC_KEY" \
    store verify "${publish[@]}"
