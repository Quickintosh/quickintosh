# Quickshell as the desktop, the installer and the Arch bundle use it: one store path for all of them.
# `unwrapped` is the program; `withModules` wraps it with extra QML modules.
{ caelestia-shell, system }:
let
  upstream = caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; };
  # In a store path of its own, so that other changes to this repository do not rebuild Quickshell.
  desktopEntries = builtins.path { path = ./desktop-entries.patch; name = "quickshell-desktop-entries.patch"; };
  unwrapped = upstream.unwrapped.overrideAttrs (old: { patches = (old.patches or []) ++ [ desktopEntries ]; });
in {
  inherit unwrapped;
  # The upstream wrapper copies the program it was made with.
  withModules = modules: (upstream.withModules modules).overrideAttrs {
    installPhase = ''
      mkdir -p $out
      cp -r ${unwrapped}/* $out
    '';
  };
}
