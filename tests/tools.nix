# Programs the tests need, from the same nixpkgs as the desktop. tests/run.py reads
# this environment; the shell, Hyprland and their plugins come from the built bundle.
let
  lock = builtins.fromJSON (builtins.readFile ../flake.lock);
  nixpkgs = builtins.fetchTree lock.nodes.${lock.nodes.root.inputs.nixpkgs}.locked;
  pkgs = import nixpkgs { system = "x86_64-linux"; config = { }; overlays = [ ]; };
  python = pkgs.python3.withPackages (p: with p; [
    dbus-python holidays icalendar jeepney mutagen numpy pillow pillow-heif psutil pygobject3
    pymupdf pyside6 pyyaml qrcode scipy websockets
  ]);
  # test_finder_drag_policy.py and test_finder_recent_trash.py compile functions of the patched Files.
  nautilus = pkgs.applyPatches {
    name = "nautilus-source";
    src = pkgs.nautilus.src;
    patches = [ ../modules/quickintosh/finder/local-drag-move.patch ];
  };
in pkgs.mkShell {
  # Tests preload small GTK probes into processes that have no GTK, such as hyprctl.
  hardeningDisable = [ "bindnow" ];
  packages = with pkgs; [
    python nodejs lua sway-unwrapped weston wtype foot grim dbus pulseaudio pipewire
    ffmpeg-headless imagemagick librsvg libarchive poppler-utils fontconfig pkg-config wayland-scanner
    gobject-introspection glslang rclone wl-clipboard
    qt6.qtdeclarative qt6.qtshadertools qt6.qtbase xwayland
  ];
  buildInputs = with pkgs; [ gtk4 libadwaita json-glib wayland wlr-protocols ];
  QUICKINTOSH_NAUTILUS_SOURCE = "${nautilus}/src";
  QUICKINTOSH_TEST_PAM_LIBRARY = "${pkgs.linux-pam}/lib/libpam.so.0";
  QUICKINTOSH_TEST_ENGINE = import ../packages/wallpaper-engine/engine.nix { inherit pkgs; };
  # Private compositors draw with this Mesa: programs from Nix cannot load the host's drivers.
  QUICKINTOSH_TEST_MESA = "${pkgs.mesa}";
  # The only service a private bus may start: settings written by GTK programs are stored by it.
  QUICKINTOSH_TEST_DCONF = "${pkgs.dconf}/share/dbus-1/services";
}
