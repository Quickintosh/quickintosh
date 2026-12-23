import QtQuick
import Quickshell
import QtQuick.Effects
import qs.components.glass
import qs.services

Item {
    id: root

    required property var widgetData
    property bool desktopWidget:false
    property bool interactionPaused:false

    readonly property var dims: WidgetState.sizeOf(root.widgetData)
    readonly property WidgetAppearance appearance: WidgetAppearance {
        widgetData: root.widgetData
        themed: Theme.themed(root)
    }
    readonly property bool galleryPreview:root.widgetData.id==='preview'
    readonly property bool muted:root.appearance.muted && !root.galleryPreview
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
        active: root.appearance.colored
        sourceComponent: WidgetColorSurface { dataItem:root.widgetData; kind:root.appearance.resolved.type }
    }

    BoxGlass {
        trackingPaused:root.interactionPaused
        anchors.fill: parent
        visible:root.appearance.material==="glass"
        radius: 22
        color: "#59101014"
        light: "#60ffffff"
        rimStrength: 1.0
    }

    Rectangle {
        anchors.fill: parent
        visible:root.appearance.material==="solid"
        radius: 22
        color:root.appearance.fill
        border.width: 1
        border.color: root.appearance.palette.rim
    }

    WidgetContent {
        widgetData: root.widgetData
        appearance: root.appearance
        size: WidgetRegistry.layoutSize(root.widgetData, root.width, root.height)
        desktopWidget: root.desktopWidget
        interactionPaused: root.interactionPaused
    }
}
