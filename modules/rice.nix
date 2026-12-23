{
  caelestia-shell,
  config,
  lib,
  noctalia-legacy-src,
  rosa-src,
  eqsh-src,
  storePkgs,
  enginePkgs,
  pkgs,
  ...
}:
let
  riceUser = config.quickintosh.user;
  riceHome = config.users.users.${riceUser}.home;
  packages = import ./packages {
    inherit pkgs lib storePkgs enginePkgs caelestia-shell noctalia-legacy-src rosa-src eqsh-src;
    home = riceHome;
  };
in
with packages;
{
  # Expose the exact installed wrapper as a cheap, explicit source-update
  # target without searching through environment.systemPackages.
  system.build.noctaliaLegacy = noctaliaLegacyPackage;
  system.build.quickintosh = quickintoshPackage;
  system.build.quickintoshClose = quickintoshClose;
  system.build.quickintoshActivityMonitor = activityMonitor;
  system.build.quickintoshControllerPhotos = controllerPhotos;
  system.build.quickintoshControllers = controllerManager;
  system.build.quickintoshGamingPython = gamingPython;
  # Moonlight discovery and streaming on private IPv4 networks only.
  # Never expose Sunshine's administrative port (47990).
  services.avahi.enable = lib.mkDefault true;
  services.avahi.publish = {
    enable = lib.mkDefault true;
    userServices = lib.mkDefault true;
    addresses = lib.mkDefault true;
  };
  networking.firewall = let
    networks = [ "10.0.0.0/8" "172.16.0.0/12" "192.168.0.0/16" ];
    ports = { tcp = "47984,47989,48010"; udp = "47998,47999,48000,48002,48010"; };
  in {
    extraInputRules = lib.mkIf config.networking.nftables.enable
      (lib.concatStringsSep "\n" (lib.mapAttrsToList (proto: values:
        "ip saddr { ${lib.concatStringsSep ", " networks} } ${proto} dport { ${values} } accept"
      ) ports));
    extraCommands = lib.mkIf (!config.networking.nftables.enable)
      (lib.concatMapStringsSep "\n" (network: lib.concatStringsSep "\n"
        (lib.mapAttrsToList (proto: values:
          "iptables -A nixos-fw -s ${network} -p ${proto} -m multiport --dports ${values} -j nixos-fw-accept"
        ) ports)) networks);
  };
  boot.kernelModules = [ "uinput" ];
  environment.etc."udev/rules.d/70-quickgaming-input.rules".text = ''
    KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess"
  '';
  system.build.quickintoshGamingStream = gamingStream;
  system.build.quickintoshSource = quickintoshRoot;
  system.build.quickintoshWindowFrames = quickintoshWindowFrames;
  system.build.quickintoshGlass = quickintoshWindowGlass;
  system.build.quickintoshGeometry = quickintoshGeometry;
  system.build.quickintoshFinderTheme = finderThemeLive;
  system.build.appleEmoji = appleEmojiFont;
  system.build.quickintoshGtk = tahoeGtk;
  system.build.quickintoshIcons = tahoeIcons;
  fonts.packages = [ appleEmojiFont sfFonts ];
  fonts.fontconfig.defaultFonts.emoji = lib.mkBefore [ "Apple Color Emoji" ];
  fonts.fontconfig.localConf = ''
    <match target="pattern"><test name="family" compare="eq"><string>Noto Color Emoji</string></test><edit name="family" mode="prepend" binding="strong"><string>Apple Color Emoji</string></edit></match>
  '';
  system.build.rosa-islandd = rosaIslandd;
  system.build.eqsh = eqshPackage;
  security.pam.services.eqsh-lock = { };
  system.build.riceShell = riceShell;
  security.pam.services.quickintosh-lock = { };
  security.pam.services.quickintosh-lock-fprint = { };

  # D-Bus activation is needed by the file manager's trash, metadata and removable-device backends.
  # These are filesystem capabilities; rice selection still owns all appearance/defaults.
  programs.fuse.enable = lib.mkDefault true;
  services.dbus.packages = [ pkgs.gvfs ];
  systemd.packages = [ pkgs.gvfs ];
  environment.sessionVariables.LD_LIBRARY_PATH = lib.makeLibraryPath [ pkgs.libdbusmenu ];
  systemd.user.services.pipewire.environment.LADSPA_PATH =
    lib.mkIf (wineAudio != null && config.services.pipewire.enable)
      (lib.mkDefault "${wineAudio}/lib/ladspa:/run/current-system/sw/lib/ladspa:%h/.nix-profile/lib/ladspa:%h/.ladspa:/usr/local/lib/ladspa:/usr/lib64/ladspa:/usr/lib/ladspa");
  systemd.user.services.quickintosh-startup-router = {
    description = "Keep legacy Quickintosh startup on the selected user router";
    wantedBy = [ "default.target" ];
    before = [ "graphical-session-pre.target" ];
    unitConfig.ConditionUser = riceUser;
    serviceConfig = {
      Type = "oneshot";
      ExecStart = "${pkgs.python3}/bin/python3 ${../tools/repair-startup-router.py}";
      RemainAfterExit = true;
    };
  };
  services.udisks2.enable = true;
  environment.systemPackages = [ controllerPhotos activityMonitor activityMonitorDesktop intelligence musicRecognition shelfJobRunner shelfMcp desktopProfile finder finderDesktop riceFileManager quickLookOpener quickLookDesktop calculatorLauncher calculatorDesktop quickGamingDesktop appStore quickintoshAnima wallpaperBenchmark
    pkgs.noctalia-shell
    noctaliaLegacyPackage
    quickintoshShellPackage
    quickintoshPackage
    eqshPackage
    caelestiaPackage
    caelestiaCli
    riceShell
    riceManager
  ];

  environment.etc."nixos-rice/shells.json".source = shellManifest;
  environment.etc."nixos-rice/rices.json".source = ./rice/catalog.json;

  # Merge safe defaults into an existing hand-edited Caelestia setup. User
  # values win, so Nexus remains the source of truth after the first rebuild.
  system.activationScripts.caelestia-config = {
    deps = [ "users" ];
    text = ''
      config_dir=${riceHome}/.config/caelestia
      mkdir -p "$config_dir"
      chown ${riceUser}:users "$config_dir"

      merge_config() {
        defaults="$1"
        destination="$2"
        temporary="$destination.tmp"
        if [ -f "$destination" ]; then
          ${pkgs.jq}/bin/jq -S -s '.[0] * .[1]' "$defaults" "$destination" > "$temporary"
        else
          ${pkgs.jq}/bin/jq -S . "$defaults" > "$temporary"
        fi
        if ! ${pkgs.diffutils}/bin/cmp -s "$temporary" "$destination"; then
          ${pkgs.coreutils}/bin/mv "$temporary" "$destination"
        else
          ${pkgs.coreutils}/bin/rm -f "$temporary"
        fi
        chown ${riceUser}:users "$destination"
        chmod 600 "$destination"
      }

      merge_config ${shellDefaults} "$config_dir/shell.json"
      merge_config ${cliDefaults} "$config_dir/cli.json"
    '';
  };
}
