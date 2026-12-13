import QtQuick
import QtQuick.Window
import QtQuick.Effects
import qs.services

Item {
    id: root
    property bool selected: false
    property color dotColor: 'white'
    readonly property bool ready: rimImage.status === Image.Ready && centerImage.status === Image.Ready
    property real centerSize: selected ? 6 : 5
    readonly property real rimSize: centerSize + 2
    implicitWidth: rimSize
    implicitHeight: rimSize
    Behavior on centerSize { NumberAnimation { duration: ShellMotion.duration(150); easing.type: Easing.OutCubic } }
    // Composite both PNGs before reducing them, keeping a common pixel centre.
    layer.enabled: true
    layer.smooth: true
    layer.textureSize: Qt.size(2*Math.round(width*Screen.devicePixelRatio), 2*Math.round(height*Screen.devicePixelRatio))
    Image {
        id: rimImage
        anchors.centerIn: parent
        anchors.alignWhenCentered: false
        width: root.rimSize; height: width
        source: Qt.resolvedUrl('workspace-indicators/circle-mask.png')
        sourceSize: Qt.size(128,128)
        smooth: true; mipmap: true
        layer.enabled: true
        layer.textureSize: Qt.size(128,128)
        layer.smooth: true
        layer.mipmap: false
        layer.effect: MultiEffect { colorization: 1; colorizationColor: 'black' }
    }
    Image {
        id: centerImage
        objectName: 'workspace-dot-center'
        anchors.centerIn: parent
        anchors.alignWhenCentered: false
        width: root.centerSize; height: width
        source: Qt.resolvedUrl('workspace-indicators/circle-mask.png')
        sourceSize: Qt.size(128,128)
        smooth: true; mipmap: true
        layer.enabled: true
        layer.textureSize: Qt.size(128,128)
        layer.smooth: true
        layer.mipmap: false
        layer.effect: MultiEffect { colorization: 1; colorizationColor: root.dotColor }
    }
}
