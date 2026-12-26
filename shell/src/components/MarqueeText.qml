pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import qs.services

Item {
    id: label
    property string text: ""
    property color color: "white"
    property string fam: "SF Pro Text"
    property real pixelSize: 16
    property int weight: Font.Medium
    property real fade: 18
    property real startPad: 0
    property real speed: 34
    property bool animate: true

    height: Math.ceil(1.3 * pixelSize)
    readonly property real gap: 3 * pixelSize
    readonly property real period: first.implicitWidth + gap
    readonly property bool overflow: first.implicitWidth + startPad > width
    readonly property real inset: Math.min(0.45, fade / Math.max(width, 1))
    property real scrollX: 0

    component Caption: Text {
        text: label.text
        font.family: label.fam
        font.weight: label.weight
        font.pixelSize: label.pixelSize
        color: label.color
        verticalAlignment: Text.AlignVCenter
        height: label.height
    }

    // The rendered caption supplies its own advance, including fractional
    // glyph widths. Its neighbour takes the same position one period later.
    Item {
        id: viewport
        anchors.fill: parent
        clip: true
        visible: false
        Caption { id: first; x: label.startPad + label.scrollX }
        Caption { visible: label.overflow; x: first.x + label.period }
    }

    Rectangle {
        id: edges
        anchors.fill: parent
        visible: false
        layer.enabled: label.overflow
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: label.inset; color: "black" }
            GradientStop { position: 1 - label.inset; color: "black" }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    MultiEffect {
        anchors.fill: parent
        source: viewport
        maskEnabled: label.overflow
        maskSource: label.overflow ? edges : null
    }

    onTextChanged: scrollX = 0
    SequentialAnimation {
        running: label.visible && label.animate && label.overflow
        paused: running && !RenderingState.ambientAnimations
        onRunningChanged: if (!running) label.scrollX = 0
        loops: Animation.Infinite
        PauseAnimation { duration: 2400 }
        NumberAnimation {
            target: label
            property: "scrollX"
            from: 0
            to: -label.period
            duration: Math.max(1, 1000 * label.period / label.speed)
        }
    }
}
