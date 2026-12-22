#!/usr/bin/env bash
set -euo pipefail
if [[ ${1:-} != --private ]]; then
  bundle=$(realpath "$1")
  out=$(realpath -m "$2")
  mkdir -p -m700 "$out"
  home=$(mktemp -d)
  trap 'rm -rf "$home"' EXIT
  mkdir -m700 "$home/run"
  env -i HOME="$home" XDG_RUNTIME_DIR="$home/run" PATH="$bundle/runtime/bin:$PATH" USER=test LANG=C.UTF-8 DBUS_SYSTEM_BUS_ADDRESS=unix:path="$home/no-system" WLR_BACKENDS=headless WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland dbus-run-session -- bash "$0" --private "$bundle" "$out" "${@:3}"
  exit
fi
shift
bundle=$1 out=$2
shift 2
tests=$(realpath "$(dirname "$0")")
cd "$HOME"
printf 'output * mode 1100x820\ndefault_border none\nfor_window [app_id="org.quickintosh.Settings"] floating enable\n' > sway.conf
sway -c "$HOME/sway.conf" > "$out/sway.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
export WAYLAND_DISPLAY=wayland-1
for i in {1..60}; do [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] && break; sleep .1; done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
source <(grep -E "^export (QML_IMPORT_PATH|QT_PLUGIN_PATH)=" "$bundle/runtime/bin/quickintosh")
export PULSE_SERVER=unix:$HOME/none NO_COLOR=1
if [[ ${1:-} == probe3 ]]; then
  mkdir "$HOME/mock"
  export PATH="$HOME/mock:$PATH"
  printf 'balanced\n' > "$HOME/profile"
  cat > "$HOME/mock/powerprofilesctl" <<'MOCK'
#!/bin/sh
case "$1" in
  get) cat "$HOME/profile";;
  set)
    if test -f "$HOME/refuse"; then exit 1; fi
    if ! test -f "$HOME/ignore"; then echo "$2" > "$HOME/profile"; fi;;
  *) exit 1;;
esac
MOCK
  chmod 700 "$HOME/mock/powerprofilesctl"
fi
app=(qs -p "$bundle/shell/settings.qml")
if [[ ${1:-} == probe* ]]; then
  mkdir qa
  for entry in "$bundle/shell/"*; do
    [[ ${entry##*/} == settings.qml ]] || ln -s "$entry" qa/
  done
  sed -e "/^import QtQuick$/a import QtTest" -e "/^ id:window$/a TestCase { id:pointer; name:'PrivateNavigation'; when:false }" -e "/^ IpcHandler{/r $tests/settings-probe.qml.inc" "$bundle/shell/settings.qml" >qa/settings.qml
  app=(qs -p "$HOME/qa/settings.qml")
fi
"${app[@]}" >"$out/log" 2>&1 &
app_pid=$!
call() { "${app[@]}" ipc call settingsWindow "$@"; }
for i in {1..60}; do if call state 2>/dev/null | grep -q '"general"'; then break; fi; sleep .15; done
call state > "$out/initial.json"
if [[ ${1:-} == probe* ]]; then
  python3 "$tests/settings-$1.py" "$out" "${app[@]}" >"$out/results" 2>&1
  kill "$app_pid"
  exit
fi
if [[ $# == 0 ]]; then
  mapfile -t pages < <(python3 -c 'import json,sys; print(*json.load(open(sys.argv[1]))["pages"],"glass",sep="\n")' "$out/initial.json")
  set -- "${pages[@]}"
fi
: > "$out/states"
for page; do
  call navigate "$page"
  sleep .65
  call state >> "$out/states"
  grim "$out/$page.png"
done
kill "$app_pid"

# A screenshot of the fallback view is not a successful page load.
python3 - "$out/states" "$out/log" <<'PY'
import json
import sys
from pathlib import Path

states = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
failed = [state["page"] for state in states if state.get("loadError") or not state.get("loaded")]
if failed:
    sys.exit("Settings pages failed to load: " + ", ".join(failed))
# Nested loaders can fail even when the outer settings page is ready.
for line in Path(sys.argv[2]).read_text(errors="replace").splitlines():
    if "settingsapp/" in line and any(msg in line for msg in (
            "Property value set multiple times", "unavailable", "is not a type",
            "Cannot assign to non-existent property", "No such file or directory")):
        sys.exit(line)
PY
