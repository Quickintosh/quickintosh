# The Quickintosh shell: sources in src/, assembled by build.py.
# programs: every name used as @@name@@ in src/. links: symlinks into other packages.
{ pkgs, icons, notices, programs, gaming, links, version }:
pkgs.stdenvNoCC.mkDerivation {
  pname = "quickintosh-source";
  inherit version;
  src = ./.;
  nativeBuildInputs = [ pkgs.qt6.qtshadertools pkgs.librsvg ];
  dontWrapQtApps = true;
  dontBuild = true;
  dontFixup = true; # QML and assets only; helper shebangs are patched explicitly.
  values = builtins.toJSON {
    inherit programs gaming;
    gamingSource = ../modules/quickintosh/gaming;
    links = {
      "assets/icons_desktop" = icons;
      "share/icons/MacTahoe" = "../../assets/icons_desktop/MacTahoe";
      "share/icons/MacTahoe-dark" = "../../assets/icons_desktop/MacTahoe-dark";
      "share/icons/MacTahoe-light" = "../../assets/icons_desktop/MacTahoe-light";
      "tools/liquid-glass/test-shell/assets" = "../../../assets";
      "tools/liquid-glass/test-shell/components" = "../../../components";
    } // links;
  };
  passAsFile = [ "values" ];
  installPhase = ''
    # Not on PATH: patchShebangs would then pin the helpers' own python3.
    ${pkgs.python3}/bin/python3 build.py $out "$valuesPath"
    patchShebangs $out/tools $out/rosa/helpers
    cp -r ${../defaults} $out/quickintosh-defaults
    chmod u+w $out/quickintosh-defaults
    cp ${../profiles/current-desktop/profile.json} $out/quickintosh-defaults/appearance.json
    mkdir -p $out/THIRD_PARTY_LICENSES
    cp ${../upstream/quickintosh/THIRD_PARTY_LICENSES}/*.txt ${../THIRD_PARTY_LICENSES}/* $out/THIRD_PARTY_LICENSES/
    cp -r ${notices} $out/THIRD_PARTY_LICENSES/quickintosh
    cp ${../THIRD_PARTY.md} $out/THIRD_PARTY.md
    cp ${../upstream/SOURCES.json} $out/SOURCES.json
    ${pkgs.python3}/bin/python3 check_shaders.py $out qsb
  '';
}
