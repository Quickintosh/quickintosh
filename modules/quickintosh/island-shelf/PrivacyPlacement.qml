import QtQuick
Item {
    id: root
    property bool active: false
    property real insideX: 0
    property real outsideX: 0
    property real insideY: 0
    property real outsideY: 0
    property real departure: active ? 1 : 0
    readonly property real dotX: insideX + (outsideX - insideX) * departure
    readonly property real dotY: insideY + (outsideY - insideY) * departure
    Behavior on departure { NumberAnimation { duration: 320; easing.type: Easing.InOutCubic } }
}
