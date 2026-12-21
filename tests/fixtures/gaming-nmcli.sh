#!/usr/bin/env bash
set -eu
[[ $WLR_BACKENDS == headless && $QUICKINTOSH_ISOLATED == 1 && $XDG_RUNTIME_DIR == "$HOME/run" &&
   $DBUS_SYSTEM_BUS_ADDRESS == "unix:path=$HOME/radio-bus" &&
   ( $HOME == /tmp/qi-review-gaming-* || $HOME == /dev/shm/qi-review-gaming-* ) ]] || exit 3
case "$*" in
    "monitor") exec sleep 125 ;;
    "radio wifi") echo enabled ;;
    "-t -f DEVICE,TYPE,STATE,CONNECTION device status") echo "wlan0:wifi:connected:Casa" ;;
    "-g NAME,TYPE connection show") test -f "$HOME/forgotten" || echo "Casa:802-11-wireless" ;;
    "--wait 5 connection modify path /org/freedesktop/NetworkManager/Settings/7 connection.autoconnect no")
        test ! -e "$HOME/manual" && touch "$HOME/manual" ;;
    "--wait 5 connection modify path /org/freedesktop/NetworkManager/Settings/7 connection.metered yes")
        test ! -e "$HOME/limited" && touch "$HOME/limited" ;;
    "-g ACTIVE,SIGNAL,FREQ,SSID,BSSID,SECURITY d w")
        first=yes second=no
        if test -f "$HOME/connected"; then first=no second=yes; fi
        printf '%s%s\n' "$first" ':96:5180:Casa:02\:00\:00\:00\:00\:01:WPA2'
        printf '%s%s\n' "$second" ':83:2412:Sala:02\:00\:00\:00\:00\:02:WPA2'
        printf '%s\n' 'no:57:2427:Visitantes:02\:00\:00\:00\:00\:03:'
        ;;
    *) exit 1 ;;
esac
