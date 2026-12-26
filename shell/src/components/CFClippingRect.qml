import QtQuick
import QtQuick.Window
import Quickshell

Item {
    id: root

    property real rasterScale: 1
        readonly property real rasterDpr: Math.max(1, root.Screen.devicePixelRatio) * Math.max(2, rasterScale)
        property alias antialiasing: rectangle.antialiasing
    property alias color: shader.backgroundColor
    property alias radius: rectangle.radius
    property alias topLeftRadius: rectangle.topLeftRadius
    property alias topRightRadius: rectangle.topRightRadius
    property alias bottomLeftRadius: rectangle.bottomLeftRadius
    property alias bottomRightRadius: rectangle.bottomRightRadius

    default property alias data: contentItem.data
    property alias children: contentItem.children
    readonly property alias contentItem: contentItem

    Rectangle {
        id: rectangle
        anchors.fill: root
        color: "#ffff0000"
        border.color: "#ff00ff00"
        layer.enabled: true
        layer.smooth: true
        antialiasing: true
        layer.textureSize: Qt.size(Math.max(1,Math.ceil(width*root.rasterDpr)),Math.max(1,Math.ceil(height*root.rasterDpr)))
        visible: false
    }

    Item {
        id: contentItemContainer
        anchors.fill: root

        Item {
            id: contentItem
            anchors.fill: parent
            anchors.margins: 0
        }
    }

    // A child, not a value written inline on the effect. Qt counts an inline source's
    // reference twice when it is created in an open window, and the item then outlives it.
    ShaderEffectSource {
        id: contentTexture
        samples: 16
        hideSource: true
        sourceItem: contentItemContainer
        textureSize: Qt.size(Math.max(1,Math.ceil(contentItemContainer.width*root.rasterDpr)),
                             Math.max(1,Math.ceil(contentItemContainer.height*root.rasterDpr)))
        smooth: true
        mipmap: true
    }

    ShaderEffect {
        id: shader
        anchors.fill: root
        fragmentShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/cliprect.frag.qsb")
        vertexShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/grxframe.vert.qsb")
        property Rectangle rect: rectangle
        property color backgroundColor: "transparent"

        property ShaderEffectSource content: contentTexture
    }
}
