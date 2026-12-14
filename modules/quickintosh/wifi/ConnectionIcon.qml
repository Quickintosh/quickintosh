import QtQuick
import Quickshell
import qs.services

Image {
    id: symbol
    required property string icon
    required property int size
    property color color: ConnectionIconContrast.activeInk
    width: size
    height: size
    source: icon ? Quickshell.shellDir + "/assets/icons/" + (icon.startsWith("wifi/") ?
        icon.replace(".svg", ".png") : "connections/" + icon.split("/").pop().replace(".svg", ".png")) : ""
    fillMode: Image.PreserveAspectFit
    smooth: true
    mipmap: true
    layer.enabled: true
    layer.smooth: true
    layer.mipmap: true
    layer.textureSize: Qt.size(width * 4, height * 4)
    layer.effect: ShaderEffect {
        property var source
        property color tint: symbol.color
        fragmentShader: Quickshell.shellDir + "/components/bar-tint.frag.qsb"
    }
}
