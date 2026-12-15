{ lib, stdenv, pkg-config, hyprland, aquamarine, hyprcursor, hyprgraphics, hyprlang, hyprutils, pixman, libdrm, libglvnd, libinput, wayland, wayland-protocols, libxkbcommon, libxcb, libxcb-errors, xorg, glslang, cairo }:
let
 modern = lib.versionAtLeast hyprland.version "0.57";
 compiler = if modern then hyprland.stdenv else stdenv;
in
compiler.mkDerivation {
 pname = "quickintosh-window-frames";
 version = "1.3.0";
 src = ./window-frame.cpp;
 nativeBuildInputs = [ pkg-config ];
 buildInputs = lib.optionals modern hyprland.buildInputs ++ [ hyprland.dev aquamarine hyprcursor hyprgraphics hyprlang hyprutils pixman libdrm libglvnd libinput wayland wayland-protocols libxkbcommon libxcb libxcb-errors xorg.xcbutilwm xorg.xcbutilrenderutil glslang cairo ];
 dontUnpack = true;
 dontConfigure = true;
 buildPhase = ''
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland) ${./window-frame.cpp} -o quickintosh-window-frames.so
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland) ${./minimize.cpp} -o quickintosh-minimize.so
 '';
 installPhase = ''mkdir -p $out/lib;cp quickintosh-*.so $out/lib/'';
}
