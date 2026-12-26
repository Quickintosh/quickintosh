import QtQuick
import qs.services

// The password input is a capsule. Its centre line and the pointer are
// expressed in logical pixels, independent of the output's scale factor.
Item {
    id: field
    required property point at
    required property bool hovered
    required property real boost
    required property real cornerR
    property real amount: hovered ? boost : 0
    anchors.fill: parent
    visible: amount > 0.005

    Behavior on amount {
        NumberAnimation {
            easing.type: Easing.OutQuint
            duration: ShellMotion.duration(320)
        }
    }

    ShaderEffect {
        readonly property real inset: 14
        anchors.fill: parent
        anchors.margins: -inset
        fragmentShader: Qt.resolvedUrl("contourglow.frag.qsb")
        readonly property vector2d extent: Qt.vector2d(width, height)
        readonly property vector2d pointer: Qt.vector2d(field.at.x + inset, field.at.y + inset)
        readonly property real halfLine: Math.max(0, field.width * 0.5 - field.cornerR)
        readonly property real radius: field.cornerR
        readonly property real reach: Math.max(40, height * 0.9)
        readonly property real strength: field.amount
    }
}
