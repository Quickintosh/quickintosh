# Applications and commands that run beside the shell.
{
  pkgs, launcher, shellFiles, tahoeIconBank, tahoeGtk, iconMaterialPython, activityMonitorPython, quickintoshQs,
  quickintoshAnima, quickintoshRoot, quickintoshShellPackage, ...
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
  organizer = let
    python = pkgs.python3.withPackages (p: [ p.pyside6 p.pygobject3 p.icalendar p.google-auth-oauthlib ]);
    make = mode: name: icon: let
      command = "quickintosh-${pkgs.lib.toLower mode}";
      run = pkgs.writeShellScriptBin command ''
        export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
        export QUICKINTOSH_WINDOW_STATE=${quickintoshRoot}/window-controls/window_state.py
        export QI_ROOT=${quickintoshRoot}
        export PYTHONPATH=${../quickintosh/activity-monitor}
        export PATH=${pkgs.lib.makeBinPath [ pkgs.libsecret pkgs.vdirsyncer pkgs.libnotify ]}:$PATH
        exec ${python}/bin/python3 ${../quickintosh/organizer}/app.py ${mode} "$@"
      '';
      desktop = pkgs.makeDesktopItem {
        name = "org.quickintosh.${mode}";
        desktopName = mode;
        extraConfig."Name[pt_BR]" = name;
        exec = "${run}/bin/${command}";
        icon = icon;
        categories = [ "Office" ];
      };
    in [ run desktop ];
  in pkgs.symlinkJoin {
    name = "quickintosh-organizer";
    paths = make "Calendar" "Calendário" "${quickintoshRoot}/assets/organizer/quickintosh-calendar.png"
      ++ make "Reminders" "Lembretes" "${tahoeIconBank}/layered-icons/design/light/Reminders.png"
      ++ make "Mail" "Mail" "${tahoeIconBank}/layered-icons/design/light/Mail.png"
      ++ make "Accounts" "Contas de Internet" "${tahoeIconBank}/layered-icons/native/light/online-account.png";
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
      ${launcher.shellQt}
      ${launcher.scale}
      ${launcher.session}
      ${launcher.renderLoop { inherited = false; }}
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
      ${launcher.qt { qml = [ "qtmultimedia" "qt5compat" ]; plugins = [ "qtmultimedia" ]; }}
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
