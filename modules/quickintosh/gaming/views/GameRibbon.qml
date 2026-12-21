pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: root
    required property var ui
    Item {
        x:root.ui.side
        width:parent.width-2*x
        y:parent.height-377
        height:191
        ConsoleText {
            text:root.ui.activeGame?.elapsed==="Agora"?"Em jogo":"Em jogo  ·  "+(root.ui.activeGame?.elapsed || "1 h 24 min")
            px:20
            color:"#d8dbe2"
        }
        ConsoleText {
            y:27
            text:root.ui.label
            px:60
            weight:Font.DemiBold
            font.letterSpacing:-1.8
        }
        Row {
            spacing:14
            y:117
            Rectangle {
                width:205;height:60;radius:30;color:"#f4f6fa"
                Row {
                    anchors.centerIn:parent;spacing:11
                    Symbol {name:"play";size:22;color:"#0a0d16";anchors.verticalCenter:parent.verticalCenter}
                    ConsoleText {text:"Retomar";px:22;weight:Font.DemiBold;color:"#0a0d16";anchors.verticalCenter:parent.verticalCenter}
                }
            }
            Rectangle {
                width:60;height:60;radius:30;color:"#18ffffff";border.color:"#25ffffff"
                Symbol {anchors.centerIn:parent;name:"ellipsis";size:25}
            }
        }
        Row {
            anchors.right:parent.right
            y:92
            spacing:43
            Row {
                spacing:17
                anchors.verticalCenter:parent.verticalCenter
                Cover {file:root.ui.resourcesModel.music.midnight;width:76;corner:12}
                Column {
                    anchors.verticalCenter:parent.verticalCenter
                    spacing:4
                    Row {
                        spacing:10
                        Symbol {name:"audio-lines";size:21;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:"Midnight City";px:24;weight:Font.DemiBold}
                    }
                    ConsoleText {text:"M83";px:19;color:root.ui.secondary}
                }
            }
            Rectangle {height:68;width:1;color:"#39ffffff";anchors.verticalCenter:parent.verticalCenter}
            Column {
                anchors.verticalCenter:parent.verticalCenter
                spacing:9
                Row {
                    spacing:12
                    Symbol {name:"trophy";size:23;color:"#ffe5ad";anchors.verticalCenter:parent.verticalCenter}
                    ConsoleText {text:"Conquistas";px:23;weight:Font.DemiBold}
                    ConsoleText {text:"57 / 89";px:19;color:root.ui.secondary;anchors.verticalCenter:parent.verticalCenter}
                }
                Rectangle {
                    width:239;height:6;radius:3;color:"#40ffffff"
                    Rectangle {width:parent.width*.64;height:parent.height;radius:3;color:"#f1e4cc"}
                }
            }
        }
    }
}
