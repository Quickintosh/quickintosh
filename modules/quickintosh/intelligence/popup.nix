{ pkgs }:
pkgs.stdenv.mkDerivation {
  pname = "quickintosh-inteligence-popup";
  version = "1.0";
  src = ../../../shell/src/intelligence/popup;
  nativeBuildInputs = [ pkgs.cmake ];
  buildInputs = [ pkgs.qt6.qtbase pkgs.kdePackages.layer-shell-qt ];
  dontWrapQtApps = true;
}
