import QtQuick

Rectangle {
    property int space: 7
    property real corner: 17
    property bool tint: false
    anchors.fill: parent
    anchors.margins: -space
    radius: corner+space
    color: tint?"#18ffffff":"transparent"
    border.color: "#f5f8ff"
    border.width: 3
    z: 5
}
