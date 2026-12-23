# Small compiled helpers and patched programs of the shell.
{ pkgs, rosa-src, ... }:
rec {
  workspaceCapture = pkgs.runCommand "quickintosh-workspace-capture" {
    nativeBuildInputs = [ pkgs.stdenv.cc pkgs.pkg-config pkgs.wayland-scanner ];
    buildInputs = [ pkgs.wayland pkgs.glib pkgs.cairo ];
  } ''
    cp ${../quickintosh/workspace-overview}/{scene.c,workspace.xml,build.sh} .
    protocols=${pkgs.wayland-protocols}/share/wayland-protocols bash build.sh
    install -Dm755 capture $out/bin/capture
  '';
  gamingTV = pkgs.sunshine.overrideAttrs (old: {
    patches = (old.patches or []) ++ [ ../quickintosh/gaming/sunshine-idle.patch ];
  });
  rosaIslandd = pkgs.rustPlatform.buildRustPackage {
    pname = "rosa-islandd";
    version = "0.1.0-${builtins.substring 0 8 rosa-src.rev}";
    src = rosa-src + "/src/islandd";
    cargoLock.lockFile = rosa-src + "/src/islandd/Cargo.lock";
    patches = [ ../quickintosh/islandd-downloads.patch ../quickintosh/islandd-nvidia.patch ];
    nativeBuildInputs = [ pkgs.pkg-config ];
    buildInputs = [ pkgs.dbus pkgs.libpulseaudio ];
  };
  rosaTools = pkgs.runCommand "rosa-island-tools" { } ''
    mkdir -p $out/bin
    cp ${rosa-src}/bin/hyprdo $out/bin/hyprdo
    chmod +x $out/bin/hyprdo
    patchShebangs $out/bin
  '';
  quickintoshQuery = pkgs.runCommand "quickintosh-query" {
    nativeBuildInputs = [ pkgs.stdenv.cc ];
  } ''
    mkdir -p "$out/bin"
    $CC -O2 -Wall -Wextra -Werror ${../quickintosh/runtime-efficiency/query.c} -o "$out/bin/quickintosh-query"
  '';
}
