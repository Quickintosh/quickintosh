pragma ComponentBehavior: Bound
import QtQuick

Column {
    id: card
    required property var ui
    property bool small:false
    property int selected:0
    property int maxRows:small?4:5
    property var items:[
        ["Shutter Bug","Esgote o filme da câmera.","13,4%","Shutter",true],
        ["Love Turts","Adote uma tartaruga.","25,3%","Love",true],
        ["Bee Plot","Leve uma picada de abelha.","46,4%","Bee",true],
        ["The Life and Times of Raccoon Carter","Encontre um guaxinim.","11,6%","The",false],
        ["Conquista oculta","Revele os detalhes para ver a dica.","","",false]
    ]
    spacing:small?18:21
    Repeater {
        model:card.items.slice(0,card.maxRows)
        Item {
            id: line
            required property int index
            required property var modelData
            width:card.width;height:card.small?78:87
            readonly property bool achieved:modelData[4]
            Rectangle {
                anchors.fill:parent;anchors.margins:-8;anchors.leftMargin:-15;anchors.rightMargin:-15
                visible:line.index===card.selected
                radius:18;border.width:2;border.color:"white";color:"#1dffffff"
            }
            Cover {
                file:card.ui.resourcesModel.music[line.modelData[3]]||""
                width:card.small?61:72;corner:13;anchors.verticalCenter:parent.verticalCenter
                visible:!!line.modelData[3];opacity:line.achieved?1:.62
            }
            Rectangle {
                visible:!line.modelData[3]
                width:card.small?61:72;height:width;radius:13;color:"#10ffffff"
                anchors.verticalCenter:parent.verticalCenter
                Symbol {name:"lock-keyhole";size:26;color:"#c5c9d4";anchors.centerIn:parent}
            }
            Column {
                anchors.verticalCenter:parent.verticalCenter
                x:card.small?79:99
                width:parent.width-x-(card.small?59:115);spacing:6
                ConsoleText {text:line.modelData[0];width:parent.width;px:card.small?21:23;weight:Font.DemiBold}
                ConsoleText {text:line.modelData[1];width:parent.width;px:card.small?17:19;color:"#c6ccd8"}
            }
            Row {
                anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;spacing:14
                ConsoleText {
                    visible:!card.small
                    text:line.modelData[2];px:18;color:"#d0d4db";anchors.verticalCenter:parent.verticalCenter
                }
                Symbol {name:line.achieved?"trophy":"lock-keyhole";size:24;color:line.achieved?"#ffd89b":"#939cae"}
            }
        }
    }
}
