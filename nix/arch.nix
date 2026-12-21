{ desktop, inputs }:
let
  pkgs = desktop.pkgs;
  config = desktop.config;
  find = name: builtins.head (builtins.filter (p: p.name == name || (p.pname or "") == name) config.environment.systemPackages);
  runtime = pkgs.buildEnv {
    name = "quickintosh-arch-runtime";
    paths = [ config.system.build.quickintoshGtk config.system.build.quickintoshIcons
      (builtins.head (builtins.filter (pkg: (pkg.name or "") == "quickintosh-sf-fonts") config.fonts.packages))
      (import ../modules/quickintosh/finder-portal/package.nix { inherit pkgs; }) (import ../modules/quickintosh/share-picker/cursor.nix { inherit pkgs; }) config.programs.hyprland.portalPackage config.system.build.appleEmoji config.system.build.quickintosh
      config.system.build.riceShell config.system.build.quickintoshClose (find "quickintosh-finder") (find "quickintosh-finder.desktop")
      (find "quickintosh-quicklook") (find "quickintosh-quicklook.desktop")
      (find "quickintosh-anima") (find "quickintosh-wallpaper-benchmark") (find "quickintosh-calculator") (find "quickintosh-app-store") (find "quickintosh-activity-monitor") (find "org.quickintosh.ActivityMonitor.desktop") (find "org.quickintosh.Calculator.desktop") (find "org.quickintosh.QuickGaming.desktop")
      (find "quickintosh-desktop-profile") (find "rice-file-manager")
      (find "quickintosh-discord-install") config.system.build.noctaliaLegacy
      config.system.build.eqsh pkgs.noctalia-shell
      (builtins.head (builtins.filter (p: pkgs.lib.hasPrefix "caelestia-shell-" p.name) config.environment.systemPackages))
      (builtins.head (builtins.filter (p: pkgs.lib.hasPrefix "caelestia-cli-" p.name) config.environment.systemPackages)) ] ++ (with pkgs; [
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
      ln -s ${(find "quickintosh-finder")}/bin/quickintosh-finder $out/bin/nautilus
      service=$out/share/dbus-1/services/org.gnome.Nautilus.service
      rm "$service"
      cat > "$service" <<EOF
[D-BUS Service]
Name=org.gnome.Nautilus
Exec=${(find "quickintosh-finder")}/bin/quickintosh-finder --gapplication-service
EOF
    '';
    ignoreCollisions = true;
    pathsToLink = [ "/bin" "/share" "/lib" "/libexec" ];
  };
in pkgs.runCommand "quickintosh-arch-bundle" {} ''
  mkdir -p $out/config $out/arch
  ln -s ${runtime} $out/runtime
  ln -s ${config.system.build.quickintoshSource} $out/shell
  ln -s ${config.system.build.quickintoshGeometry} $out/geometry
  ln -s ${config.system.build.quickintoshFinderTheme} $out/finder-theme
  ln -s ${config.system.build.quickintoshGlass} $out/glass
  ln -s ${config.system.build.quickintoshWindowFrames} $out/window-frames
  cp -r ${find "hyprland-config"} $out/hypr
  cp -r ${find "infinite-desktop-scripts"} $out/scripts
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
  for file in guard.py install-clients.py main-hook.cjs electron-menu.cjs discord-bridge.js; do
    cp ${../modules/quickintosh/voice}/$file $out/discord-repair/$file
  done
  cp ${../modules/quickintosh/voice/systemd}/* $out/discord-repair/systemd/
  cp ${../modules/quickintosh/arch-pam.py} $out/arch/host-pam.py
''
