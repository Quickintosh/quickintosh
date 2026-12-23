# The other desktop shells, the command that switches between them and their first settings.
{
  pkgs, lib, home, caelestia-shell, noctalia-legacy-src, eqsh-src, quickintoshQs, quickintoshRoot,
  quickintoshShellPackage, desktopProfile, ...
}:
rec {
  system = pkgs.stdenv.hostPlatform.system;
  caelestiaPackage = caelestia-shell.packages.${system}.with-cli.override {
    hyprland = pkgs.hyprland;
  };
  caelestiaCli = caelestia-shell.inputs.caelestia-cli.packages.${system}.default;
  noctaliaLegacyRevision = builtins.substring 0 8 (noctalia-legacy-src.rev or "a08ff361");
  noctaliaLegacyVersion = "4.7.7+legacy.${noctaliaLegacyRevision}";
  noctaliaLegacyBase = noctalia-legacy-src.packages.${system}.default;
  noctaliaLegacyPackage =
    (pkgs.writeShellApplication {
      name = "noctalia-legacy";
      runtimeInputs = [ noctaliaLegacyBase ];
      text = ''
        export NOCTALIA_CONFIG_DIR="''${NOCTALIA_CONFIG_DIR:-${home}/.config/noctalia-legacy}"
        export NOCTALIA_CACHE_DIR="''${NOCTALIA_CACHE_DIR:-${home}/.cache/noctalia-legacy}"
        exec ${noctaliaLegacyBase}/bin/noctalia-shell "$@"
      '';
    }).overrideAttrs
      {
        pname = "noctalia-legacy";
        version = noctaliaLegacyVersion;
        meta = {
          description = "Noctalia v4 legacy desktop shell built with Quickshell";
          license = lib.licenses.mit;
          mainProgram = "noctalia-legacy";
          platforms = lib.platforms.linux;
        };
      };
  eqshRoot = pkgs.stdenvNoCC.mkDerivation {
    pname = "eqsh-source";
    version = "26.1.1-${builtins.substring 0 8 eqsh-src.rev}";
    src = eqsh-src;
    dontBuild = true;
    dontFixup = true;
    installPhase = ''
      cp -r eqsh $out
      chmod -R u+w $out
      ${pkgs.python3}/bin/python3 ${../eqsh/patch-source.py} $out ${../eqsh/ipc.qml}
    '';
  };
  eqshPackage = (pkgs.writeShellApplication {
    name = "eqsh";
    runtimeInputs = [ quickintoshQs pkgs.python3 pkgs.coreutils pkgs.findutils pkgs.gnugrep pkgs.gawk pkgs.gnused pkgs.util-linux
      pkgs.pipewire pkgs.wireplumber pkgs.networkmanager pkgs.bluez pkgs.upower pkgs.playerctl
      pkgs.wl-clipboard pkgs.cliphist pkgs.grim pkgs.slurp pkgs.satty pkgs.brightnessctl pkgs.ddcutil
      pkgs.hyprland pkgs.curl pkgs.jq pkgs.glib pkgs.xdg-utils pkgs.which pkgs.procps ];
    text = ''
      python3 ${../eqsh/bootstrap.py}
      export QML_IMPORT_PATH="${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtmultimedia qt5compat qtsvg ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia qtimageformats ])}:''${QT_PLUGIN_PATH:-}"
      export FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = [ (eqsh-src + "/eqsh/media/fonts") ]; }}
      exec ${quickintoshQs}/bin/qs -p ${eqshRoot} "$@"
    '';
  }).overrideAttrs { version = eqshRoot.version; };
  shells = {
    default = "noctalia";
    shells = {
      noctalia = {
        label = "Noctalia C++";
        version = pkgs.noctalia-shell.version;
      };
      noctalia-legacy = {
        label = "Noctalia Stable (Legacy/Quickshell)";
        version = noctaliaLegacyVersion;
      };
      eqsh = { label = "eqSh"; version = eqshRoot.version; };
      quickintosh = {
        label = "Quickintosh";
        version = quickintoshRoot.version;
      };
      caelestia = {
        label = "Caelestia Shell";
        version = caelestiaPackage.version;
      };
    };
  };
  shellManifest = pkgs.writeText "nixos-rice-shells.json" (builtins.toJSON shells);
  riceShell = pkgs.stdenvNoCC.mkDerivation {
    pname = "rice-shell-manager";
    version = "1.0.0";
    src = ../rice;
    nativeBuildInputs = [ pkgs.makeWrapper ];
    dontBuild = true;
    installPhase = ''
      install -Dm755 rice-shell.py $out/libexec/rice-shell/rice-shell.py
      install -Dm644 browser_bind.py $out/libexec/rice-shell/browser_bind.py
      install -Dm644 legacy_glass.py $out/libexec/rice-shell/legacy_glass.py
      install -Dm644 ${../../shell/src/tools/brightness.py} $out/libexec/rice-shell/brightness.py
      makeWrapper ${pkgs.python3}/bin/python3 $out/bin/rice-shell \
        --add-flags "$out/libexec/rice-shell/rice-shell.py" \
        --set-default RICE_SHELL_MANIFEST /etc/nixos-rice/shells.json \
        --prefix PATH : ${
          lib.makeBinPath [
            desktopProfile
            caelestiaPackage
            caelestiaCli
            pkgs.coreutils
            pkgs.brightnessctl
            pkgs.ddcutil
            pkgs.fuzzel
            pkgs.grim
            pkgs.hyprland
            pkgs.hyprsunset
            pkgs.noctalia-shell
            noctaliaLegacyPackage
            quickintoshShellPackage
            eqshPackage
            pkgs.procps
            pkgs.slurp
            pkgs.wf-recorder
            pkgs.wireplumber
            pkgs.wl-clipboard
          ]
        }
    '';
    meta = {
      description = "Runtime desktop-shell selector for Noctalia C++, Noctalia legacy and Caelestia";
      license = lib.licenses.mit;
      mainProgram = "rice-shell";
      platforms = lib.platforms.linux;
    };
  };
  riceManager = pkgs.stdenvNoCC.mkDerivation {
    pname = "nixos-rice-manager";
    version = "1.0.0";
    src = ../rice;
    nativeBuildInputs = [ pkgs.makeWrapper ];
    dontBuild = true;
    installPhase = ''
      install -Dm755 rice-manager.py $out/libexec/nixos-rice/rice-manager.py
      install -Dm644 catalog.json $out/share/nixos-rice/catalog.json
      makeWrapper ${pkgs.python3}/bin/python3 $out/bin/rice-manager \
        --add-flags "$out/libexec/nixos-rice/rice-manager.py" \
        --set-default RICE_CATALOG /etc/nixos-rice/rices.json \
        --set-default RICE_SHELL_BIN ${riceShell}/bin/rice-shell \
        --prefix PATH : ${
          lib.makeBinPath [
            caelestiaPackage
            caelestiaCli
            pkgs.coreutils
            pkgs.kitty
            pkgs.noctalia-shell
            noctaliaLegacyPackage
            riceShell
          ]
        }
    '';
    meta = {
      description = "Transactional rice profiles for Noctalia and Caelestia";
      license = lib.licenses.mit;
      mainProgram = "rice-manager";
      platforms = lib.platforms.linux;
    };
  };
  shellDefaults = pkgs.writeText "caelestia-shell-defaults.json" (
    builtins.toJSON {
      general = {
        showOverFullscreen = true;
        apps = {
          terminal = [ "kitty" ];
          audio = [ "pavucontrol" ];
          playback = [ "mpv" ];
          explorer = [ "dolphin" ];
        };
        idle.timeouts = [
          {
            timeout = 600;
            idleAction = "dpms off";
            returnAction = "dpms on";
          }
          {
            timeout = 660;
            idleAction = "lock";
          }
          {
            enabled = false;
            timeout = 1800;
            idleAction = [ "suspendThenHibernate" ];
          }
        ];
      };
      paths.wallpaperDir = "${home}/Pictures/Wallpapers";
    }
  );
  cliDefaults = pkgs.writeText "caelestia-cli-defaults.json" (
    builtins.toJSON {
      theme = {
        enableTerm = false;
        enableHypr = false;
        enableDiscord = false;
        enableSpicetify = false;
        enablePandora = false;
        enableFuzzel = true;
        enableBtop = false;
        enableNvtop = false;
        enableHtop = false;
        enableGtk = false;
        enableQt = false;
        enableWarp = false;
        enableChromium = false;
        enableZed = false;
        enableCava = false;
      };
    }
  );
}
