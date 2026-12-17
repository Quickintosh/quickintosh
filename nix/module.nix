{ inputs }:
{ config, lib, pkgs, ... }:
let cfg = config.quickintosh; in {
  options.quickintosh = {
    enable = lib.mkEnableOption "the Quickintosh desktop";
    macApps.enable = lib.mkEnableOption "experimental macOS application compatibility with Darling";
    macApps.experimental.enable = lib.mkEnableOption "the separate Swift/Combine development runtime (incomplete app compatibility)";
    user = lib.mkOption { type = lib.types.str; description = "Existing normal user receiving the desktop configuration"; };
    discord.enable = lib.mkEnableOption "Discord clients with the Dynamic Island companion built in";
    discord.clients = lib.mkOption { type = lib.types.listOf (lib.types.enum [ "canary" "ptb" "stable" ]); default = [ "canary" ]; description = "Discord channels to install with the companion"; };
  };
  imports = [
    (import ./discord.nix)
    ({ config, lib, pkgs, ... }: lib.mkIf config.quickintosh.enable (import ../modules/rice.nix {
      inherit config lib pkgs;
      inherit (inputs) caelestia-shell noctalia-legacy-src rosa-src eqsh-src;
      storePkgs = inputs.hyprland-src.inputs.nixpkgs.legacyPackages.${pkgs.stdenv.hostPlatform.system};
      # The same packages CI compiles the wallpaper engine with, so its name matches the cache.
      enginePkgs = inputs.nixpkgs.legacyPackages.${pkgs.stdenv.hostPlatform.system};
      # A path input nested in this repository can inherit the parent Git rev.
      # Normalize its source so docs/installer commits don't rebuild all assets.
      quickintosh-src = {
        outPath = builtins.path {
          path = inputs.quickintosh-src.outPath;
          name = "quickintosh-upstream";
          filter = path: _: !(lib.hasSuffix "/assets/icons/dropdown/store.svg" path
            || lib.hasSuffix "/assets/icons/spotlight/applications.svg" path);
        };
        rev = (builtins.fromJSON (builtins.readFile ../upstream/SOURCES.json)).quickintosh.revision;
      };
    }))
    ({ config, lib, pkgs, ... }: lib.mkIf config.quickintosh.enable (import ../modules/hyprland.nix { inherit config lib pkgs; inherit (inputs) caelestia-shell; }))
    ({ config, pkgs, ... }: lib.mkIf config.quickintosh.enable ((import ./overlay.nix { inherit inputs; }) { inherit pkgs; }))
  ];
  config = lib.mkIf cfg.enable {
    assertions = [{ assertion = builtins.hasAttr cfg.user config.users.users; message = "Create quickintosh.user in users.users before enabling Quickintosh."; }];
    nix.settings.extra-substituters = [ "https://quickintosh.cachix.org" ];
    nix.settings.extra-trusted-public-keys = [ "quickintosh.cachix.org-1:B04vWXj0jhmDGZ+w3MRFzVxnrEScH+x6uO9GyOlHp6A=" ];
    services.dbus.enable = true;
    services.gvfs.enable = true;
    services.flatpak.enable = true;
    services.gnome.gnome-keyring.enable = true;
    services.pipewire = { enable = true; pulse.enable = true; alsa.enable = true; wireplumber.enable = true; };
    security.rtkit.enable = true;
    networking.networkmanager.enable = lib.mkDefault true;
    hardware.bluetooth.enable = lib.mkDefault true;
    hardware.i2c.enable = true;
    programs.dconf.enable = true;
    programs.gamemode.enable = true;
    users.users.${cfg.user}.extraGroups = [ "video" "audio" "input" "i2c" "networkmanager" ];
    environment.systemPackages = with pkgs; [ kitty matugen mpv pavucontrol kdePackages.kdeconnect-kde bibata-cursors ]
      ++ lib.optionals cfg.macApps.enable [ (import ../packages/mac-apps.nix { inherit pkgs; experimental = cfg.macApps.experimental.enable; }) ];
    fonts.packages = with pkgs; [ nerd-fonts.jetbrains-mono liberation_ttf ];
    xdg.portal.extraPortals = [ pkgs.xdg-desktop-portal-gtk ];
  };
}
