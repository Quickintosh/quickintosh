import QtQuick
import Quickshell
import qs.services

// The life of one panel that grows out of a tile: its content appears once there is some
// room for it, and it stays `closing` until the tile is back at its size.
Scope {
    id: root
    property bool opened: false
    property bool closing: false
    property bool contentReady: false
    readonly property bool busy: opened || closing

    function finishClosing() {
        closeTimer.stop()
        root.closing = false
    }
    onOpenedChanged: {
        if (opened) {
            finishClosing()
            contentTimer.restart()
        } else {
            contentTimer.stop()
            contentReady = false
            closing = true
            closeTimer.restart()
        }
    }
    Timer { id: contentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.contentReady = true }
    Timer { id: closeTimer; interval: ShellMotion.spatial(); onTriggered: root.closing = false }
}
