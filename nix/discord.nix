{ config, lib, pkgs, ... }:
let
  files = import ./discord-companion.nix { inherit lib; };
  companion = pkgs.equicord.overrideAttrs (old: {
    postInstall = (old.postInstall or "") + ''
      test -f $out/desktop/renderer.js
      cat ${files}/discord-bridge.js >> $out/desktop/renderer.js
    '';
  });
  clients = { stable = pkgs.discord; ptb = pkgs.discord-ptb; canary = pkgs.discord-canary; };
  installer = pkgs.writeShellApplication {
    name = "quickintosh-discord-install";
    runtimeInputs = [ pkgs.python3 pkgs.nodejs ];
    text = ''
      exec python3 ${../scripts/discord-install.py} ${files} "$@"
    '';
  };
in {
  config = lib.mkIf config.quickintosh.enable {
    # Official Discord metadata needs no client mod. Repair persists outside the
    # shell process and observes updater replacements in the user's profile.
    systemd.user.services.quickintosh-discord-watch = {
      description = "Maintain Quickintosh voice metadata in official Discord";
      wantedBy = [ "default.target" "graphical-session.target" ];
      partOf = [ "graphical-session.target" ];
      environment.QI_DISCORD_WATCH_OWNER = "1";
      serviceConfig = {
        ExecStart = "${pkgs.python3}/bin/python3 ${files}/guard.py";
        Restart = "on-failure";
        RestartSec = 10;
        Nice = 15;
      };
      path = [ pkgs.nodejs pkgs.asar ];
    };
    system.build.quickintoshDiscordInstall = installer;
    environment.systemPackages = [ installer ] ++ lib.optionals config.quickintosh.discord.enable
      (map (name: clients.${name}.override { withEquicord = true; equicord = companion; }) config.quickintosh.discord.clients);
  };
}
