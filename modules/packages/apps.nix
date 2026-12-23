# Applications and commands that run beside the shell.
{
  pkgs, lib, shellFiles, fonts, appleEmojiFont, tahoeGtk, iconMaterialPython, activityMonitorPython,
  quickintoshQs, quickintoshRendering, quickintoshAnima, quickintoshRoot, quickintoshShellPackage, ...
}:
rec {
  controllerPhotos = pkgs.writeShellApplication {
    name = "quickintosh-controller-photos";
    runtimeInputs = [ pkgs.imagemagick ];
    text = ''
      exec ${iconMaterialPython}/bin/python3 ${../quickintosh/controllers/photos}/prepare.py "$@"
    '';
  };
  shelfJobRunner = pkgs.writeShellApplication {
    name = "quickintosh-run";
    runtimeInputs = [ pkgs.python3 pkgs.libnotify ];
    text = ''exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/activity_runner.py "$@"'';
  };
  shelfMcp = pkgs.writeShellApplication {
    name = "quickintosh-mcp";
    runtimeInputs = [ pkgs.python3 ];
    text = ''exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/mcp_server.py "$@"'';
  };
  calculatorLauncher = pkgs.writeShellApplication {
    name = "quickintosh-calculator";
    runtimeInputs = [ quickintoshQs pkgs.wl-clipboard pkgs.hyprland ];
    text = ''
      export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
      if [ "$#" -eq 0 ]; then
        if qs -p ${quickintoshRoot}/calculator.qml ipc call calculator open 2>/dev/null; then exit 0; fi
      else
        if qs -p ${quickintoshRoot}/calculator.qml ipc call calculator command "$1" 2>/dev/null; then exit 0; fi
      fi
      export QML_IMPORT_PATH="${quickintoshRendering}/lib/qt-6/qml:${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtgraphs qtquick3d qtquicktimeline qtmultimedia qt5compat qtsvg ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia qtimageformats ])}:''${QT_PLUGIN_PATH:-}"
      export FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = [ fonts appleEmojiFont (pkgs.nerd-fonts.symbols-only + "/share/fonts") ]; }}
      QT_SCALE_FACTOR="$(${pkgs.python3}/bin/python3 ${../quickintosh/interface-scale.py})"
      export QT_SCALE_FACTOR
      # Electron loads this optional menu exporter with dlopen. Keep this
      # directory restricted to libdbusmenu; never inject a full runtime here.
      export LD_LIBRARY_PATH="${lib.makeLibraryPath [ pkgs.libdbusmenu ]}:''${LD_LIBRARY_PATH:-}"
      export XDG_SESSION_TYPE=wayland
      export XDG_CURRENT_DESKTOP=Hyprland
      export XDG_SESSION_DESKTOP=Hyprland
      QUICKINTOSH_RENDERER="$(${pkgs.python3}/bin/python3 ${../quickintosh/rendering/launcher-env.py})"
      case "$QUICKINTOSH_RENDERER" in threaded|basic) export QSG_RENDER_LOOP="$QUICKINTOSH_RENDERER" ;; esac
      export QUICKINTOSH_CALCULATOR_ACTION="''${1:-}"
      exec qs -p ${quickintoshRoot}/calculator.qml --no-duplicate
    '';
  };
  calculatorDesktop = pkgs.makeDesktopItem {
    name = "org.quickintosh.Calculator";
    desktopName = "Calculator";
    genericName = "Calculator";
    comment = "Quickintosh scientific calculator, conversions and math notes";
    exec = "${calculatorLauncher}/bin/quickintosh-calculator";
    icon = "accessories-calculator";
    categories = [ "Utility" "Calculator" ];
    keywords = [ "calculadora" "calculatrice" "math" "calculator" "convert" ];
    startupWMClass = "org.quickintosh.Calculator";
  };
  wallpaperBenchmark = pkgs.writeShellApplication {
    name = "quickintosh-wallpaper-benchmark";
    runtimeInputs = [ quickintoshQs pkgs.ffmpeg pkgs.hyprland ];
    text = ''
      export QML_IMPORT_PATH="${quickintoshRendering}/lib/qt-6/qml:${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtmultimedia qt5compat ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia ])}:''${QT_PLUGIN_PATH:-}"
      exec ${pkgs.python3}/bin/python3 ${../quickintosh/live-backdrop/benchmark.py} --qs ${quickintoshQs}/bin/qs --qt-root ${quickintoshRoot} --daemon ${quickintoshAnima}/bin/quickintosh-animad --cli ${quickintoshAnima}/bin/quickintosh-anima "$@"
    '';
  };
  quickGamingDesktop = pkgs.runCommand "org.quickintosh.QuickGaming.desktop" {
    nativeBuildInputs = [ pkgs.imagemagick pkgs.desktop-file-utils ];
  } ''
    mkdir -p "$out/share/applications" "$out/share/pixmaps"
    leaf="$out/share/pixmaps/org.quickintosh.QuickGaming.png"
    # Keep the menu leaf legible at launcher sizes on light and dark wallpaper.
    magick ${../quickintosh/logo/artwork/quickintosh.png} -trim +repage \
      -gravity center -background none -extent 368x368 \
      \( +clone -channel A -morphology Dilate Disk:6 +channel -fill '#24262a' -colorize 100 \) \
      +swap -compose over -composite "$leaf"
    entry="$out/share/applications/org.quickintosh.QuickGaming.desktop"
    substitute ${../quickintosh/gaming/org.quickintosh.QuickGaming.desktop.in} "$entry" \
      --replace-fail '@quickintosh@' '${quickintoshShellPackage}/bin/quickintosh' \
      --replace-fail '@leaf@' "$leaf"
    desktop-file-validate "$entry"
  '';
  activityMonitor = pkgs.writeShellScriptBin "quickintosh-activity-monitor" ''
    export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
    export QUICKINTOSH_TRAFFIC_ASSETS=${tahoeGtk}/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets
    export QUICKINTOSH_WINDOW_STATE=${quickintoshRoot}/window-controls/window_state.py
    exec ${activityMonitorPython}/bin/python3 ${../quickintosh/activity-monitor}/app.py "$@"
  '';
  activityMonitorDesktop = pkgs.makeDesktopItem {
    name = "org.quickintosh.ActivityMonitor";
    desktopName = "Activity Monitor";
    genericName = "System Monitor";
    exec = "${activityMonitor}/bin/quickintosh-activity-monitor";
    icon = "utilities-system-monitor";
    categories = [ "System" "Monitor" ];
    keywords = [ "process" "CPU" "memory" "task manager" "monitor" ];
    startupWMClass = "org.quickintosh.ActivityMonitor";
  };
  quickintoshCloud = pkgs.writeShellApplication {
    name = "quickintosh-cloud";
    runtimeInputs = [ pkgs.rclone pkgs.fuse3 pkgs.coreutils pkgs.xdg-utils ];
    text = ''
      export QUICKINTOSH_CLOUD_COMMAND="$0"
      export QUICKINTOSH_RCLONE=${pkgs.rclone}/bin/rclone
      export QUICKINTOSH_FUSERMOUNT=${pkgs.fuse3}/bin/fusermount3
      exec ${pkgs.python3}/bin/python3 ${shellFiles ../../shell/src/settingsapp [ "cloud.py" "auth_guard.py" ]}/cloud.py "$@"
    '';
  };
  quickintoshClose = pkgs.writeShellApplication {
    name = "quickintosh-close";
    runtimeInputs = [ quickintoshQs pkgs.util-linux pkgs.jq pkgs.coreutils pkgs.procps ];
    text = builtins.readFile ../rice/close-active.sh;
  };
}
