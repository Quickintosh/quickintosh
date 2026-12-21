pragma ComponentBehavior: Bound
import QtQuick

Row {
    id: root
    required property string key
    property string caption: ""
    property real scaleBy: 1
    property bool subtle: false
    spacing: 10*scaleBy
    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: (root.key.length>1 ? 38:27)*root.scaleBy
        height: (root.key.length>1 ? 22:27)*root.scaleBy
        color: root.subtle ? "#24ffffff" : "#f6f7fc"
        radius: root.key.length>1 ? 7*root.scaleBy:height/2
        ControllerGlyph {
            anchors.fill: parent
            pixels: (root.key.length>1?14:18)*root.scaleBy
            text: root.key
            color: root.subtle ? "white" : "#0a0d13"
        }
    }
    ConsoleText {
        anchors.verticalCenter: parent.verticalCenter
        text: root.caption
        visible: !!root.caption
        px: 18*root.scaleBy
        color: "#eef1f6"
    }
}
