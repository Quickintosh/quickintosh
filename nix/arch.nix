{ desktop, inputs, portable ? false }:
let
  pkgs = desktop.pkgs;
  config = desktop.config;
  find = name: builtins.head (builtins.filter (p: p.name == name || (p.pname or "") == name) config.environment.systemPackages);
  router = if !portable then config.system.build.riceShell else pkgs.writeShellScriptBin "rice-shell" ''
    exec ${pkgs.python3}/bin/python3 ${../modules/rice}/rice-shell.py "$@"
  '';
  manager = if !portable then find "rice-file-manager" else pkgs.writeShellScriptBin "rice-file-manager" ''
    exec ${find "quickintosh-finder"}/bin/quickintosh-finder "$@"
  '';
  runtime = pkgs.buildEnv {
    name = "quickintosh-arch-runtime";
    paths = [ (import ../modules/quickintosh/finder-portal/package.nix { inherit pkgs; }) (import ../modules/quickintosh/share-picker/cursor.nix { inherit pkgs; }) config.programs.hyprland.portalPackage config.system.build.appleEmoji config.system.build.quickintosh
      router (find "quickintosh-finder") (find "quickintosh-finder.desktop")
      (find "quickintosh-quicklook") (find "quickintosh-quicklook.desktop")
      (find "quickintosh-anima") (find "quickintosh-wallpaper-benchmark") (find "quickintosh-calculator") (find "quickintosh-activity-monitor") (find "org.quickintosh.ActivityMonitor.desktop") (find "org.quickintosh.Calculator.desktop")
      (find "quickintosh-desktop-profile") manager
    ] ++ pkgs.lib.optionals portable [ pkgs.rclone pkgs.libnotify pkgs.xdg-utils pkgs.quickshell pkgs.wf-recorder pkgs.fuzzel pkgs.which ] ++ pkgs.lib.optionals (!portable) [
      (find "quickintosh-discord-install") config.system.build.noctaliaLegacy
      config.system.build.eqsh pkgs.noctalia-shell
      (builtins.head (builtins.filter (p: pkgs.lib.hasPrefix "caelestia-shell-" p.name) config.environment.systemPackages))
      (builtins.head (builtins.filter (p: pkgs.lib.hasPrefix "caelestia-cli-" p.name) config.environment.systemPackages)) ] ++ (with pkgs; [
        bash jq bc python3 coreutils findutils gnugrep gawk gnused curl procps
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
  cp -r ${find "hyprland-config"} $out/hypr
  cp -r ${find "infinite-desktop-scripts"} $out/scripts
  test -f $out/hypr/hyprland.lua
  for helper in special-toggle.sh toggle-special-left.sh toggle-special-right.sh toggle-special-public.sh toggle-special-scratchpad.sh toggle-stream-hide.sh canvas-zoom-reset.sh infinite-desktop-scroll-sidemove.sh; do
    test -x "$out/scripts/$helper" || { echo "Missing workspace helper: $helper" >&2; exit 1; }
  done
  cp ${config.environment.etc."nixos-rice/shells.json".source} $out/config/shells.json
  cp ${../modules/rice/catalog.json} $out/config/rices.json
  ${if portable then ''
    ln -s ${inputs.nixgl.packages.x86_64-linux.nixGLIntel} $out/graphics
    cp ${../modules/quickintosh/arch-pam.py} $out/arch/host-pam.py
  '' else ''
  cp -r ${../arch}/. $out/arch/
  mkdir -p $out/discord-repair/systemd
  for file in guard.py install-clients.py main-hook.cjs electron-menu.cjs discord-bridge.js; do
    cp ${../modules/quickintosh/voice}/$file $out/discord-repair/$file
  done
  cp ${../modules/quickintosh/voice/systemd}/* $out/discord-repair/systemd/
  cp ${../modules/quickintosh/arch-pam.py} $out/arch/host-pam.py
  ''}
''
