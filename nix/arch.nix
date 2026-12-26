{ desktop, inputs, hyprland-config, workspace-scripts }:
let
  pkgs = desktop.pkgs;
  config = desktop.config;
  inherit (config.system) build;
  packages = build.quickintoshPackages;
  runtime = pkgs.buildEnv {
    name = "quickintosh-arch-runtime";
    paths = [ build.quickintoshGtk build.quickintoshIcons
      packages.sfFonts
      (import ../modules/quickintosh/finder-portal/package.nix { inherit pkgs; }) (import ../modules/quickintosh/share-picker/cursor.nix { inherit pkgs; }) config.programs.hyprland.portalPackage build.appleEmoji build.quickintosh
      build.riceShell build.quickintoshClose packages.finder packages.finderDesktop
      packages.quickLookOpener packages.quickLookDesktop
      packages.quickintoshAnima packages.wallpaperBenchmark packages.organizer packages.calculatorLauncher packages.appStore packages.activityMonitor packages.activityMonitorDesktop packages.calculatorDesktop packages.quickGamingDesktop
      packages.desktopProfile packages.riceFileManager
      build.quickintoshDiscordInstall build.noctaliaLegacy
      build.eqsh pkgs.noctalia-shell
      packages.caelestiaPackage
      packages.caelestiaCli ] ++ (with pkgs; [
        unzip aria2 yt-dlp ffmpeg zenity wlr-randr hyprshot swappy imagemagick tesseract zbar translate-shell
        espeak-ng pulseaudio kdePackages.breeze-icons xdg-user-dirs shared-mime-info
        bash jq bc python3 libnotify xdg-utils rclone wf-recorder which coreutils findutils gnugrep gawk gnused curl procps
        hyprland xdg-desktop-portal-gtk
        kitty matugen mpv playerctl wl-clipboard cliphist grim slurp satty
        hyprpicker hyprsunset brightnessctl ddcutil wireplumber pipewire
        glib gsettings-desktop-schemas nautilus gvfs polkit_gnome
        bibata-cursors nerd-fonts.symbols-only liberation_ttf
        qt6.qtwayland qt6.qtsvg qt6.qtimageformats fontconfig
      ]);
    # Every public Nautilus entry point must load the Finder control integration.
    # The Finder wrapper itself uses its private patched Nautilus dependency.
    postBuild = ''
      rm $out/bin/nautilus
      ln -s ${packages.finder}/bin/quickintosh-finder $out/bin/nautilus
      service=$out/share/dbus-1/services/org.gnome.Nautilus.service
      rm "$service"
      cat > "$service" <<EOF
[D-BUS Service]
Name=org.gnome.Nautilus
Exec=${packages.finder}/bin/quickintosh-finder --gapplication-service
EOF
    '';
    ignoreCollisions = true;
    pathsToLink = [ "/bin" "/share" "/lib" "/libexec" ];
  };
in pkgs.runCommand "quickintosh-arch-bundle" {} ''
  mkdir -p $out/config $out/arch
  ln -s ${runtime} $out/runtime
  ln -s ${build.quickintoshSource} $out/shell
  ln -s ${build.quickintoshGeometry} $out/geometry
  ln -s ${build.quickintoshFinderTheme} $out/finder-theme
  ln -s ${build.quickintoshGlass} $out/glass
  ln -s ${build.quickintoshWindowFrames} $out/window-frames
  cp -r ${hyprland-config} $out/hypr
  cp -r ${workspace-scripts} $out/scripts
  test -f $out/hypr/hyprland.lua
  for helper in special-toggle.sh toggle-special-left.sh toggle-special-right.sh toggle-special-public.sh toggle-special-scratchpad.sh toggle-stream-hide.sh canvas-zoom-reset.sh infinite-desktop-scroll-sidemove.sh; do
    test -x "$out/scripts/$helper" || { echo "Missing workspace helper: $helper" >&2; exit 1; }
  done
  cp ${config.environment.etc."nixos-rice/shells.json".source} $out/config/shells.json
  cp ${../modules/rice/catalog.json} $out/config/rices.json
  cp -r ${../arch}/. $out/arch/
  cat > $out/update.json <<'EOF'
${builtins.toJSON { schema = 1; repository = "https://github.com/Quickintosh/quickintosh.git"; revision = inputs.self.rev or null; }}
EOF
  mkdir -p $out/discord-repair/systemd
  cp ${import ./discord-companion.nix { inherit (pkgs) lib; }}/* $out/discord-repair/
  cp ${../modules/quickintosh/voice/systemd}/* $out/discord-repair/systemd/
  cp ${../shell/src/tools/arch-pam.py} $out/arch/host-pam.py
''
