{ lib, stdenv, pkg-config, hyprland, aquamarine, hyprcursor, hyprgraphics, hyprlang, hyprutils, pixman, libdrm, libglvnd, libinput, wayland, wayland-protocols, libxkbcommon, libxcb, libxcb-errors, xorg, glslang, cairo, tahoeGtk, adwaita-icon-theme }:
let
 modern = lib.versionAtLeast hyprland.version "0.57";
 compiler = if modern then hyprland.stdenv else stdenv;
in
compiler.mkDerivation {
 pname = "quickintosh-window-frames";
 version = "1.5.0";
 src = ./window-frame.cpp;
 nativeBuildInputs = [ pkg-config ];
 buildInputs = lib.optionals modern hyprland.buildInputs ++ [ hyprland.dev aquamarine hyprcursor hyprgraphics hyprlang hyprutils pixman libdrm libglvnd libinput wayland wayland-protocols libxkbcommon libxcb libxcb-errors xorg.xcbutilwm xorg.xcbutilrenderutil glslang cairo ];
 dontUnpack = true;
 dontConfigure = true;
 buildPhase = ''
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland) ${./window-frame.cpp} -o quickintosh-window-frames.so
   test -s ${adwaita-icon-theme}/share/icons/Adwaita/16x16/places/folder.png
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland pangocairo) \
     -DQI_FOLDER='"${adwaita-icon-theme}/share/icons/Adwaita/16x16/places/folder.png"' \
     -DQI_LIGHTS='"${tahoeGtk}/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets"' \
     ${./terminal.cpp} -o quickintosh-terminal.so $(pkg-config --libs pangocairo)
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland) ${./minimize.cpp} -o quickintosh-minimize.so
 '';
 installPhase = ''mkdir -p $out/lib;cp quickintosh-*.so $out/lib/'';
}
