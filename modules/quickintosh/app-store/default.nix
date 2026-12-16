# storePkgs is the newer nixpkgs already locked for Hyprland: current Bazaar
# releases crash when built against the libraries in the desktop's own nixpkgs.
{ pkgs, storePkgs, icons }:
let
  store = storePkgs.bazaar.overrideAttrs (old: {
    pname = "quickintosh-bazaar";
    version = "0.10.1";
    src = storePkgs.fetchFromGitLab {
      domain = "gitlab.gnome.org";
      owner = "World";
      repo = "bazaar";
      tag = "v0.10.1";
      hash = "sha256-Pt3fhGyvshGnPNLPYNk/btYTz6D4sftJpCJuwFcbkbs=";
    };
    postPatch = (old.postPatch or "") + ''
      ${pkgs.python3}/bin/python3 ${./brand.py} .
    '';
    # Replaced below by an entry that also prepares Flathub.
    postInstall = (old.postInstall or "") + ''
      rm $out/share/applications/io.github.kolunmi.Bazaar.desktop
      install -Dm644 "${icons}/macOS Tahoe 26/icons/Light/App Store.png" \
        $out/share/icons/hicolor/256x256/apps/app-store.png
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
