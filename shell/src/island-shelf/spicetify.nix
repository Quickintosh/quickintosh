{ pkgs }:
# nixpkgs' 2.44 API extractor predates Spotify 1.2.95's V8 snapshots.
# Keep the upstream executable and helper assets from the same verified release.
if pkgs.stdenv.hostPlatform.system != "x86_64-linux" then pkgs.spicetify-cli else
pkgs.runCommand "quickintosh-spicetify-2.46.7" {
  src = pkgs.fetchurl {
    url = "https://github.com/spicetify/cli/releases/download/v2.46.7/spicetify-2.46.7-linux-amd64.tar.gz";
    hash = "sha256-vnO4yCxEXw1UJe9gRNXUYzD7ejQT2BAxIlxxu6Vbs+I=";
  };
} ''
  mkdir -p $out/share/spicetify $out/bin
  tar xzf $src -C $out/share/spicetify
  chmod +x $out/share/spicetify/spicetify
  ln -s ../share/spicetify/spicetify $out/bin/spicetify
''
