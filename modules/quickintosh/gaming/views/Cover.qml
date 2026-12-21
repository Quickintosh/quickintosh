pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects

Item {
    id: cover
    required property url file
    property real corner: 12
    property bool outline: true
    width: 64
    height: width
    Image {
        anchors.fill: parent
        source: cover.file
        sourceSize.width: Math.ceil(width*1.4)
        fillMode: Image.PreserveAspectCrop
        smooth: true
        clip: true
        layer.enabled: cover.corner>0 && GraphicsInfo.api!==GraphicsInfo.Software
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: stencil
            maskThresholdMin: .5
            maskSpreadAtMin: 1
        }
    }
    Rectangle {
        id: stencil
        visible: false
        anchors.fill: parent
        radius: cover.corner
        layer.enabled: true
    }
    Rectangle {
        visible: cover.outline
        anchors.fill: parent
        radius: cover.corner
        color: "transparent"
        border.color: "#25ffffff"
    }
}
