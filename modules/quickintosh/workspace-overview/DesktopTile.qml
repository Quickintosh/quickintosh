import QtQuick
import Quickshell
import Quickshell.Widgets
import Quickshell.Io
import qs.components
import qs.services
import "OverviewModel.js" as Model

// One workspace in the strip: wallpaper, miniature windows and its number.
Item {
    id: root
    property alias surface: face
    property var desktop: null
    property var monitor: null
    readonly property string snapshot: plane.source
    readonly property string revision: JSON.stringify(desktop?.windows.map(w => [w.address, w.at, w.size, w.floating]) ?? [])
    onRevisionChanged: refresh.restart()
    Component.onCompleted: refresh.restart()
    Timer {
        id: refresh
        interval: 20
        onTriggered: {
            if (!root.desktop?.windows.length) { plane.source = ""; return }
            if (capture.running) { restart(); return }
            capture.running = true
        }
    }
    Process {
        id: capture
        command: [Quickshell.shellPath("workspaceoverview/capture"), String(root.desktop?.name ?? "")]
        stdout: StdioCollector {
            onStreamFinished: {
                if (text.trim() && root.desktop?.windows.length)
                    plane.source = "data:image/png;base64," + text.trim()
            }
        }
    }
    property string wallpaper: ""
    property real tileHeight: 110
    property bool previewed: false
    property bool dropTarget: false
    readonly property bool fresh: desktop === null
    readonly property var screenSize: monitor ? Model.logicalSize(monitor) : [16, 9]
    readonly property string caption: fresh ? I18n.tr("New Workspace")
        : desktop.windows.find(c => c.fullscreen)?.class || (desktop.gaming ? I18n.tr("Gaming workspace") : I18n.tr("Workspace %1").arg(desktop.name))
    property bool removable: false
    signal removed()
    signal activated()
    signal hovered()
    signal departed()

    width: Math.round(tileHeight * screenSize[0] / screenSize[1])
    height: tileHeight + 28
    Accessible.role: Accessible.Button
    Accessible.name: caption
    Accessible.selected: !fresh && desktop.active
    Accessible.onPressAction: activated()

    ClippingRectangle {
        id: face
        width: root.width; height: root.tileHeight
        radius: 10
        color: root.fresh ? (area.containsMouse || root.dropTarget ? "#38ffffff" : "#1fffffff") : "#1c1c1e"
        scale: root.dropTarget ? 1.06 : area.pressed ? .98 : 1
        Behavior on scale { NumberAnimation { duration: ShellMotion.duration(140); easing.type: Easing.OutCubic } }

        Image {
            anchors.fill: parent
            visible: !root.fresh
            source: root.fresh || !root.wallpaper ? "" : "file://" + root.wallpaper
            sourceSize.height: root.tileHeight * 2
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }
        Image {
            id: plane
            objectName: "workspace-plane-" + root.desktop?.key
            anchors.fill: parent
            mipmap: true
            cache: false
        }
        GalleryPngIcon {
            visible: root.fresh
            anchors.centerIn: parent
            size: 26
            iconName: "plus"
            foreground: "#ffffff"
        }
    }
    Rectangle {
        anchors.fill: face
        anchors.margins: -3
        scale: face.scale
        radius: 13
        color: "transparent"
        border.width: 3
        border.color: root.dropTarget || root.previewed ? "#ffffff" : "#159bff"
        visible: root.dropTarget || root.previewed || (!root.fresh && root.desktop.active)
    }
    Text {
        anchors.top: face.bottom
        anchors.topMargin: 9
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(implicitWidth, root.width + 12)
        text: root.caption
        textFormat: Text.PlainText
        elide: Text.ElideRight
        horizontalAlignment: Text.AlignHCenter
        color: "#ffffff"
        font.family: "SF Pro Text"
        font.pixelSize: 13
        font.weight: !root.fresh && root.desktop.active ? Font.DemiBold : Font.Normal
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.activated()
        onContainsMouseChanged: if (containsMouse) dwell.restart(); else { dwell.stop(); root.departed() }
    }
    Rectangle {
        width: 22; height: 22; radius: 11
        x: 4; y: 4
        visible: root.removable && (area.containsMouse || removeArea.containsMouse || tileHover.hovered)
        color: removeArea.containsMouse ? "#ff5f57" : "#c0202022"
        Accessible.role: Accessible.Button
        Accessible.name: I18n.tr("Remove Workspace")
        Accessible.onPressAction: root.removed()
        GalleryPngIcon { anchors.centerIn: parent; size: 14; iconName: "minus"; foreground: "#ffffff" }
        MouseArea {
            id: removeArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.removed()
        }
    }
    HoverHandler { id: tileHover }
    // Crossing the strip on the way to another workspace must not flash each one.
    Timer { id: dwell; interval: 140; onTriggered: root.hovered() }
}
