import QtQuick
import Quickshell
import qs.components
import qs.services
import qs.tahoedock as Dock

// Transparent input over real windows. Capture only for another desktop or a drag.
Item {
    id: root
    property var client: null
    property string address: ""
    property rect slot
    property bool selected: false
    property bool previewing: false
    property real headerHeight: 0
    property bool dragging: false
    property point dragOffset: Qt.point(0, 0)
    // Small enough that the workspace under the pointer stays visible.
    readonly property real dragScale: Math.min(.5, 150 / Math.max(1, width, height))
    readonly property string title: client?.title || client?.class || ""
    signal activated()
    signal closeRequested()
    signal dragMoved(point position)
    signal dropped(point position)

    x: slot.x + dragOffset.x
    y: slot.y + dragOffset.y
    width: slot.width
    height: slot.height
    z: dragging ? 1000000 : (client?.floating ? 100000 : 0) - (client?.focusHistoryID ?? 0)
    Accessible.role: Accessible.Button
    Accessible.name: title
    Accessible.onPressAction: activated()

    Item {
        id: body
        anchors.fill: parent
        scale: root.dragging ? root.dragScale : 1
        opacity: root.dragging ? .85 : 1
        transformOrigin: Item.TopLeft
        // Shrink around the grab point rather than the window's corner.
        transform: Translate { x: root.dragging ? area.grab.x * (1 - root.dragScale) : 0; y: root.dragging ? area.grab.y * (1 - root.dragScale) : 0 }
        Loader {
            id: preview
            anchors.fill: parent
            active: root.previewing || root.dragging
            sourceComponent: WindowPreview {
                address: root.address
                appId: root.client?.class ?? ""
                live: true
            }
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -4
            radius: 16
            color: "transparent"
            border.width: 3
            border.color: "#ffffff"
            visible: root.selected && !root.dragging
        }
    }
    Row {
        visible: root.selected && !root.dragging
        y: Math.max(root.headerHeight + 8 - root.y, Math.min(root.height + 10, root.parent.height - root.y - 112))
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 7
        Image {
            width: 18; height: 18
            source: Dock.DockIcons.forWindow(root.client?.class ?? "") || IconResolver.generic()
            sourceSize: Qt.size(36, 36)
            mipmap: true
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.min(implicitWidth, Math.max(40, root.width - 25))
            text: root.title
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: "#ffffff"
            font.family: "SF Pro Text"
            font.pixelSize: 13
        }
    }
    MouseArea {
        id: area
        property point grab
        property point origin
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        cursorShape: Qt.PointingHandCursor
        onPressed: event => {
            grab = Qt.point(event.x, event.y)
            origin = mapToItem(null, event.x, event.y)
        }
        onPositionChanged: event => {
            if (!(pressedButtons & Qt.LeftButton)) return
            const position = mapToItem(null, event.x, event.y)
            const offset = Qt.point(position.x - origin.x, position.y - origin.y)
            if (!root.dragging && Math.hypot(offset.x, offset.y) < 10) return
            root.dragging = true
            root.dragOffset = offset
            root.dragMoved(position)
        }
        onReleased: event => {
            if (!root.dragging) {
                if (event.button === Qt.MiddleButton) root.closeRequested()
                else if (containsMouse) root.activated()
                return
            }
            const releasePoint = mapToItem(null, event.x, event.y)
            root.dragging = false
            root.dragOffset = Qt.point(0, 0)
            root.dropped(releasePoint)
        }
        onCanceled: { root.dragging = false; root.dragOffset = Qt.point(0, 0) }
    }
    Rectangle {
        objectName: "overview-close-" + root.address
        x: Math.max(8, 8 - root.x); y: Math.max(8, root.headerHeight + 8 - root.y)
        width: 26; height: 26; radius: 13
        visible: root.selected && !root.dragging && y + height <= root.height
        color: closeArea.containsMouse ? "#ff5f57" : "#b3000000"
        Accessible.role: Accessible.Button
        Accessible.name: I18n.tr("Close Window")
        Accessible.onPressAction: root.closeRequested()
        Image { anchors.centerIn: parent; width: 13; height: 13; source: Quickshell.shellPath("island-shelf/icons/review/close.png"); mipmap: true }
        MouseArea {
            id: closeArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.closeRequested()
        }
    }
}
