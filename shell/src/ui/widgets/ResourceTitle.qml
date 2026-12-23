import QtQuick
import Quickshell
import qs.services

Row {
    id: root

    property var look: null
    property string title: I18n.tr("")
    property color tint: "#30d158"
    property bool showTime: false

    spacing: 6

    SystemClock {
        id: clock
        precision: SystemClock.Minutes
    }

    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: 14
        height: 10
        radius: 3
        color: root.tint
    }

    Text {
        anchors.verticalCenter: parent.verticalCenter
        text: root.title
        color: root.look ? root.look.primary : "#ffffff"
        font.pixelSize: 13
        font.weight: Font.Bold
        font.family: "SF Pro Text"
        renderType: Text.NativeRendering
    }

    readonly property string updated: "Updated " + I18n.date(clock.date, "hh:mm")
}
