import QtQuick
import QtQuick.Window
import QtQuick.Effects

// One alpha-preserving circular crop for small account/profile photographs.
Item {
    id: root
    property alias source: photo.source
    readonly property alias status: photo.status
    readonly property real rasterScale: 2 * Math.max(1, Screen.devicePixelRatio)
    readonly property int textureEdge: Math.max(1, Math.ceil(portrait.width * rasterScale))
    Item {
        id: portrait
        anchors.centerIn: parent
        width: Math.min(root.width, root.height)
        height: width
        Image {
            id: photo
            objectName: 'circular-portrait-image'
            anchors.fill: parent
            sourceSize: Qt.size(root.textureEdge, root.textureEdge)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            cache: true
            smooth: true
            mipmap: true
            layer.enabled: root.visible && status === Image.Ready && portrait.width > 0
            layer.textureSize: Qt.size(root.textureEdge, root.textureEdge)
            layer.smooth: true
            layer.effect: MultiEffect {
                maskEnabled: true
                maskSource: maskTexture
                // Default thresholds discard fractional coverage at the edge.
                maskThresholdMin: 0.5
                maskSpreadAtMin: 1.0
            }
        }
        Rectangle {
            id: circle
            anchors.fill: parent
            radius: width / 2
            color: 'white'
            antialiasing: true
        }
        ShaderEffectSource {
            id: maskTexture
            sourceItem: circle
            hideSource: true
            visible: false
            live: true
            smooth: true
            textureSize: Qt.size(root.textureEdge, root.textureEdge)
        }
    }
}
