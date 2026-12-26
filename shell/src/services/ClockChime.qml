import Quickshell.Io

// Resolve the user's sound theme first, then try the freedesktop sample.
Process {
    property bool alarm: false
    readonly property string eventName: alarm ? "alarm-clock-elapsed" : "complete"
    command: ["sh", "-c",
              'canberra-gtk-play -i "$1" 2>/dev/null || exec paplay "/usr/share/sounds/freedesktop/stereo/$1.oga" 2>/dev/null',
              "clock-chime", eventName]
}
