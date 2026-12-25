{ lib, stdenv, fetchFromGitHub, pkg-config, wayland-scanner, lua5_5, hyprland, wayland, aquamarine, hyprcursor, hyprgraphics, hyprlang, hyprutils, pixman, libdrm, libglvnd, libinput, wayland-protocols, libxkbcommon, libxcb, libxcb-errors, xorg, glslang, cairo }:
let
 modern = lib.versions.majorMinor hyprland.version == "0.57";
 compiler = if modern then hyprland.stdenv else stdenv;
in
compiler.mkDerivation {
 pname = "hyprglass";version = if modern then "1.1.0" else "0.11.0";
 src = if modern then fetchFromGitHub { owner="hyprnux";repo="hyprglass";rev="85b8a8ed8431d7b6f1ef8dad8ae0470d8ea7f291";hash="sha256-Jq47p3kJ3N/qw8E83lIewjg9hp7oJw9iIYzMT+YPXic="; } else fetchFromGitHub { owner="hyprnux";repo="hyprglass";rev="7fc328064c63d9fbaaac8d8204eadf85dcdeae19";hash="sha256-SOdn2s/oxf5v2VYHVmQvfvRIyyV9kFNvEBpQXkLCb+s="; };
 patches = if modern then [ ./hyprglass-057-workspace.patch ./hyprglass-window-animation.patch ./hyprglass-close-snapshot.patch ./hyprglass-layer-map.patch ./hyprglass-dock-live-frame.patch ./hyprglass-background-order.patch ./hyprglass-background-changes.patch ./hyprglass-dock-contour.patch ./hyprglass-edge-padding.patch ./hyprglass-workspace-warmup.patch ./hyprglass-workspace-sampling.patch ./hyprglass-dock-plate-region.patch ./hyprglass-private-layer-capture.patch ./hyprglass-status-menu-shape.patch ./hyprglass-settled-frame.patch ./hyprglass-terminal.patch ./hyprglass-blur-scratch.patch ./hyprglass-texture-limit.patch ./hyprglass-layer-startup.patch ./hyprglass-opaque-title.patch ./hyprglass-switch-frame.patch ] else [ ./hyprglass-skip-dirty.patch ./hyprglass-workspace-viewport.patch ./hyprglass-workspace-move-alpha.patch ];
 postPatch = ''
  ${lib.optionalString modern ''
    shader=$(grep -rlF 'if (cornerSdf > 0.0) discard;' .)
    test -f "$shader"
    sed -i -f ${./window-edge-aa.sed} "$shader"
    grep -q 'float edgeHalfPx' "$shader"
    grep -q 'vec4 d = cornerSdf' "$shader"
  ''}
  ${lib.optionalString modern "cp ${./window-glass-animation.hpp} src/WindowGlassAnimation.hpp"}
  ${lib.optionalString modern "cp ${./blur-scratch.hpp} src/BlurScratch.hpp"}
  ${lib.optionalString modern "sed -i 's/-std=c++23/-std=c++26/' Makefile"}
  ${lib.optionalString (!modern) "substituteInPlace src/PluginConfig.cpp --replace-fail 'ConfigKeys::ENABLED, Config::INTEGER{1}' 'ConfigKeys::ENABLED, Config::INTEGER{0}'"}
  ${lib.optionalString modern "substituteInPlace src/PluginConfig.cpp --replace-fail 'ConfigKeys::ENABLED, true' 'ConfigKeys::ENABLED, false'"}
 '';
 nativeBuildInputs = [ pkg-config wayland-scanner ];
 buildInputs = lib.optionals modern hyprland.buildInputs ++ [ hyprland.dev lua5_5 wayland aquamarine hyprcursor hyprgraphics hyprlang hyprutils pixman libdrm libglvnd libinput wayland-protocols libxkbcommon libxcb libxcb-errors xorg.xcbutilwm xorg.xcbutilrenderutil glslang cairo ];
 makeFlags = [ "CXX=${compiler.cc.targetPrefix}c++" "HYPRGLASS_VERSION=${if modern then "1.1.0" else "0.11.0"}" ];
 NIX_CFLAGS_COMPILE = "-I${lua5_5}/include -I${hyprland.dev}/include/hyprland/protocols";
 enableParallelBuilding = true;
 installPhase = ''install -Dm755 hyprglass.so $out/lib/hyprglass.so;install -Dm644 LICENSE $out/share/licenses/hyprglass/LICENSE'';
}
