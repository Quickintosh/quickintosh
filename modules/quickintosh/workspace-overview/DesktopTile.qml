import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.components
import qs.services
import "OverviewModel.js" as Model

// One workspace in the strip: wallpaper, miniature windows and its number.
Item {
    id: root
    property alias surface: face
    property var desktop: null
    property var monitor: null
    property var monitors: []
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
        Repeater {
            // Least recently used first, so the latest window is painted on top.
            // Keyed by address: a title change must not restart every capture.
            model: ScriptModel { values: root.fresh ? [] : root.desktop.windows.map(client => client.address).reverse() }
            delegate: Item {
                id: miniature
                required property string modelData
                readonly property var client: root.desktop?.windows.find(item => item.address === modelData) ?? null
                readonly property var owner: root.monitors.find(item => item.id === client?.monitor) ?? root.monitor
                readonly property var frame: client && owner
                    ? Model.miniature(client, owner, root.width, root.tileHeight) : ({x: 0, y: 0, width: 0, height: 0})
                x: frame.x; y: frame.y; width: frame.width; height: frame.height
                WindowPreview {
                    // Reduced through mipmaps: text would shimmer at this size.
                    width: miniature.width * 4; height: miniature.height * 4
                    scale: .25
                    transformOrigin: Item.TopLeft
                    layer.enabled: width > 0 && height > 0
                    layer.smooth: true
                    layer.mipmap: true
                    address: miniature.modelData
                    appId: miniature.client?.class ?? ""
                }
            }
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
