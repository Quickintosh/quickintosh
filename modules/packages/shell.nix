# The quickintosh command, and the package that installs it with its applications.
{
  pkgs, lib, launcher, quickintoshQs, quickintoshRoot, quickintoshGeometry, quickintoshWindowFrames,
  quickintoshWindowGlass, quickLookPython, activityMonitorPython, gamingTV, gamingStream, rosaIslandd,
  rosaTools, intelligenceEnvironment, desktopProfile, finder, finderDesktop, quickLookOpener,
  quickLookDesktop, appStore, quickintoshCloud, activityMonitor, activityMonitorDesktop, calculatorLauncher,
  organizer, calculatorDesktop, quickGamingDesktop, wallpaperBenchmark, quickintoshAnima, shelfJobRunner, shelfMcp,
  intelligence, musicRecognition, ...
}:
rec {
  supportsHyprimate = lib.versions.majorMinor pkgs.hyprland.version == "0.57";
  quickintoshHyprimate = pkgs.callPackage ../quickintosh/compositor/hyprimate.nix {};
  settingsNetworkApplet = pkgs.networkmanagerapplet.overrideAttrs (old: {
    postPatch = (old.postPatch or "") + ''
      sed '/initialize_treeview (list);/r ${../quickintosh/settings-windows/header.c}' -i src/connection-editor/nm-connection-list.c
      substituteInPlace src/connection-editor/nm-connection-list.c --replace-fail '@CLOSE_PNG@' '${../quickintosh/settings-windows/close.png}'
    '';
  });
  whisperModel = pkgs.fetchurl {
    url = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin";
    sha256 = "1zifp9gk9220vysx8a00mzf2sy05ni4l6crx95baivhlvp1mpvb0";
  };
  quickintoshShellPackage = (pkgs.writeShellApplication {
    name = "quickintosh";
    runtimeInputs = [ gamingTV pkgs.systemd gamingStream pkgs.mpv pkgs.yt-dlp pkgs.aria2 pkgs.libsecret pkgs.rclone pkgs.fuse3 pkgs.nodejs_24 pkgs.asar pkgs.codex pkgs.pipewire quickintoshQs rosaIslandd rosaTools pkgs.whisper-cpp pkgs.localsend pkgs.poppler-utils pkgs.librsvg pkgs.libarchive pkgs.tesseract pkgs.zbar pkgs.wf-recorder pkgs.ffmpeg pkgs.pulseaudio pkgs.libnotify pkgs.cava pkgs.psmisc pkgs.libcanberra-gtk3 pkgs.cups pkgs.python3 pkgs.imagemagick pkgs.brightnessctl pkgs.ddcutil
      desktopProfile finder pkgs.glib pkgs.trash-cli pkgs.seahorse pkgs.pika-backup settingsNetworkApplet pkgs.simple-scan pkgs.sane-backends
      pkgs.playerctl pkgs.khal pkgs.vdirsyncer pkgs.translate-shell pkgs.wl-clipboard pkgs.cliphist pkgs.grim pkgs.slurp
      pkgs.hyprpicker pkgs.jq pkgs.curl pkgs.xdg-utils pkgs.xdg-user-dirs
      pkgs.pipewire pkgs.wireplumber pkgs.networkmanager pkgs.bluez pkgs.upower
      pkgs.power-profiles-daemon pkgs.hyprsunset pkgs.procps pkgs.coreutils
      pkgs.util-linux pkgs.findutils pkgs.gnugrep pkgs.gawk pkgs.gnused ];
    text = ''
      export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
      ${intelligenceEnvironment}
      export QUICKINTOSH_BOOT_QS=${quickintoshQs}/bin/qs
      # As in arch/launcher.py. On its own Qt tries NVIDIA first, and wakes it on a laptop with two GPUs.
      export QT_FFMPEG_DECODING_HW_DEVICE_TYPES="''${QT_FFMPEG_DECODING_HW_DEVICE_TYPES:-vaapi,cuda,vdpau}"
      if [ "''${1:-}" = boot-screen ]; then
        # Only the first splash owns the overlay layer. Claim it atomically.
        session="''${HYPRLAND_INSTANCE_SIGNATURE:-}"
        [[ -n "''${XDG_RUNTIME_DIR:-}" && "$session" =~ ^[a-zA-Z0-9_.-]+$ ]] || exit 0
        mode=restart
        if ${pkgs.coreutils}/bin/mkdir -m 700 "$XDG_RUNTIME_DIR/quickintosh-boot-$session" 2>/dev/null; then
          mode=login
        fi
        export QUICKINTOSH_SPLASH_MODE="$mode"
        ${launcher.shellQt}
        splash=(${quickintoshQs}/bin/qs -p ${quickintoshRoot}/BootScreen.qml --no-duplicate)
        if [[ "''${2:-}" == --spawn ]]; then
          "''${splash[@]}" </dev/null >/dev/null 2>&1 &
          echo "$mode"
          exit 0
        fi
        exec "''${splash[@]}"
      fi
      # IPC and registry inspection do not instantiate QML. Do not rerun config
      # migrations and font/plugin setup for every volume key or panel shortcut.
      case "''${1:-}" in
        update)
          shift
          exec ${pkgs.python3}/bin/python3 -I ${../../arch/update.py} "$@"
          ;;
        brightness)
          shift
          exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/tools/brightness.py "$@"
          ;;
        freeze-report)
          shift
          exec ${pkgs.python3}/bin/python3 -I ${quickintoshRoot}/tools/freeze-report.py "$@"
          ;;
        settings-restore)
          exec ${quickLookPython}/bin/python3 ${quickintoshRoot}/settingsapp/backend.py --restore
          ;;
        spotify-queue)
          shift
          exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/spotify_flatpak.py "$@"
          ;;
        ipc|kill)
          active_config="$(${pkgs.python3}/bin/python3 ${../quickintosh/icon-styles/ipc-path.py} ${quickintoshRoot})"
          # The IPC client reserves "show" for introspection. Existing sessions
          # can still have the old, unescaped Action Ring shortcut loaded.
          if [[ "$*" == "ipc call actionRing show" ]]; then
            set -- ipc call -- actionRing show
          fi
          exec ${quickintoshQs}/bin/qs -p "$active_config" "$@"
          ;;
        list|log|--help|--version)
          if [ "''${QUICKINTOSH_ISOLATED:-}" != 1 ]; then
            ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/ensure_ring_shortcut.py
          fi
          exec ${quickintoshQs}/bin/qs -p ${quickintoshRoot} "$@"
          ;;
      esac
      case "''${1:-}" in
        ""|--no-duplicate)
          mode="''${QUICKINTOSH_BOOT_STARTED:-}"
          unset QUICKINTOSH_BOOT_STARTED
          # Delay the service until the desktop has had time to map.
          (sleep 5; exec ${finder}/bin/quickintosh-finder --gapplication-service) </dev/null >/dev/null 2>&1 &
          if [[ -z "$mode" ]]; then
            mode="$("$0" boot-screen --spawn)"
          fi
          # Detached apps inherit the environment but have a different PID.
          if [[ "$mode" == restart || "$mode" == 1 ]]; then
            export QUICKINTOSH_RESTART_PID=$$
          fi
          ;;
      esac
      # Direct systemd startup also repairs a legacy host binding after reboot.
      if [ "''${QUICKINTOSH_ISOLATED:-}" != 1 ]; then
        ${pkgs.python3}/bin/python3 ${../rice/legacy_glass.py}
        ${pkgs.python3}/bin/python3 ${../rice/browser_bind.py}
      fi
      # An isolated session moves wallpapers at login, outside live updates.
      keep_wallpapers=
      if [ "''${QUICKINTOSH_ISOLATED:-}" != 1 ] || [ ! -e "$HOME/.config/quickintosh/shell-config.json" ]; then
        keep_wallpapers=1
      fi
      ${pkgs.python3}/bin/python3 ${../../scripts/setup-defaults.py} ${quickintoshRoot}/quickintosh-defaults ${quickintoshRoot}/assets/wallpapers/1760340810.jpg ${quickintoshRoot}/assets/wallpapers/1760340810.mp4
      mkdir -p "$HOME/.config/quickintosh/core" "$HOME/.config/quickintosh/rosa" "$HOME/.local/state/quickintosh/emoji"
      # Prepare the official Flatpak companion without blocking QML startup or
      # restarting music. The desktop launcher also repairs it after updates.
      ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/spotify_flatpak.py --auto --register "$0" >> "$HOME/.local/state/quickintosh/spotify-queue-setup.log" 2>&1 &
      ${pkgs.python3}/bin/python3 ${../quickintosh/bootstrap.py} ${quickintoshRoot}/assets/wallpapers/1760340810.jpg
      if [ -n "$keep_wallpapers" ]; then
        ${pkgs.python3}/bin/python3 ${../../arch/wallpapers.py} ${quickintoshRoot}/assets || true
      fi
      export QUICKINTOSH_WHISPER_MODEL="${whisperModel}"
      ${launcher.shellQt}
      export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
      export GIO_EXTRA_MODULES="${pkgs.gvfs}/lib/gio/modules:''${GIO_EXTRA_MODULES:-}"
      export XDG_DATA_DIRS="${quickintoshRoot}/share:''${XDG_DATA_DIRS:-/run/current-system/sw/share}"
      ${pkgs.python3}/bin/python3 ${../quickintosh/rendering/ensure-geometry.py} ${quickintoshGeometry}/lib/quickintosh-geometry.so
      ${lib.optionalString supportsHyprimate ''
        ${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} quickintosh-capture-guard ${quickintoshGeometry}/lib/quickintosh-capture-guard.so
        ${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} quickintosh-maximize-contour ${quickintoshGeometry}/lib/quickintosh-maximize-contour.so
      ''}
      ${lib.optionalString supportsHyprimate "${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} quickintosh-window-frames ${quickintoshWindowFrames}/lib/quickintosh-window-frames.so"}
      ${lib.optionalString supportsHyprimate "${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} quickintosh-minimize ${quickintoshWindowFrames}/lib/quickintosh-minimize.so"}
      ${lib.optionalString supportsHyprimate "${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} quickintosh-terminal ${quickintoshWindowFrames}/lib/quickintosh-terminal.so"}
      ${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} hyprglass ${quickintoshWindowGlass}/lib/hyprglass.so ${../../shell/src/settingsapp/native_glass.py}
      ${lib.optionalString supportsHyprimate ''
        ${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} hyprimate ${quickintoshHyprimate}/lib/hyprimate.so
        ${pkgs.python3}/bin/python3 ${../quickintosh/compositor/load-plugin.py} quickintosh-quicklook-order ${quickintoshGeometry}/lib/quickintosh-quicklook-order.so
      ''}

      ${launcher.session}
      ${launcher.renderLoop { inherited = true; }}
      ${launcher.scale}
      exec ${quickintoshQs}/bin/qs -p ${quickintoshRoot} "$@"
    '';
  }).overrideAttrs { version = quickintoshRoot.version; };
  quickintoshPackage = pkgs.runCommand "quickintosh" {} ''
    mkdir -p $out/bin $out/share/applications
    ln -s ${pkgs.asar}/bin/asar $out/bin/asar
    ln -s ${quickintoshCloud}/bin/quickintosh-cloud $out/bin/quickintosh-cloud
    ln -s ${activityMonitor}/bin/quickintosh-activity-monitor $out/bin/quickintosh-activity-monitor
    ln -s ${activityMonitorDesktop}/share/applications/* $out/share/applications/
    ln -s ${quickintoshShellPackage}/bin/quickintosh $out/bin/quickintosh
    ln -s ${finder}/bin/quickintosh-finder $out/bin/quickintosh-finder
    ln -s ${quickLookOpener}/bin/quickintosh-quicklook $out/bin/quickintosh-quicklook
    ln -s ${appStore}/bin/quickintosh-app-store $out/bin/quickintosh-app-store
    # Keep the standalone Nix package as complete as the NixOS session.
    for package in ${musicRecognition} ${intelligence} ${shelfJobRunner} ${shelfMcp} ${organizer} ${calculatorLauncher} ${desktopProfile} ${quickintoshAnima} ${wallpaperBenchmark}; do
      for command in "$package"/bin/*; do
        ln -s "$command" "$out/bin/$(basename "$command")"
      done
    done
    for desktop in ${finderDesktop} ${quickLookDesktop} ${organizer} ${calculatorDesktop} ${quickGamingDesktop} ${appStore}; do
      ln -s "$desktop"/share/applications/* $out/share/applications/
    done
  '';
}
