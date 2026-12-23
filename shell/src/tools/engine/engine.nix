{ pkgs ? import (builtins.fetchTarball {
    url = "https://github.com/NixOS/nixpkgs/archive/f4a03c008967841f2a0b3cb7c436fc6fc31671f6.tar.gz";
    sha256 = "sha256-ziZn2PvCJE5JEEpqTdxXwJpPB+L3YqoCpTAMCzyaP3U=";
  }) { system = "x86_64-linux"; },
  # A compiled engine already in the store. Without one, the ready-made release
  # is used: it looks the same but copies every frame.
  engine ? null }:
let
  pin = builtins.fromJSON (builtins.readFile ./wallpaper-engine/pin.json);
  inherit (pin) version;
  core = if builtins.isString engine then builtins.storePath engine else engine;
  steamHost = ''
    mkdir -p $out/{bin,steam}
    tar xf ${steam} -C $out/steam --strip-components=1
    makeWrapper ${pkgs.nodejs}/bin/node "$out/bin/steam-host" \
      --set QI_STEAMWORKS "$out/steam" --prefix LD_LIBRARY_PATH : "$out/steam/dist/linux64:${pkgs.lib.makeLibraryPath libs}"
    ln -s ${pkgs.bubblewrap}/bin/bwrap "$out/bin/bwrap"
  '';
  steam = pkgs.fetchurl {
    url = "https://raw.githubusercontent.com/WallpaperEngineLover/we_manager/dc17ad38bf2c875f37fa072aaf281efaeb484c1e/patches/steamworks-vote/steamworks.js-0.4.0.tgz";
    hash = "sha256-WFawETUtdkAsE6eYwH4ufkijacyyrQh5JY6EMwfiT3w=";
  };
  libs = with pkgs; [ stdenv.cc.cc.lib libglvnd libX11 libXau libXcomposite libXcursor
    libXdamage libXdmcp libXext libXfixes libXi libXinerama libXrandr libXrender libXtst
    libXxf86vm at-spi2-core avahi util-linux cairo libcap cups dbus libdrm libffi libgbm mesa
    gdk-pixbuf glib nspr nss harfbuzz pango pcre2 pixman libselinux systemd vulkan-loader wayland
    libxcb libxkbcommon zlib alsa-lib libpulseaudio fontconfig freetype expat libxcrypt ];
in if core != null then pkgs.runCommand "quickintosh-wallpaper-engine-${version}" {
  nativeBuildInputs = [ pkgs.makeWrapper ];
} (steamHost + ''
  ln -s ${core}/bin/linux-wallpaperengine "$out/bin/linux-wallpaperengine"
  mkdir "$out/share"
  touch "$out/share/quickintosh-frame-demand"
'') else pkgs.stdenvNoCC.mkDerivation {
  pname = "quickintosh-wallpaper-engine";
  inherit version;
  src = pkgs.fetchurl {
    url = "https://github.com/WallpaperEngineLover/linux-wallpaperengine-kde/releases/download/v${version}/linux-wallpaperengine-generic-portable-x86_64.tar.gz";
    hash = pin.readyMade;
  };
  nativeBuildInputs = [ pkgs.makeWrapper pkgs.patchelf ];
  dontStrip = true;
  dontPatchELF = true;
  installPhase = ''
    mkdir -p $out/{libexec,bin}
    cp -a . $out/libexec/
    cd $out/libexec
    rm -f lwe-editor* chrome-sandbox
    patchelf --set-interpreter ${pkgs.stdenv.cc.bintools.dynamicLinker} linux-wallpaperengine.bin linux-wallpaperengine-web-helper
    fallback=$(printf ':%s' "$out"/libexec/lib/fallback/*/)
    makeWrapper "$out/libexec/linux-wallpaperengine.bin" "$out/bin/linux-wallpaperengine" \
      --prefix LD_LIBRARY_PATH : "$out/libexec:$out/libexec/lib:${pkgs.lib.makeLibraryPath libs}$fallback"
  '' + steamHost;
}
