import QtQuick
import Quickshell
import Quickshell.Hyprland
import QtQuick.Effects
import qs.components.glass
import qs.services

Item {
    id: root

    required property var widgetData
    property bool desktopWidget:false
    property bool interactionPaused:false

    readonly property var dims: WidgetState.sizeOf(root.widgetData)
    readonly property var resolved: WidgetRegistry.resolve(root.widgetData)

    readonly property string requestedStyle:(root.widgetData.theme || "auto")==="auto" ? WidgetState.widgetStyle:(root.widgetData.theme || "auto")
    readonly property string style:root.requestedStyle==='auto' ? (Theme.isLight ? 'light':'dark'):
        root.requestedStyle==='dark' && root.widgetData.theme!=='dark' && !AppearanceState.iconDark ? 'light':root.requestedStyle
    readonly property bool colored:style==="color" && resolved.type!=="weather"
    readonly property string material:colored ? "color" : (root.widgetData.material!=="auto" && root.widgetData.material) || (root.widgetData.type==='weather' && root.widgetData.weatherBackground!=='atmosphere' ? 'glass':null) || (['glass','clear','transparent'].includes(root.style) ? (root.style==='transparent' ? 'transparent':'glass'):['dark','light','tinted'].includes(root.style) ? 'solid':WidgetState.widgetMaterial)
    readonly property bool muted:root.widgetData.type!=="image" && root.style!=="color" && root.widgetData.dimWithDesktop===true && root.widgetData.id!=="preview" && WidgetState.galleryZone==="" && (WidgetState.dimWidgets==="always" || (WidgetState.dimWidgets==="auto" && !!Hyprland.activeToplevel))
    readonly property color tint:WidgetState.effectiveWidgetTint
    readonly property bool galleryPreview:root.widgetData.id==='preview'
    readonly property real rasterDpr:Math.max(1,QsWindow.window?.screen?.devicePixelRatio || 1)
    property bool previewInView:true
    layer.enabled:root.muted || (root.galleryPreview && root.previewInView)
    layer.smooth:true
    // A single bilinear sample at 2x the final pixel grid averages four samples.
    layer.mipmap:!root.galleryPreview
    layer.textureSize:Qt.size(Math.max(1,root.galleryPreview ? 2*Math.round(width*root.scale*root.rasterDpr):Math.ceil(width*root.rasterDpr)),Math.max(1,root.galleryPreview ? 2*Math.round(height*root.scale*root.rasterDpr):Math.ceil(height*root.rasterDpr)))
    layer.effect:MultiEffect{saturation:0}
    opacity:root.muted ? 0.78:1
    Behavior on opacity{NumberAnimation{duration:ShellMotion.fade()}}
    width: root.dims.w
    height: root.dims.h

    Loader {
        anchors.fill: parent
        active: root.colored
        sourceComponent: WidgetColorSurface { dataItem:root.widgetData; kind:root.resolved.type }
    }

    WidgetPalette {
        id: palette
        fixedGlass:!Theme.themed(root) && root.material==="glass"
        theme:root.style
    }

    BoxGlass {
        trackingPaused:root.interactionPaused
        anchors.fill: parent
        visible:root.material==="glass"
        radius: 22
        color: "#59101014"
        light: "#60ffffff"
        rimStrength: 1.0
    }

    Rectangle {
        anchors.fill: parent
        visible:root.material==="solid"
        radius: 22
        color:root.style==="tinted" ? Qt.tint(palette.background,Qt.rgba(root.tint.r,root.tint.g,root.tint.b,0.32)):palette.background
        border.width: 1
        border.color: palette.rim
    }

    Loader {
        id: loader
        anchors.fill: parent
        anchors.margins: loader.item && loader.item.fullBleed ? 0 : 14
        source: "types/" + WidgetRegistry.fileOf(root.resolved.type) + ".qml"
        onLoaded: {
            if(loader.item.interactionPaused!==undefined)loader.item.interactionPaused=Qt.binding(function(){return root.interactionPaused})
            if(loader.item.desktopWidget!==undefined)loader.item.desktopWidget=Qt.binding(function(){return root.desktopWidget})
            loader.item.size = Qt.binding(function() { return WidgetRegistry.layoutSize(root.widgetData, root.width, root.height) })
            if (loader.item.widgetData !== undefined) loader.item.widgetData = Qt.binding(function() { return root.widgetData })
            if (loader.item.look !== undefined) loader.item.look = Qt.binding(function() { return palette })
            if (loader.item.variant !== undefined) loader.item.variant = Qt.binding(function() { return root.resolved.variant })
        }
    }
}
