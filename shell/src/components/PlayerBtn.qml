pragma ComponentBehavior: Bound
import qs.services
import QtQuick
import QtQuick.Effects

Item {
    id: b
    property bool dark: true
    property bool hasPlayer: true
    property bool locked: false
    property string fam: "SF Pro Text"
    property string kind: "play"
    property color col: "white"
    property real gw: 30
    property real gh: 30
    property bool on: false
    property bool enabledBtn: true
    property string badge: ""
    property bool idleFill: false
    signal clicked()

    readonly property bool available: hasPlayer && enabledBtn
    property bool alternate: false
    property real blend: 1
    property real recoil: 0
    property int direction: 0

    onKindChanged: {
        const incoming = alternate ? first : second
        incoming.kind = kind
        alternate = !alternate
        change.restart()
    }

    NumberAnimation {
        id: change
        target: b
        property: "blend"
        from: 0
        to: 1
        duration: ShellMotion.duration(340)
        easing.type: Easing.OutCubic
    }
    SequentialAnimation {
        id: bounce
        NumberAnimation {
            target: b
            property: "recoil"
            to: 1
            duration: ShellMotion.duration(110)
            easing.type: Easing.OutQuad
        }
        NumberAnimation {
            target: b
            property: "recoil"
            to: 0
            duration: ShellMotion.duration(300)
            easing.type: Easing.OutCubic
        }
    }

    opacity: available ? (pointer.pressed ? 0.6 : 1) : 0.4
    scale: pointer.pressed ? 0.86 : 1
    Behavior on scale {
        NumberAnimation { duration: ShellMotion.duration(180); easing.type: Easing.OutBack }
    }
    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height)
        height: width
        radius: width * 0.5
        visible: b.idleFill || b.on
        color: b.dark ? Qt.rgba(1, 1, 1, b.on ? 0.14 : 0.07)
                      : Qt.rgba(0, 0, 0, b.on ? 0.10 : 0.05)
        Behavior on color { ColorAnimation { duration: ShellMotion.duration(200) } }
    }

    component Face: PlayerGlyph {
        id: face
        required property bool secondary
        readonly property real weight: b.alternate === secondary ? b.blend : 1 - b.blend
        width: b.gw
        height: b.gh
        x: b.direction * b.recoil * width * 0.14
        kind: b.kind
        col: b.col
        visible: weight > 0.01
        opacity: weight
        scale: 0.7 + 0.3 * weight
        layer.enabled: visible
        layer.effect: MultiEffect {
            blurEnabled: true
            blurMax: 24
            blur: Math.min(1, (1 - face.weight) * 0.9 + b.recoil * 0.45)
        }
    }
    Item {
        anchors.centerIn: parent
        width: b.gw
        height: b.gh
        Face { id: first; secondary: false }
        Face { id: second; secondary: true }
    }
    Text {
        anchors.centerIn: parent
        visible: text.length > 0
        text: b.badge
        color: b.col
        font {
            family: b.fam
            pixelSize: b.gh * 0.42
            weight: Font.Bold
        }
    }
    MouseArea {
        id: pointer
        anchors.fill: parent
        enabled: b.available && !b.locked
        onClicked: {
            if (b.kind === "prev" || b.kind === "next") {
                b.direction = b.kind === "prev" ? -1 : 1
                bounce.restart()
            }
            b.clicked()
        }
    }
}
