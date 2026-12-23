import QtQuick
import QtQuick.Effects
import qs.services

// The still replica of a widget that glass surfaces see behind them.
Item {
    id: root

    required property var widgetData

    readonly property var dims: WidgetState.sizeOf(root.widgetData)
    readonly property WidgetAppearance appearance: WidgetAppearance { widgetData: root.widgetData }
    layer.enabled:root.appearance.muted
    layer.effect:MultiEffect{saturation:0}
    opacity:root.appearance.muted ? 0.78:1
    width: root.dims.w
    height: root.dims.h

    Loader {
        anchors.fill: parent
        active: root.appearance.colored
        sourceComponent: WidgetColorSurface { dataItem:root.widgetData; kind:root.appearance.resolved.type }
    }

    Rectangle {
        readonly property bool glass:root.appearance.material==="glass"
        visible:!root.appearance.colored && root.appearance.material!=="transparent"
        anchors.fill: parent
        radius: 22
        color:glass ? "#59101014":root.appearance.fill
        border.width: 1
        border.color: glass ? "#30ffffff" : root.appearance.palette.rim
    }

    WidgetContent {
        widgetData: root.widgetData
        appearance: root.appearance
        size: WidgetRegistry.layoutSize(root.widgetData, root.width, root.height)
        isSnapshot: true
    }
}
