import QtQuick
import Quickshell
import qs.services

// The life of one panel that grows out of a tile. Set `opened`; the panel stays `busy` until
// the tile is back at its size, and its content appears once there is some room for it.
Scope {
    id: root
    property bool opened: false
    property bool busy: false
    property bool contentReady: false

    function finishClosing() {
        if (opened) return
        closeTimer.stop()
        busy = false
    }
    onOpenedChanged: {
        if (opened) {
            closeTimer.stop()
            busy = true
            contentTimer.restart()
        } else {
            contentTimer.stop()
            contentReady = false
            closeTimer.restart()
        }
    }
    Timer { id: contentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.contentReady = true }
    Timer { id: closeTimer; interval: ShellMotion.spatial(); onTriggered: root.busy = false }
}
