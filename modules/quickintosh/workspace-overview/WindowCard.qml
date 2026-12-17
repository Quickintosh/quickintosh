import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.components.glass
import qs.services

// Input and capture share the same animated rectangle.
Item {
    id: root
    property var client: null
    property string address: ""
    property rect slot
    property bool selected: false
    property bool previewing: false
    property Item tiledLayer: null
    property Item backdrop: null
    readonly property real cornerRadius: client?.fullscreen ? 0 : Math.min(20, width / 2, height / 2)
    property bool dragging: false
    property point dragOffset: Qt.point(0, 0)
    // Small enough that the workspace under the pointer stays visible.
    readonly property real dragScale: Math.min(.5, 150 / Math.max(1, width, height))
    readonly property string title: client?.title || client?.class || ""
    signal activated()
    signal closeRequested()
    signal dragMoved(point position)
    signal dragCanceled()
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
        // Keep the hit targets in spatial order and composite only their visuals.
        parent: root.previewing && !root.client?.floating && !root.dragging ? root.tiledLayer : root
        x: parent === root ? 0 : root.x
        y: parent === root ? 0 : root.y
        width: root.width
        height: root.height
        z: parent === root ? 0 : root.z
        scale: root.dragging ? root.dragScale : 1
        opacity: root.dragging ? .85 : 1
        transformOrigin: Item.TopLeft
        // Shrink around the grab point rather than the window's corner.
        transform: Translate { x: root.dragging ? area.grab.x * (1 - root.dragScale) : 0; y: root.dragging ? area.grab.y * (1 - root.dragScale) : 0 }
        Loader {
            id: preview
            anchors.fill: parent
            active: root.previewing || root.dragging
            sourceComponent: Item {
                id: material
                readonly property bool glass: !!root.backdrop && root.cornerRadius > 0 && !root.dragging
                // Composite the material behind the captured client. Its alpha
                // controls where the bevel is visible, just like on the desktop.
                ShaderEffect {
                    anchors.fill: parent
                    anchors.margins: -margin
                    visible: root.cornerRadius > 0 && (glass > 0 || margin > 0)
                    property real margin: RenderingState.shadows ? 40 : 0
                    property real radius: root.cornerRadius
                    property real glass: material.glass && root.backdrop?.captureSettled ? 1 : 0
                    property real light: Theme.isLight ? 1 : 0
                    property vector2d extent: Qt.vector2d(root.width, root.height)
                    property vector2d origin: Qt.vector2d(root.x, root.y)
                    property vector2d screenSize: Qt.vector2d(root.backdrop?.screenSize.width ?? 1,
                        root.backdrop?.screenSize.height ?? 1)
                    property variant scene: root.backdrop?.blurSource ?? null
                    fragmentShader: Qt.resolvedUrl("WorkspaceGlass.frag.qsb")
                }
                ClippingRectangle {
                    anchors.fill: parent
                    radius: root.cornerRadius
                    color: "transparent"
                    WindowPreview {
                        anchors.fill: parent
                        address: root.address
                        appId: root.client?.class ?? ""
                        live: true
                        opacity: material.glass && captured && /chromium|helium|zen|discord/i.test(appId) ? .77 : 1
                    }
                }
            }
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -4
            radius: root.cornerRadius > 0 ? root.cornerRadius + 4 : 0
            color: "transparent"
            border.width: 3
            objectName: "overview-outline-" + root.address
            border.color: area.containsMouse ? AppearanceState.wallpaperAccent : "#ffffff"
            visible: (area.containsMouse || root.selected) && !root.dragging
        }
    }
    Rectangle {
        anchors.centerIn: parent
        width: Math.min(root.width, label.implicitWidth + 24)
        height: 28
        radius: 8
        visible: (area.containsMouse || root.selected) && !root.dragging && !!root.title
        color: Theme.isLight ? "#eaf6f7fa" : "#e32b2c30"
        Text {
            id: label
            anchors.centerIn: parent
            width: Math.max(0, parent.width - 20)
            textFormat: Text.PlainText
            text: root.title
            color: Theme.textPrimary
            font.family: "SF Pro Text"
            font.pixelSize: 13
            elide: Text.ElideRight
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
        onCanceled: { root.dragCanceled(); root.dragging = false; root.dragOffset = Qt.point(0, 0) }
    }
}
