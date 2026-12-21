pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: root
    readonly property var store: parent.context
    readonly property var ui: store.ui
    readonly property bool owned: store.owned
    readonly property var entries: [
        ["Steam","Sua biblioteca", "15 GB", "library-big"],
        ["Acervo pessoal","Download direto  ·  HTTPS",owned?"12,8 GB":"3,7 GB","arrow-down-to-line"],
        ["Arquivo de jogos","BitTorrent  ·  Magnet",owned?"13,1 GB":"3,9 GB","network"]
    ]
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#75080a10"}
            GradientStop {position:.368;color:"#5f080a10"}
            GradientStop {position:.608;color:"#eb0a0e16"}
            GradientStop {position:1;color:"#ff090c12"}
        }
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:.85;color:"#00090c12"}
            GradientStop {position:1;color:"#ff090c12"}
        }
    }
    Item {
        x:parent.width-root.ui.side-526
        y:145
        width:526
        ConsoleText {text:"Onde baixar";px:44;weight:Font.DemiBold}
        ConsoleText {y:65;text:root.store.title.title;px:23;color:root.ui.secondary}
        Column {
            y:145
            spacing:25
            Repeater {
                model:root.entries.slice(root.owned?0:1)
                Item {
                    id: place
                    required property var modelData
                    required property int index
                    width:526;height:96
                    TapHandler {onTapped:root.ui.command("row",place.index)}
                    Rectangle {
                        visible:place.index===root.ui.itemIndex
                        anchors.fill:parent;anchors.margins:-12
                        anchors.leftMargin:-18;anchors.rightMargin:-18
                        color:"#20ffffff";border.color:"#f6f8fa";border.width:2;radius:20
                    }
                    Rectangle {
                        width:60;height:60;radius:30;color:"#18ffffff"
                        anchors.verticalCenter:parent.verticalCenter
                        Symbol {name:place.modelData[3];anchors.centerIn:parent;size:28}
                    }
                    Column {
                        anchors.verticalCenter:parent.verticalCenter
                        x:80;spacing:6
                        ConsoleText {text:place.modelData[0];px:25;weight:Font.DemiBold}
                        ConsoleText {text:place.modelData[1];px:18;color:root.ui.secondary}
                    }
                    ConsoleText {text:place.modelData[2];px:20;anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter}
                }
            }
            Rectangle {width:526;height:1;color:"#35ffffff"}
            Item {
                width:526;height:64
                Symbol {name:"hard-drive";size:26;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"SSD interno";x:44;px:21;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"218 GB livres";px:19;color:root.ui.secondary;anchors.right:parent.right;anchors.rightMargin:32;anchors.verticalCenter:parent.verticalCenter}
                Symbol {name:"chevron-right";size:21;anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter}
            }
        }
    }
    ConsoleFooter {
        ui:root.ui
        extra:[["Y","Gerenciar fontes"]]
        actions:[["B","Voltar"],["A","Baixar"]]
    }
}
