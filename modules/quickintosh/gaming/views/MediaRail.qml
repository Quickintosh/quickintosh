pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: rail
    required property var ui
    required property var items
    property int selected:0
    property string heading:""
    property int columns:4
    property bool detail:false
    property bool labels:true
    property int gap:26
    readonly property real cardWidth:(width-gap*(columns-1))/columns
    readonly property real cardHeight:cardWidth*.54
    implicitHeight:cardHeight+(heading?60:0)+(labels?detail?81:43:0)
    ConsoleText {visible:!!rail.heading;text:rail.heading;px:28;weight:Font.DemiBold}
    Row {
        spacing:rail.gap;y:rail.heading?59:0
        Repeater {
            model:rail.items
            Item {
                id:card
                required property var modelData
                required property int index
                readonly property bool chosen:rail.selected===index
                width:rail.cardWidth;height:rail.cardHeight
                Accessible.name:modelData.slice(1,4).filter(Boolean).join(". ")
                Accessible.role:Accessible.Button
                Accessible.focused:chosen
                Accessible.onPressAction:rail.ui.command("media",card.index)
                Cover {file:card.modelData[0];width:parent.width;height:parent.height;corner:17}
                Rectangle {
                    visible:!!card.modelData[3];radius:12
                    anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.margins:12
                    color:"#e5090c15";height:31;width:badge.implicitWidth+20
                    Row {
                        id:badge;spacing:7;anchors.centerIn:parent
                        Symbol {name:"play";size:15;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:card.modelData[3]||"";px:16;weight:Font.DemiBold}
                    }
                }
                FocusFrame {visible:card.chosen}
                Column {
                    visible:rail.labels
                    y:parent.height+18;spacing:5
                    ConsoleText {text:card.modelData[1]||"";width:card.width;px:21;weight:Font.DemiBold}
                    ConsoleText {visible:rail.detail;text:card.modelData[2]||"";width:card.width;px:17;color:"#c8cfda"}
                }
                TapHandler {onTapped:rail.ui.command("media",card.index)}
            }
        }
    }
}
