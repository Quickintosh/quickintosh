import QtQuick
import QtQuick.Layouts

MouseArea {
    signal activated()
    Layout.fillHeight: true
    Layout.preferredWidth: 168
    cursorShape: Qt.PointingHandCursor
    onClicked: activated()
}
