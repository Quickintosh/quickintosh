import QtQuick
import qs.services

Rectangle {
    id: track
    required property var owner
    property color accent: Theme.accent
    property real progress: owner.visualPosition
    property bool interacting: owner.down
    property bool focused: owner.visualFocus
    implicitWidth: 46
    implicitHeight: 21
    y: (owner.height - height) / 2
    radius: height / 2
    antialiasing: true
    color: progress >= 0.5 ? accent : Theme.isLight ? "#c7c7ca" : "#353538"
    opacity: owner.enabled ? 1 : 0.45
    border.width: focused ? 2 : 0
    border.color: Theme.textPrimary
    Behavior on color { ColorAnimation { duration: ShellMotion.duration(135) } }
    Rectangle {
        readonly property real inset: track.interacting ? -1 : 1.5
        width: Math.min(track.width * 0.75, track.height * (track.interacting ? 1.62 : 1.32))
        height: track.height - 2 * inset
        radius: height / 2
        anchors.verticalCenter: parent.verticalCenter
        x: inset + (track.width - width - 2 * inset) * track.progress
        color: track.interacting ? "#63ffffff" : "white"
        border.width: track.interacting ? 1.3 : 0.5
        border.color: track.interacting ? "#eeffffff" : "#24000000"
        Behavior on x {
            enabled: !track.interacting
            NumberAnimation { duration: ShellMotion.duration(220); easing.type: Easing.OutBack; easing.overshoot: 0.75 }
        }
        Behavior on width { NumberAnimation { duration: ShellMotion.duration(130); easing.type: Easing.OutCubic } }
        Behavior on height { NumberAnimation { duration: ShellMotion.duration(130); easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: ShellMotion.duration(105) } }
    }
}
