pragma ComponentBehavior: Bound
import QtQuick

Rectangle {
    id: button
    property string title: ""
    property string icon: ""
    property bool primary: false
    property bool active: false
    property bool ring: false
    property bool mini: false
    property color ink: primary?"#11151f":"#f6f7fa"
    height: mini?48:62
    width: title?line.implicitWidth+(mini?39:60):height
    radius: height/2
    color: primary?"#f7f8fa":active?"#30ffffff":"#1effffff"
    Behavior on color { enabled:button.Window.window?.motionEnabled ?? false;ColorAnimation {duration:130} }
    border.color: primary?"transparent":active?"#70ffffff":"#29ffffff"
    Accessible.role: Accessible.Button
    Accessible.name: title || icon
    Rectangle {
        visible:button.ring
        anchors.fill:parent
        anchors.margins:-5
        radius:height/2
        border.width:2
        border.color:"white"
        color:"transparent"
    }
    Row {
        id: line
        anchors.centerIn: parent
        spacing: 12
        Symbol {
            visible: !!button.icon
            name: button.icon
            color: button.ink
            size: button.mini ? 20 : 25
            anchors.verticalCenter:parent.verticalCenter
        }
        ConsoleText {
            visible: !!button.title
            text: button.title
            color: button.ink
            px:button.mini?18:22
            weight:Font.DemiBold
            anchors.verticalCenter:parent.verticalCenter
        }
    }
}
