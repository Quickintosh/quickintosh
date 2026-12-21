pragma ComponentBehavior: Bound
import QtQuick
import "CaptureFlow.js" as Capture

Rectangle {
    id:clock
    required property var stateModel
    readonly property bool paused:stateModel.record==="paused"
    height:49
    width:counter.width+42
    radius:25
    color:"#e3090c13"
    border.color:"#32ffffff"
    Row {
        id:counter
        anchors.centerIn:parent
        spacing:12
        Rectangle {
            visible:!clock.paused
            anchors.verticalCenter:parent.verticalCenter
            width:14;height:14;radius:7
            color:"#ff5658"
        }
        Symbol {
            visible:clock.paused
            anchors.verticalCenter:parent.verticalCenter
            name:"pause";size:18;color:"#ffdb97"
        }
        ConsoleText {
            px:19;weight:Font.DemiBold
            font.features:({"tnum":1})
            text:Capture.time(Capture.duration(clock.stateModel))
            color:clock.paused?"#ffe3ae":"#ffffff"
        }
    }
}
