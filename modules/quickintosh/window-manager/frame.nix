{ lib, stdenv, pkg-config, hyprland, aquamarine, hyprcursor, hyprgraphics, hyprlang, hyprutils, pixman, libdrm, libglvnd, libinput, wayland, wayland-protocols, libxkbcommon, libxcb, libxcb-errors, xorg, glslang, cairo, tahoeGtk, tahoeIconBank, python3, adwaita-icon-theme }:
let
 modern = lib.versionAtLeast hyprland.version "0.57";
 compiler = if modern then hyprland.stdenv else stdenv;
in
compiler.mkDerivation {
 pname = "quickintosh-window-frames";
 version = "1.5.1";
 src = ./window-frame.cpp;
 nativeBuildInputs = [ pkg-config ];
 buildInputs = lib.optionals modern hyprland.buildInputs ++ [ hyprland.dev aquamarine hyprcursor hyprgraphics hyprlang hyprutils pixman libdrm libglvnd libinput wayland wayland-protocols libxkbcommon libxcb libxcb-errors xorg.xcbutilwm xorg.xcbutilrenderutil glslang cairo ];
 dontUnpack = true;
 dontConfigure = true;
 buildPhase = ''
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland) ${./window-frame.cpp} -o quickintosh-window-frames.so
   mkdir -p "$out/share"
   ${python3}/bin/python - "${tahoeIconBank}/layered-icons/bank.json" > "$out/share/icons.tsv" <<'PYTHON'
import json, sys
bank = json.load(open(sys.argv[1]))
for key, light in bank["light"].items():
    print(key, light, bank["dark"].get(key, light), sep="\t")
PYTHON
   test -s ${adwaita-icon-theme}/share/icons/Adwaita/16x16/places/folder.png
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland pangocairo) \
     -DQI_ICON_MAP="\"$out/share/icons.tsv\"" \
     -DQI_GENERIC='"${tahoeIconBank}/layered-icons/design/light/Launch Pad.png"' \
     -DQI_FOLDER='"${adwaita-icon-theme}/share/icons/Adwaita/16x16/places/folder.png"' \
     -DQI_LIGHTS='"${tahoeGtk}/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets"' \
     ${./terminal.cpp} -o quickintosh-terminal.so $(pkg-config --libs pangocairo)
   $CXX -std=c++26 -shared -fPIC -O2 $(pkg-config --cflags hyprland) ${./minimize.cpp} -o quickintosh-minimize.so
 '';
 installPhase = ''mkdir -p $out/lib;cp quickintosh-*.so $out/lib/'';
}
