# Icons, the text font and the script that applies the look to other applications.
{ pkgs, iconThemes, fonts, tahoeGtk, quickLookPython, finderNautilus, ... }:
rec {
  tahoeDesignIcons = pkgs.fetchzip {
    extension = "tar.gz";
    url = "https://codeload.github.com/MiaowCham/macOS_Tahoe_Themes_for_MDF/tar.gz/48c6a0aaaca1c6023790815842f1c0e3ddb779dc";
    sha256 = "1a8qnvcad35jn1y04p6c8cmwb7ma1gwrhx3kgyzcvm15c6yd2wkb";
  };
  tahoeLinuxIcons = pkgs.fetchzip {
    extension = "tar.gz";
    url = "https://codeload.github.com/Scrimas/MacOS-Like/tar.gz/838dfd392b24d2e5886b6618bee63f84328baa52";
    sha256 = "1k78lciq9p6zf5ybf308cjxm71vvwirysqac8wdz92ms76kb20h8";
  };
  tahoeIconBank = pkgs.runCommand "quickintosh-native-icon-bank" {} ''
    mkdir -p $out/layered-icons
    ${pkgs.python3}/bin/python3 ${../quickintosh/layered-icons/bank.py} $out ${tahoeDesignIcons} ${tahoeLinuxIcons} ${pkgs.librsvg}/bin/rsvg-convert ${../quickintosh/layered-icons/artwork/discord-canary.png}
  '';
  tahoeIcons = pkgs.runCommand "quickintosh-tahoe-icons" {} ''
    mkdir -p $out/share/icons
    for theme in ${iconThemes}/MacTahoe*; do
      ln -s "$theme" "$out/share/icons/$(basename "$theme")"
    done
  '';
  desktopProfileSource = pkgs.runCommand "quickintosh-desktop-profile-source" {} ''
    mkdir -p $out/quicklook
    cp ${../quickintosh/desktop-profile.py} $out/desktop-profile.py
    cp ${../quickintosh/wallpaper_theme.py} $out/wallpaper_theme.py
    cp ${../quickintosh/font_preferences.py} $out/font_preferences.py
    cp ${../quickintosh/finder-glass.css} $out/finder-glass.css
    cp ${../quickintosh/app-store/app-store.css} $out/app-store.css
    cp ${../../shell/src/quicklook/mime_types.py} $out/quicklook/mime_types.py
  '';
  desktopProfile = pkgs.writeShellApplication {
    name = "quickintosh-desktop-profile";
    runtimeInputs = [ quickLookPython pkgs.glib pkgs.gsettings-desktop-schemas ];
    text = ''
      export GIO_EXTRA_MODULES="${pkgs.dconf.lib}/lib/gio/modules''${GIO_EXTRA_MODULES:+:$GIO_EXTRA_MODULES}"
      export XDG_DATA_DIRS="${finderNautilus}/share/gsettings-schemas/${finderNautilus.name}:${pkgs.nemo}/share/gsettings-schemas/${pkgs.nemo.name}:${pkgs.gsettings-desktop-schemas}/share/gsettings-schemas/${pkgs.gsettings-desktop-schemas.name}:''${XDG_DATA_DIRS:-/run/current-system/sw/share}"
      action="''${1:-enter}"
      shift || true
      export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
      exec python3 ${desktopProfileSource}/desktop-profile.py "$action" ${tahoeGtk} ${tahoeIcons} "$@"
    '';
  };
  sfFonts = pkgs.runCommand "quickintosh-sf-fonts" {} ''
    mkdir -p $out/share/fonts/opentype
    for family in SFM SFPD SFPT SFPR; do
      ln -s ${fonts}/$family $out/share/fonts/opentype/$family
    done
  '';
}
