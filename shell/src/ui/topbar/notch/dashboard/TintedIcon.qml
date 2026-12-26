import QtQuick
import QtQuick.Effects
import qs.components

Item {
    property alias source: image.source
    property alias icon: image.icon
    property alias size: image.size
    property alias tint: image.color
    implicitWidth: image.size
    implicitHeight: image.size

    // Keep the notch at native texture resolution and tint the full alpha mask.
    CFVI {
        id: image
        anchors.fill: parent
        size: 18
        color: "white"
        layer.samples: 0
        layer.smooth: false
        layer.textureSize: Qt.size(0, 0)
        layer.effect: MultiEffect {
            colorizationColor: image.color
            colorization: 1
            brightness: 1
        }
    }
}
