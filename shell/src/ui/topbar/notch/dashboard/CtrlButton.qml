import QtQuick

TintedIcon {
    id: control
    property bool active: true
    signal clicked()
    tint: active ? "white" : "#4a4a4a"

    MouseArea {
        anchors { fill: parent; margins: -6 }
        cursorShape: Qt.PointingHandCursor
        enabled: control.active
        onClicked: control.clicked()
    }
}
