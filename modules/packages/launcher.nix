# Shell lines that prepare the environment of a Quickshell program. Interpolate them
# into the text of a launcher, in the order it needs.
{ pkgs, lib, fonts, appleEmojiFont, quickintoshRendering, ... }:
let
  searchPath = folder: modules: lib.makeSearchPath "lib/qt-6/${folder}" (map (name: pkgs.qt6.${name}) modules);
in rec {
  # rendering: the shell's own QML module, looked up before Qt's.
  qt = { qml, plugins, rendering ? true }: ''
    export QML_IMPORT_PATH="${lib.optionalString rendering "${quickintoshRendering}/lib/qt-6/qml:"}${searchPath "qml" qml}:''${QML_IMPORT_PATH:-}"
    export QT_PLUGIN_PATH="${searchPath "plugins" plugins}:''${QT_PLUGIN_PATH:-}"'';

  fontconfig = directories: "export FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = directories; }}";

  # What every window drawn from the shell's sources needs.
  shellQt = ''
    ${qt {
      qml = [ "qtgraphs" "qtquick3d" "qtquicktimeline" "qtmultimedia" "qt5compat" "qtsvg" ];
      plugins = [ "qtmultimedia" "qtimageformats" ];
    }}
    ${fontconfig [ fonts appleEmojiFont (pkgs.nerd-fonts.symbols-only + "/share/fonts") ]}
    # Qt 6.11's own PipeWire client keeps polling a closed socket when the sound server goes
    # away: it filled memory and the disk with warnings. See tests/check_audio_restart.py.
    export QT_AUDIO_BACKEND="''${QT_AUDIO_BACKEND:-pulseaudio}"'';

  session = ''
    # Electron loads this optional menu exporter with dlopen. Keep this
    # directory restricted to libdbusmenu; never inject a full runtime here.
    export LD_LIBRARY_PATH="${lib.makeLibraryPath [ pkgs.libdbusmenu ]}:''${LD_LIBRARY_PATH:-}"
    export XDG_SESSION_TYPE=wayland
    export XDG_CURRENT_DESKTOP=Hyprland
    export XDG_SESSION_DESKTOP=Hyprland'';

  # inherited: whether the programs it starts can read the choice too.
  renderLoop = { inherited }: ''
    QUICKINTOSH_RENDERER="$(${pkgs.python3}/bin/python3 ${../quickintosh/rendering/launcher-env.py})"
    ${lib.optionalString inherited "export QUICKINTOSH_RENDERER\n"}case "$QUICKINTOSH_RENDERER" in threaded|basic) export QSG_RENDER_LOOP="$QUICKINTOSH_RENDERER" ;; esac'';

  scale = ''
    QT_SCALE_FACTOR="$(${pkgs.python3}/bin/python3 ${../quickintosh/interface-scale.py})"
    export QT_SCALE_FACTOR'';
}
