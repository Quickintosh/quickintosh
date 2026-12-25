import qs.services as RenderPolicy
import Quickshell
import QtQuick
import qs.services

Text {
    id: uitext
    property bool gray: false
    readonly property real glyphPixelRatio: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    renderType: TextRendering.at(glyphPixelRatio)
    renderTypeQuality: Text.VeryHighRenderTypeQuality
    font.family: "SF Pro Display"
    color: Theme.ink(uitext, gray)
    Behavior on color { ColorAnimation { duration:RenderPolicy.ShellMotion.duration(300) } }
}
