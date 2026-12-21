#!/usr/bin/env bash
# Build a tiny local PE and verify the regular saved QuickGaming launch flow.
# Requires Wine, mingw-w64, Xvfb and a Python environment with the catalog deps.
set -euo pipefail
if [[ ${1:-} != --private ]]; then
    here=$(realpath "$(dirname "$0")/..")
    home=$(mktemp -d /tmp/quickgaming-wine-XXXXXXXX)
    trap 'rm -rf -- "$home"' EXIT
    mkdir -m700 "$home/run"
    env -i HOME="$home" USER=test LANG=C.UTF-8 PATH="$PATH" XDG_RUNTIME_DIR="$home/run" \
        XDG_DATA_DIRS="$home/shared" DBUS_SYSTEM_BUS_ADDRESS="unix:path=$home/no-system" \
        QUICKINTOSH_ISOLATED=1 dbus-run-session -- bash "$0" --private "$here" "${1:-python3}"
    exit
fi
[[ $HOME = /tmp/quickgaming-wine-* && $XDG_RUNTIME_DIR = "$HOME/run" && $QUICKINTOSH_ISOLATED = 1 ]]
[[ -z ${DISPLAY:-} && -z ${WAYLAND_DISPLAY:-} && -z ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]
cd "$HOME"
ulimit -c 0
cat >check.c <<'C'
#include <windows.h>
void WINAPI entry(void) {
    const char *cmd=GetCommandLineA();
    const char *expected="--sample \"one two\"";
    int found=0;
    for (;*cmd;cmd++) {
        unsigned int i=0;
        while (expected[i] && cmd[i]==expected[i])i++;
        if (!expected[i])found=1;
    }
    if (!found)ExitProcess(41);
    HWND win=CreateWindowExW(0,L"STATIC",L"Private test",WS_VISIBLE|WS_POPUP,0,0,320,200,NULL,NULL,NULL,NULL);
    if (!win)ExitProcess(42);
    ShowWindow(win,SW_SHOW);
    UpdateWindow(win);
    HANDLE file=CreateFileA("verified.txt",GENERIC_WRITE,0,NULL,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);
    if (file==INVALID_HANDLE_VALUE)ExitProcess(43);
    DWORD sent;
    WriteFile(file,"QuickGaming",11,&sent,NULL);
    CloseHandle(file);
    DestroyWindow(win);
    ExitProcess(0);
}
C
# i386 also runs on distributions shipping a 32-bit-only Wine.
printf '%s\n' 'LIBRARY kernel32.dll' EXPORTS 'GetCommandLineA@0' 'ExitProcess@4' 'CreateFileA@28' 'WriteFile@20' 'CloseHandle@4' >kernel32.def
printf '%s\n' 'LIBRARY user32.dll' EXPORTS 'CreateWindowExW@48' 'ShowWindow@8' 'UpdateWindow@4' 'DestroyWindow@4' >user32.def
for module in kernel32 user32;do
    x86_64-w64-mingw32-dlltool -m i386 --as-flags=--32 -k -d "$module.def" -l "lib$module.a"
done
x86_64-w64-mingw32-gcc -m32 -Os -ffreestanding -fno-stack-protector -c check.c
x86_64-w64-mingw32-ld -mi386pe --subsystem windows -e '_entry@0' -o "Windows Game.exe" check.o libkernel32.a libuser32.a
chmod 600 "Windows Game.exe"
Xvfb -displayfd 3 -nolisten tcp -screen 0 1024x768x24 3>"$HOME/display" >server.log 2>&1 &
display_pid=$!
cleanup() {
    if [[ -n ${WINEPREFIX:-} && $WINEPREFIX = "$HOME/"* ]]; then timeout 30 wineserver -w || true; fi
    kill "$display_pid" 2>/dev/null || true
    wait "$display_pid" 2>/dev/null || true
}
trap cleanup EXIT
for i in {1..100}; do [[ -s display ]] && break;sleep .1;done
[[ $(cat display) =~ ^[0-9]+$ ]]
export DISPLAY=":$(cat display)" LIBGL_ALWAYS_SOFTWARE=1 WINEDLLOVERRIDES="mscoree,mshtml=" WINEDEBUG=-all
export PYTHONPATH="$2/modules/quickintosh/dock:$2/modules/quickintosh/gaming/library"
export WINEPREFIX="$HOME/prefix"
"$3" - "$2" <<'PY'
import sys,os,json,subprocess
from pathlib import Path
sys.path[:0]=[str(Path(sys.argv[1])/"modules/quickintosh"/module) for module in ("dock","gaming/library")]
import games
home=Path.home()
data={"name":"Windows test","arguments":"--sample\none two","executable":str(home/"Windows Game.exe"),
      "launch":{"runtime":"wine","prefix":str(home/"prefix")}}
uid=games.run("save","",data)["uid"]
children=[]
games.run("launch",uid,started=children.append)
code=children[0].wait(180)
assert code==0,code
assert (home/"verified.txt").read_text()=="QuickGaming"
assert (home/"prefix/drive_c").is_dir() and not (home/".wine").exists()
print("PASS Wine PE window, prefix, cwd and literal arguments")
PY
