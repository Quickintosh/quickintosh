import QtQuick
import "DockOcclusion.js" as Occlusion

QtObject {
    id: watcher
    property var clients: []
    property var monitors: []
    property string monitorName: ""
    property rect dockRect: Qt.rect(0,0,0,0)
    property real shellScale: 1
    readonly property bool blocked: Occlusion.blocked(clients,monitors,monitorName,dockRect,shellScale)
    // A native special-workspace handoff briefly reports neither workspace.
    // Hide immediately, but wait for stable clearance before revealing again.
    property bool settledBlocked: false
    property Timer clearance: Timer { interval: 500; onTriggered: watcher.settledBlocked = watcher.blocked }
    function updateClearance() {
        if (blocked) { clearance.stop(); settledBlocked = true }
        else if (settledBlocked) clearance.restart()
    }
    onBlockedChanged: updateClearance()
    Component.onCompleted: updateClearance()
}
