# The one Quickshell every part of the desktop runs: the pinned release without X11 and i3, plus local fixes.
{ pkgs, caelestia-shell }:
let
  system = pkgs.stdenv.hostPlatform.system;
  release = caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; };
  unwrapped = release.unwrapped.overrideAttrs (old: {
    patches = (old.patches or []) ++ [
      ./notification-images.patch # A sender's picture is checked before it is read, and lives as long as it is shown.
      ./icon-threads.patch # Theme icons are looked up on one thread at a time; tray pictures and menus are checked.
      ./file-writes.patch # Saving never waits for the disk, and an edit made meanwhile is kept.
      ./window-references.patch # Items of a closed window let go of it, even when Qt miscounted who shows them.
      ./app-list.patch # A rescan of the applications changes only what differs, and says so once.
      ./http-version.patch # Pictures and requests use HTTP/1.1, away from a crash in Qt's HTTP/2 code.
      ./swap-damage.patch # The compositor hears which part of a window a frame changed, where the shell knows it.
      ./icon-names.patch # Which icons the theme has is remembered for all applications, not for the last 100.
      ./window-drawing.patch # The main thread waits neither for the disk when a window closes nor for the last frame.
    ];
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
