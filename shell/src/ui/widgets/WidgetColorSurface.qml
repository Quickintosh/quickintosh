import QtQuick
import qs.services
import qs.components

Rectangle {
    id: surface
    required property var dataItem
    required property string kind
    readonly property var colors: ({
        musicsticker: "#d32a58", personalclock: "#5743bc", clock: "#295fad",
        worldclock: "#146484", calendar: "#c32840", storageinfo: "#146e85",
        systeminfo: "#2751a4", microphone: "#b6315a", shortcuts: "#6333aa",
        display: "#195eae", textsticker: "#9234b8", lyricssticker: "#007d84"
    })
    readonly property color base: colors[kind] || WidgetRegistry.info(kind)?.tint || Theme.accent
    readonly property string cover: kind==="musicsticker" ? dataItem.musicCover || "" : ""
    radius: 22
    gradient: Gradient {
        GradientStop { position: 0; color: Qt.tint(surface.base,"#31000000") }
        GradientStop { position: 1; color: Qt.tint(surface.base,"#ad0d1024") }
    }
    // A small, smoothly scaled copy carries the cover colors without a second blur pass.
    CFClippingRect {
        anchors.fill: parent
        radius: surface.radius
        color: "transparent"
        visible: artwork.status===Image.Ready
        Image {
            id: artwork
            anchors.fill: parent
            source: surface.cover ? QuickLookState.urlFor(surface.cover) : ""
            sourceSize: Qt.size(5,5)
            smooth: true
            asynchronous: true
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle { anchors.fill: parent; color: "#87070b1b" }
    }
}
