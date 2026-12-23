{ pkgs }:
let
  platform = if pkgs.stdenv.hostPlatform.isAarch64 then "arm64" else "amd64";
  hashes = {
    amd64 = "d60cdba019bce451bcc3a15478cc5b9cb11270b049f5b56ea39a80b517f8b117";
    arm64 = "963d0384aaa7c798778479c45673f9051a4039dd891aef8f8978d2a1a628b74f";
  };
in pkgs.stdenv.mkDerivation {
  pname = "quickintosh-tunnel-client";
  version = "0.0.16";
  src = pkgs.fetchurl {
    url = "https://github.com/openai/tunnel-client/releases/download/v0.0.16/tunnel-client-v0.0.16-linux-${platform}.zip";
    sha256 = hashes.${platform};
  };
  sourceRoot = ".";
  nativeBuildInputs = [ pkgs.unzip pkgs.autoPatchelfHook ];
  buildInputs = [ pkgs.stdenv.cc.cc.lib pkgs.openssl pkgs.zlib ];
  dontBuild = true;
  installPhase = "mkdir -p $out/bin; install -m755 $(find . -type f -name tunnel-client | head -1) $out/bin/tunnel-client";
  meta.platforms = [ "x86_64-linux" "aarch64-linux" ];
}
