pragma ComponentBehavior: Bound
import QtQuick

Row {
    id: transport
    required property var player
    required property real unit
    spacing: unit * 26

    component Zoom: NumberAnimation {
        easing.type: Easing.OutQuint
        duration: 260
    }
    component Command: Item {
        id: button
        required property string symbol
        property bool main: false
        signal activated()

        width: transport.unit * (main ? 38 : 32)
        height: transport.unit * 34
        opacity: enabled ? 1 : 0.35

        Rectangle {
            anchors.centerIn: button
            width: transport.unit * 40
            height: width
            radius: width * 0.5
            color: Qt.rgba(1, 1, 1, hit.pressed ? 0.20 : 0.12)
            scale: hit.containsMouse ? 1 : 0.6
            opacity: hit.containsMouse ? 1 : 0
            Behavior on scale { Zoom {} }
            Behavior on opacity { NumberAnimation { duration: 180 } }
        }
        MorphGlyph {
            anchors.centerIn: button
            kind: button.symbol
            width: transport.unit * (button.main ? 26 : 22)
            height: width
            scale: hit.pressed ? 0.84 : 1
            Behavior on scale { Zoom {} }
        }
        MouseArea {
            id: hit
            anchors.fill: button
            anchors.margins: -4
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: button.activated()
        }
    }

    Command {
        symbol: "prev"
        enabled: !!transport.player?.canGoPrevious
        onActivated: transport.player.previous()
    }
    Command {
        main: true
        symbol: transport.player?.isPlaying ? "pause" : "play"
        enabled: !!transport.player?.canTogglePlaying
        onActivated: transport.player.togglePlaying()
    }
    Command {
        symbol: "next"
        enabled: !!transport.player?.canGoNext
        onActivated: transport.player.next()
    }
}
