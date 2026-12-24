# The one Quickshell every part of the desktop runs: the pinned release without X11 and i3, plus local fixes.
{ pkgs, caelestia-shell }:
let
  system = pkgs.stdenv.hostPlatform.system;
  release = caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; };
  unwrapped = release.unwrapped.overrideAttrs (old: {
    patches = (old.patches or []) ++ [ ./notification-images.patch ];
  });
in {
  inherit unwrapped;
  # The release's wrapper copies its own unwrapped build, so the copy is pointed at the patched one.
  wrapped = (release.withModules [ pkgs.qt6.qtimageformats caelestia-shell.inputs.m3shapes.packages.${system}.default ]).overrideAttrs (old: {
    installPhase = ''
      mkdir -p $out
      cp -r ${unwrapped}/* $out
    '';
    passthru = (old.passthru or {}) // { inherit unwrapped; };
  });
}
