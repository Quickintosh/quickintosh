import QtQuick
import qs.services
import qs.components.glass
Item {
    id: root
    property real radius: 18
    property Item backdrop: null
    property color fallback: Theme.isLight ? '#f5f5f7' : '#1d1d1f'
    property real tintAlpha: .12
    readonly property bool glassEnabled: RenderingState.glassEnabled && !Theme.compositorBlur && !Theme.gameMode
    BoxGlass {
        anchors.fill: parent; radius: root.radius; rasterScale: 2
        backdrop: root.glassEnabled && !(root.backdrop || registered)?.nativeOverride ? root.backdrop || registered : null
        visible: root.glassEnabled; color: 'transparent'
        light: Theme.isLight ? '#16000000' : '#20ffffff'
    }
    Rectangle {
        objectName: 'gallery-material-tint'
        anchors.fill: parent; radius: root.radius; antialiasing: true
        color: root.glassEnabled ? (Theme.isLight ? Qt.rgba(1,1,1,root.tintAlpha) : Qt.rgba(0,0,0,root.tintAlpha)) : root.fallback
    }
}
