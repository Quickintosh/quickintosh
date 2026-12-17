# The wallpaper engine, compiled from its own recipe with one addition: frames
# are copied for the shell only while glass asks for them (frame-demand.patch).
# CI builds and caches it. Laptops only download it (see engine/prepare.py).
# scripts/update-wallpaper-engine.py keeps pin.json current.
{ pkgs }:
let
  pin = builtins.fromJSON (builtins.readFile ./pin.json);
  src = builtins.fetchGit {
    url = "https://github.com/WallpaperEngineLover/linux-wallpaperengine-kde.git";
    ref = "refs/tags/v${pin.version}";
    inherit (pin) rev;
    submodules = true;
    shallow = true;
  };
in (pkgs.callPackage "${src}/nix/package.nix" {
  inherit src;
  inherit (pin) version;
  disableKdeFeatures = true;
  withEditor = false;
}).overrideAttrs (old: {
  pname = "quickintosh-wallpaper-engine-core";
  patches = (old.patches or [ ]) ++ [ ./frame-demand.patch ];
})
