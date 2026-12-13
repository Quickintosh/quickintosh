import QtQuick
import qs.services

Rectangle {
    id: badge
    signal activated()
    property bool removeOnly: false
    z: 100
    required property bool added
    required property bool hovered
    property string symbolName: ""
    anchors.top: parent.top
    anchors.right: removeOnly ? undefined : parent.right
    anchors.left: removeOnly ? parent.left : undefined
    anchors.leftMargin: 3
    anchors.topMargin: removeOnly ? 3 : -4
    anchors.rightMargin: -4
    width: 22
    height: 22
    radius: 11
    antialiasing: true
    color: added ? (Theme.isLight ? "#7d7d85" : "#57575b") : Theme.accent
    opacity: added || hovered || hit.containsMouse ? 1 : 0
    visible: opacity > 0
    Behavior on opacity {
        NumberAnimation { duration: ShellMotion.duration(110); easing.type: Easing.OutCubic }
    }
    GalleryPngIcon {
        objectName: badge.symbolName
        anchors.centerIn: parent
        size: 16
        iconName: badge.removeOnly ? "minus" : badge.added ? "check" : "plus"
        foreground: "white"
    }
    MouseArea {
        id: hit
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: badge.activated()
    }
}
