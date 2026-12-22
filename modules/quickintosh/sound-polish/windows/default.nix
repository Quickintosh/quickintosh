{ pkgs }:
let
  compile = target: bits: ''
    ${target.stdenv.cc}/bin/${target.stdenv.cc.targetPrefix}cc \
      -std=c11 -O2 -Wall -municode -static -L${target.windows.mcfgthreads}/lib \
      ${./worker.c} -I${./.} -o "$out/bin/worker${bits}.exe"
  '';
in pkgs.runCommandCC "quickintosh-vst2-bridge" {} ''
  mkdir -p "$out/bin" "$out/lib/ladspa"
  $CC -O2 -fPIC -shared -Wall -Werror -I${pkgs.ladspa-sdk}/include \
    ${./bridge.c} -o "$out/lib/ladspa/quickintosh-vst.so"
  ${compile pkgs.pkgsCross.mingw32 "32"}
  ${compile pkgs.pkgsCross.mingwW64 "64"}
''
