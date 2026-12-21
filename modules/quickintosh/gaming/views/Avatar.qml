pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: avatar
    required property url photo
    property string stateLabel: "online"
    property bool status: true
    property real size: 64
    property color rim: "#0d1118"
    width: size
    height: size
    Cover {file:avatar.photo;width:avatar.size;corner:width/2}
    Rectangle {
        width:Math.max(15,Math.min(29,avatar.size*.27));height:width
        radius:width/2
        anchors.right:parent.right
        anchors.bottom:parent.bottom
        anchors.margins:avatar.size*.08-width*.13
        visible:avatar.status
        color:avatar.stateLabel==="online"?"#6de6a5":avatar.stateLabel==="busy"?"#ff785e":avatar.stateLabel==="away"?"#f6ce69":"#797f8d"
        border.width:width>21?3:2;border.color:avatar.rim
        Rectangle {
            visible:avatar.stateLabel==="busy"
            width:parent.width*.44;height:2;radius:1;color:"#1b1515"
            anchors.centerIn:parent
        }
    }
}
