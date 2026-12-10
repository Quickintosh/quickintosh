import QtQuick
import qs.services

Rectangle {
    property bool active: false
    anchors.fill: parent
    radius: height / 2
    color: MenuBarMetrics.selectedFill
    visible: active
    z: -1
}
