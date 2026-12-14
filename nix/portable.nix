{ config, lib, pkgs, ... }:
let
  launcher = pkgs.writeShellScriptBin "start-quickintosh" ''
    exec /opt/quickintosh/bin/quickintosh-update session
  '';
  session = pkgs.runCommand "quickintosh-wayland-session" {
    passthru.providedSessions = [ "quickintosh" ];
  } ''
    mkdir -p $out/share/wayland-sessions
    cat > $out/share/wayland-sessions/quickintosh.desktop <<EOF
[Desktop Entry]
Name=Quickintosh
Type=Application
Exec=${launcher}/bin/start-quickintosh
DesktopNames=Quickintosh;Hyprland;
EOF
  '';
in {
  options.quickintoshPortable.enable = lib.mkEnableOption "the prebuilt Quickintosh session";
  config = lib.mkIf config.quickintoshPortable.enable {
    environment.systemPackages = [ launcher ];
    services.displayManager.sessionPackages = [ session ];
    security.polkit.enable = true;
    security.pam.services.quickintosh-lock = {};
    security.pam.services.quickintosh-lock-fprint = {};
    services.dbus.enable = true;
    services.pipewire.enable = true;
    services.pipewire.wireplumber.enable = true;
    hardware.graphics.enable = true;
    xdg.portal.enable = true;
    xdg.portal.extraPortals = [ pkgs.xdg-desktop-portal-gtk ];
  };
}
