# storePkgs is the newer nixpkgs already locked for Hyprland: current Bazaar
# releases crash when built against the libraries in the desktop's own nixpkgs.
{ pkgs, storePkgs }:
let
  theme = import ../tahoe-theme.nix { inherit pkgs; };
  store = storePkgs.bazaar.overrideAttrs (old: {
    pname = "quickintosh-bazaar";
    version = "0.10.1";
    # Verified copy of the exact upstream source, available when GNOME rejects
    # archive requests with HTTP 406. Restore the NAR and verify its tree hash.
    src = storePkgs.fetchurl {
      name = "source";
      url = "https://quickintosh.cachix.org/nar/380c332a-7918-411e-b98d-2bc8a59c6001.nar.zst";
      hash = "sha256-Pt3fhGyvshGnPNLPYNk/btYTz6D4sftJpCJuwFcbkbs=";
      recursiveHash = true;
      downloadToTemp = true;
      postFetch = ''
        ${storePkgs.zstd}/bin/zstd -dc "$downloadedFile" |
          ${storePkgs.nix}/bin/nix-store --restore "$out"
      '';
    };
    postPatch = (old.postPatch or "") + ''
      ${pkgs.python3}/bin/python3 ${./brand.py} .
      ${pkgs.python3}/bin/python3 ${./tahoe}/adapt.py .
      cp ${../finder/focus-input.c} src/qi-focus.inc
      substituteInPlace src/bz-window.blp src/bz-full-view.blp \
        --replace-fail "@QI_ART@" "${./tahoe/icons}"
      substituteInPlace src/qi-catalog.inc \
        --replace-fail "@QI_ART@" "${./tahoe/icons}" \
        --replace-fail "@QI_PYTHON@" "${pkgs.python3}/bin/python3" \
        --replace-fail "@QI_MINIMIZE@" "${./tahoe/minimize.py}" \
        --replace-fail "@QI_HERO@" "${../../../shell/src/assets/wallpapers/daniel-leone.jpg}" \
        --replace-fail "@QI_STYLE@" "${./app-store.css}" \
        --replace-fail "@QI_THEME@" "${theme}/share/themes"
    '';
    # Replaced below by an entry that also prepares Flathub.
    postInstall = (old.postInstall or "") + ''
      rm $out/share/applications/io.github.kolunmi.Bazaar.desktop
      install -Dm644 ${../../../shell/src/assets/icons/app-store.png} \
        $out/share/icons/hicolor/512x512/apps/app-store.png
    '';
    # Interface languages on distributions without Nix locale data.
    preFixup = ''
      gappsWrapperArgs+=(--set-default LOCALE_ARCHIVE ${pkgs.glibcLocales}/lib/locale/locale-archive)
    '' + old.preFixup;
  });
  launcher = pkgs.writeShellScriptBin "quickintosh-app-store" ''
    exec ${pkgs.python3}/bin/python3 -I ${./launch.py} ${storePkgs.flatpak}/bin/flatpak \
      ${./flathub.flatpakrepo} ${store}/bin/bazaar-daemon "$@"
  '';
  desktop = pkgs.makeDesktopItem {
    # Matches the application ID, for window grouping and notifications.
    name = "io.github.kolunmi.Bazaar";
    desktopName = "App Store";
    genericName = "Software";
    comment = "Find, install and update apps from Flathub";
    exec = "${launcher}/bin/quickintosh-app-store %U";
    icon = "app-store";
    categories = [ "System" "PackageManager" ];
    keywords = [ "apps" "software" "install" "flatpak" "flathub" "bazaar" "loja" "aplicativos" "tienda" "aplicaciones" ];
    mimeTypes = [ "x-scheme-handler/appstream" "x-scheme-handler/flatpak" "x-scheme-handler/flatpak+https"
      "application/vnd.flatpak" "application/vnd.flatpak.ref" ];
    startupWMClass = "io.github.kolunmi.Bazaar";
  };
in pkgs.symlinkJoin {
  name = "quickintosh-app-store";
  paths = [ launcher desktop store ];
  passthru = { inherit store; };
}
