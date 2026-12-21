pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import qs.services

// Shared square album art. Keep the thumbnail bounded even on large displays.
Rectangle {
    id:cover
    property string picture:""
    property string symbol:"music"
    property bool crop:true
    property int pixels: Math.min(1024,Math.max(128,Math.ceil(width/128)*128))
    property color tint:"#383759"
    readonly property bool ready:image.status===Image.Ready
    height:width
    radius:Math.max(4,Math.round(width*.086))
    color:tint
    gradient:Gradient {
        GradientStop {position:0;color:Qt.lighter(cover.tint,1.42)}
        GradientStop {position:1;color:Qt.darker(cover.tint,1.48)}
    }
    GameSymbol {
        anchors.centerIn:parent
        visible:!cover.ready
        size:Math.round(Math.max(14,parent.width*.39))
        foreground:"#e7e8f9"
        iconName:cover.symbol
    }
    Rectangle {
        id:mask
        anchors.fill:parent
        layer.enabled:cover.ready
        visible:false
        radius:cover.radius
    }
    Image {
        id:image
        anchors.fill:parent
        source:cover.picture
        sourceSize:Qt.size(cover.pixels,cover.pixels)
        fillMode:cover.crop?Image.PreserveAspectCrop:Image.PreserveAspectFit
        asynchronous:true
        visible:cover.ready
        layer.enabled:visible
        layer.effect:MultiEffect {maskEnabled:true;maskSource:mask;maskThresholdMin:.49;maskSpreadAtMin:1}
    }
}
