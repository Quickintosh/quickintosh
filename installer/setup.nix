# The small first download of the installer: the engine, the settings window and what runs them.
# It reuses the bundle's own Quickshell and Python, so CI caches it with the bundle and users never compile it.
{ desktop, inputs }:
let
  pkgs = desktop.pkgs;
  system = pkgs.stdenv.hostPlatform.system;
  # Same expression as quickintoshQs in modules/packages/default.nix: one store path for both.
  quickshell = (inputs.caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; }).withModules
    [ pkgs.qt6.qtimageformats inputs.caelestia-shell.inputs.m3shapes.packages.${system}.default ];
  fonts = pkgs.makeFontsConf { fontDirectories = [ pkgs.inter ]; };
in pkgs.runCommand "quickintosh-installer-setup" {} ''
  mkdir -p $out/bin $out/arch
  ln -s ${pkgs.python3}/bin/python3 $out/bin/python3
  ln -s ${quickshell}/bin/qs $out/bin/qs
  # Source copies are read-only; the window's Strings.js is generated into its folder.
  cp -r --no-preserve=mode ${./engine} $out/engine
  cp -r --no-preserve=mode ${./wizard} $out/wizard
  ${pkgs.python3}/bin/python3 ${./engine/i18n.py} > $out/wizard/Strings.js
  cp ${../arch}/*.py ${../arch}/session.nix $out/arch/
  cp ${fonts} $out/fonts.conf
''
