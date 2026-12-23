import QtQuick
import qs.services

// The file of a widget's type, with everything that the type declares it wants to know.
Loader {
    id: root

    required property var widgetData
    required property WidgetAppearance appearance
    required property string size
    property bool desktopWidget: false
    property bool interactionPaused: false
    property bool isSnapshot: false

    anchors.fill: parent
    anchors.margins: root.item && root.item.fullBleed ? 0 : 14
    source: "types/" + WidgetRegistry.fileOf(root.appearance.resolved.type) + ".qml"
    onLoaded: {
        const item = root.item
        const give = (name, value) => { if (item[name] !== undefined) item[name] = Qt.binding(value) }
        give("isSnapshot", () => root.isSnapshot)
        give("interactionPaused", () => root.interactionPaused)
        give("desktopWidget", () => root.desktopWidget)
        give("size", () => root.size)
        give("widgetData", () => root.widgetData)
        give("look", () => root.appearance.palette)
        give("variant", () => root.appearance.resolved.variant)
    }
}
