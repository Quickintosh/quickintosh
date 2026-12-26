# Quickshell as the desktop, the installer and the Arch bundle use it: one store path for all of them.
# `unwrapped` is the program; `wrapped` adds the QML modules of the desktop.
{ caelestia-shell, pkgs }:
let
  inherit (pkgs.stdenv.hostPlatform) system;
  upstream = caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; };
  # Each patch gets a store path of its own, so other changes to this repository do not rebuild Quickshell.
  unwrapped = upstream.unwrapped.overrideAttrs (old: {
    patches = (old.patches or []) ++ [
      ./desktop-entries.patch # Only a change of the application folders reads the applications again.
      ./app-list.patch # Reading them again changes only what differs, and says so once.
      ./notification-images.patch # A sender's picture is checked before it is read, and lives as long as it is shown.
      ./icon-threads.patch # Theme icons are looked up on one thread at a time; tray pictures and menus are checked.
      ./icon-names.patch # Which icons the theme has is remembered for all applications, not for the last 100.
      ./file-writes.patch # Saving never waits for the disk, and an edit made meanwhile is kept.
      ./window-references.patch # Items of a closed window let go of it, even when Qt miscounted who shows them.
      ./window-drawing.patch # The main thread waits neither for the disk when a window closes nor for the last frame.
      ./swap-damage.patch # The compositor hears which part of a window a frame changed, where the shell knows it.
      ./http-version.patch # Pictures and requests use HTTP/1.1, away from a crash in Qt's HTTP/2 code.
    ];
  });
in {
  inherit unwrapped;
  # The upstream wrapper copies the program it was made with.
  wrapped = (upstream.withModules [ pkgs.qt6.qtimageformats caelestia-shell.inputs.m3shapes.packages.${system}.default ]).overrideAttrs {
    installPhase = ''
      mkdir -p $out
      cp -r ${unwrapped}/* $out
    '';
  };
}
