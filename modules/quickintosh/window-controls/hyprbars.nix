{ lib, stdenv, fetchFromGitHub, pkg-config, python3, hyprland, aquamarine, hyprcursor, hyprgraphics, hyprlang, hyprutils, pixman, libdrm, libglvnd, libinput, wayland, wayland-protocols, libxkbcommon, libxcb, libxcb-errors, xorg, glslang, cairo, tahoeTheme }:
hyprland.stdenv.mkDerivation {
 pname="quickintosh-tahoe-controls";version="0.57.2";
 src=fetchFromGitHub {owner="hyprwm";repo="hyprland-plugins";rev="2e03a09a92ba8b0adcd2840a69d84ffc2174b886";sha256="0cwqs13irrlbp1qw6ps5pylms56xzlzis9kizy5sqph1c43afigj";};
 nativeBuildInputs=[pkg-config python3];
 buildInputs=hyprland.buildInputs ++ [hyprland.dev aquamarine hyprcursor hyprgraphics hyprlang hyprutils pixman libdrm libglvnd libinput wayland wayland-protocols libxkbcommon libxcb libxcb-errors xorg.xcbutilwm xorg.xcbutilrenderutil glslang cairo];
 postPatch=''
  python3 ${./patch-hyprbars.py} hyprbars ${tahoeTheme}/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets ${./tahoe-buttons.hpp}
  substituteInPlace hyprbars/Makefile --replace-fail '-std=c++2b' '-std=c++26'
 '';
 NIX_CFLAGS_COMPILE="-I${hyprland.dev}/include/hyprland/protocols";
 buildPhase=''make -C hyprbars CXX=$CXX LIBS="$(pkg-config --libs cairo)"'';
 installPhase=''mkdir -p $out/lib;cp hyprbars/hyprbars.so $out/lib/'';
 meta.license=lib.licenses.bsd3;
}
