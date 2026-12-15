#!/usr/bin/env bash
# Optional explicit selection shares exactly the same transition cleanup as cycling.
set -euo pipefail
WS_ID=$(/home/pg/scripts/get-active-ws.sh)
[[ -n "$WS_ID" ]] || exit 1
mkdir -p "$HOME/.local/state/infinite-desktop"
capable=no
if hyprctl eval 'assert(hl._quickintoshWM,"No Quickintosh window manager")' >/dev/null 2>&1;then capable=yes;fi
default=tiled
[[ "$capable" == yes ]] && default=macos
current=$(cat "$HOME/.local/state/infinite-desktop/state-$WS_ID" 2>/dev/null || echo "$default")
next=${1:-}
if [[ -z "$next" ]];then
 case "$current" in
  macos) next=tiled ;;
  tiled) next=canvas ;;
  canvas) next=scrolling ;;
  scrolling) next=$default ;;
  *) next=$default ;;
 esac
fi
case "$next" in macos|tiled|canvas|scrolling) ;; *) exit 2 ;; esac
[[ "$current" == "$next" ]] && exit 0
if [[ "$current" == canvas ]];then /home/pg/scripts/infinite-desktop-exit-canvas.sh;fi
if [[ "$current" == scrolling ]];then /home/pg/scripts/infinite-desktop-exit-scrolling.sh;fi
if [[ "$capable" == yes ]];then
 hyprctl eval "hl._quickintoshWM.select(\"$next\")" >/dev/null
else
 [[ "$next" != macos ]] || exit 2
 printf '%s\n' "$next" > "$HOME/.local/state/infinite-desktop/state-$WS_ID"
fi
if [[ "$next" == canvas ]];then /home/pg/scripts/infinite-desktop-enter-canvas.sh;fi
if [[ "$next" == scrolling ]];then /home/pg/scripts/infinite-desktop-enter-scrolling.sh;fi
