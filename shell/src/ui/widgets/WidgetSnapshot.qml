import QtQuick
import QtQuick.Effects
import Quickshell.Hyprland
import qs.services

Item {
    id: root

    required property var widgetData

    readonly property var dims: WidgetState.sizeOf(root.widgetData)
    readonly property var resolved: WidgetRegistry.resolve(root.widgetData)

    readonly property string requestedStyle:(root.widgetData.theme || "auto")==="auto" ? WidgetState.widgetStyle:(root.widgetData.theme || "auto")
    readonly property string style:root.requestedStyle==='auto' ? (Theme.isLight ? 'light':'dark'):
        root.requestedStyle==='dark' && root.widgetData.theme!=='dark' && !AppearanceState.iconDark ? 'light':root.requestedStyle
    readonly property bool colored:style==="color" && resolved.type!=="weather"
    readonly property string material:colored ? "color" : (root.widgetData.material!=="auto" && root.widgetData.material) || (root.widgetData.type==='weather' && root.widgetData.weatherBackground!=='atmosphere' ? 'glass':null) || (['glass','clear','transparent'].includes(root.style) ? (root.style==='transparent' ? 'transparent':'glass'):['dark','light','tinted'].includes(root.style) ? 'solid':WidgetState.widgetMaterial)
    readonly property bool muted:root.widgetData.type!=="image" && root.style!=="color" && root.widgetData.dimWithDesktop===true && WidgetState.galleryZone==="" && (WidgetState.dimWidgets==="always" || (WidgetState.dimWidgets==="auto" && !!Hyprland.activeToplevel))
    readonly property color tint:WidgetState.effectiveWidgetTint
    layer.enabled:root.muted
    layer.effect:MultiEffect{saturation:0}
    opacity:root.muted ? 0.78:1
    width: root.dims.w
    height: root.dims.h

    Loader {
        anchors.fill: parent
        active: root.colored
        sourceComponent: WidgetColorSurface { dataItem:root.widgetData; kind:root.resolved.type }
    }

    WidgetPalette {
        id: palette
        theme:root.style
    }

    Rectangle {
        visible:!root.colored && root.material!=="transparent"
        anchors.fill: parent
        radius: 22
        color:root.material==="glass" ? "#59101014":root.style==="tinted" ? Qt.tint(palette.background,Qt.rgba(root.tint.r,root.tint.g,root.tint.b,0.32)):palette.background
        border.width: 1
        border.color: root.material==="glass" ? "#30ffffff" : palette.rim
    }

    Loader {
        id: loader
        anchors.fill: parent
        anchors.margins: loader.item && loader.item.fullBleed ? 0 : 14
        source: "types/" + WidgetRegistry.fileOf(root.resolved.type) + ".qml"
        onLoaded: {
            if(loader.item.isSnapshot!==undefined)loader.item.isSnapshot=true
            loader.item.size = Qt.binding(function() { return WidgetRegistry.layoutSize(root.widgetData, root.width, root.height) })
            if (loader.item.widgetData !== undefined) loader.item.widgetData = Qt.binding(function() { return root.widgetData })
            if (loader.item.look !== undefined) loader.item.look = Qt.binding(function() { return palette })
            if (loader.item.variant !== undefined) loader.item.variant = Qt.binding(function() { return root.resolved.variant })
        }
    }
}
