pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: running
    required property var game
    property var rest: []
    property bool selected: false
    property bool compact: false
    property string duration: ""
    readonly property string label: game?.title || ""
    width:compact?350:540
    height:compact?56:82
    Accessible.role: Accessible.Button
    Accessible.name: label + ". Em execução. " + (rest.length ? "Mais " + rest.length + ". Ver jogos abertos" : "Ver partida")
    Accessible.focused: selected
    Row {
        anchors.verticalCenter:parent.verticalCenter
        spacing:running.compact?14:19
        Item {
            id: thumb
            readonly property int behind:Math.min(2,running.rest.length)
            width:(running.compact?74:130)+behind*12
            height:running.compact?50:78
            anchors.verticalCenter:parent.verticalCenter
            Repeater {
                model:thumb.behind+1
                delegate: Cover {
                    id: front
                    required property int index
                    readonly property int depth:thumb.behind-index
                    x:depth*12
                    y:-depth*4
                    rotation:depth*4
                    width:running.compact?74:130
                    height:thumb.height
                    corner:running.compact?11:15
                    file:(depth?running.rest[depth-1]:running.game)?.capsule || ""
                    Rectangle {
                        anchors.fill:parent;radius:parent.corner;border.color:"#54ffffff"
                        color:front.depth?"#4a080911":"transparent"
                    }
                }
            }
        }
        Column {
            anchors.verticalCenter:parent.verticalCenter
            spacing:running.compact?3:6
            Row {
                spacing:10
                ConsoleText {
                    text:running.label;px:running.compact?21:32;weight:Font.DemiBold
                    width:Math.min(implicitWidth,running.width-thumb.width-24-(count.visible?count.width+10:0))
                    anchors.verticalCenter:parent.verticalCenter
                }
                Rectangle {
                    id:count
                    visible:running.rest.length>0
                    height:27;width:more.implicitWidth+17;radius:14
                    color:"#2effffff";border.color:"#47ffffff"
                    anchors.verticalCenter:parent.verticalCenter
                    ConsoleText {id:more;anchors.centerIn:parent;text:"+"+running.rest.length;px:17;weight:Font.Bold}
                }
            }
            Row {
                spacing:9
                Rectangle {width:10;height:10;radius:5;color:"#8af1b8";anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"Em execução"+(running.duration?"   ·   "+running.duration:"");px:running.compact?17:20;color:"#eef2f7"}
            }
        }
    }
    FocusFrame {visible:running.selected;corner:15;space:8;tint:true}
}
