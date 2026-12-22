#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src=modules/quickintosh/sound-polish/windows
tmp=$(mktemp -d)
export WINEPREFIX="$tmp/prefix" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
unset DISPLAY WAYLAND_DISPLAY
Xvfb -displayfd 3 -nolisten tcp 3>"$tmp/display" &
xpid=$!
trap 'wineserver -k || true; kill $xpid; rm -rf "$tmp"' EXIT
for i in {1..100};do [[ -s "$tmp/display" ]] && break; sleep .05;done
export DISPLAY=:$(cat "$tmp/display")
wineboot -i </dev/null
wineserver -p60 || true
for arch in i686 x86_64; do
    cc=$arch-w64-mingw32-gcc
    flags=(-static)
    for lib in /nix/store/*-mcfgthread-"$arch"-w64-mingw32-*/lib/libmcfgthread.a; do
        if [[ -f "$lib" ]]; then flags+=("-L${lib%/*}"); break; fi
    done
    "$cc" "${flags[@]}" -std=c11 -O2 -Wall -municode "$src/worker.c" -o "$tmp/worker.exe"
    "$cc" "${flags[@]}" -std=c11 -O2 -I"$src" -shared tests/fixtures/soundfx-gain.c -o "$tmp/gain.dll"
    python3 - "$tmp" <<'PY'
import array,subprocess,sys
base=sys.argv[1]
dll="Z:"+base.replace("/","\\")+"\\gain.dll"
signal=array.array("f",[.75,-.5,-.25,.125]*256)
cmd=["wine",base+"/worker.exe",dll,"48000","256","0.5"]
result=subprocess.run(cmd,input=signal.tobytes(),capture_output=True,timeout=45)
assert result.returncode==0,(result.returncode,result.stderr[-500:],result.stdout[:250])
assert array.array("f",result.stdout)==array.array("f",[s*.5 for s in signal])
bad=subprocess.run(cmd,input=b"123",capture_output=True,timeout=15)
assert bad.returncode==6
PY
    if [[ -n ${QI_TEST_BRIDGE:-} ]]; then
        bits=32
        [[ $arch == x86_64 ]] && bits=64
        cp "$tmp/worker.exe" "$tmp/worker$bits.exe"
        cc -O2 -fPIC -shared -Wall -Werror "$src/bridge.c" -o "$tmp/quickintosh-vst.so"
        QI_TEST_VST="$tmp" LADSPA_PATH="$tmp" bash tests/soundfx-private.sh
    fi
    echo "PASS $arch VST2 stereo gain and truncated block rejection"
done
