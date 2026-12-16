import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Widgets
import qs.components.glass
import qs.services

// Transparent input over real windows. Capture only for another desktop or a drag.
Item {
    id: root
    property var client: null
    property string address: ""
    property rect slot
    property bool selected: false
    property bool previewing: false
    property Item tiledLayer: null
    property Item backdrop: null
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
                readonly property real radius: root.client?.fullscreen ? 0 : Math.min(20, width / 2, height / 2)
                readonly property bool glass: !!root.backdrop && radius > 0 && !root.dragging
                RectangularShadow {
                    anchors.fill: parent
                    visible: material.radius > 0 && RenderingState.shadows
                    radius: material.radius
                    blur: 40
                    offset.y: 6
                    color: "#70000000"
                }
                // Keep the shader outside the clipping layer so its texture
                // samples the scene below, independently of the window mask.
                Loader {
                    anchors.fill: parent
                    active: material.glass
                    sourceComponent: TahoeGlass {
                        backdrop: root.backdrop
                        cornerRadius: material.radius
                        // Limit the lens displacement on desktop-sized panes.
                        magnifyGlassStrength: Math.min(Theme.glassValue(element, "magnifyGlassStrength"),
                            4 / Math.max(1, Math.min(width, height)))
                    }
                }
                ClippingRectangle {
                    anchors.fill: parent
                    radius: material.radius
                    color: "transparent"
                    WindowPreview {
                        anchors.fill: parent
                        address: root.address
                        appId: root.client?.class ?? ""
                        live: true
                        opacity: material.glass && captured && /chromium|helium|zen|discord/i.test(appId) ? .77 : 1
                    }
                }
                Rectangle {
                    anchors.fill: parent
                    visible: material.glass
                    radius: material.radius
                    color: "transparent"
                    border.color: "#38ffffff"
                    border.width: 1
                }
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
}
