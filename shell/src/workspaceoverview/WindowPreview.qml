import QtQuick
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.services
import qs.tahoedock as Dock

// A compositor capture of one window, with its app icon until a frame arrives.
Item {
    id: root
    required property string address
    property string appId: ""
    property bool live: false
    readonly property var toplevel: Hyprland.toplevels.values.find(
        item => String(item.address).replace(/^0x/i, "") === root.address.replace(/^0x/i, ""))
    readonly property bool captured: view.hasContent
    readonly property size frameSize: view.sourceSize

    // A compositor transition can invalidate the first buffer. Reconnect a
    // bounded number of times and release every source on dismissal.
    property int attempts: 0
    property bool resetting: false
    onAddressChanged: attempts = 0
    Timer {
        interval: root.resetting ? 16 : 125
        running: !!root.address && !root.captured && (root.resetting || root.attempts < 3)
        repeat: true
        onTriggered: {
            root.resetting = !root.resetting
            if (root.resetting) root.attempts++
        }
    }
    Rectangle { anchors.fill: parent; color: "#2c2c2e"; visible: !root.captured }
    ScreencopyView {
        id: view
        anchors.fill: parent
        captureSource: root.resetting || WorkspaceOverviewState.closing.includes(root.address) ? null : root.toplevel?.wayland ?? null
        live: root.live
        paintCursor: false
    }
    Image {
        anchors.centerIn: parent
        visible: !root.captured
        width: Math.min(64, parent.width * .5, parent.height * .5); height: width
        source: visible ? Dock.DockIcons.forWindow(root.appId) || IconResolver.generic() : ""
        sourceSize: Qt.size(128, 128)
        fillMode: Image.PreserveAspectFit
        mipmap: true
    }
}
