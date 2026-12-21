pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: alerts
    readonly property var ui: parent.context
    readonly property var art: ui.art
    readonly property var files: ui.resourcesModel.music
    readonly property bool detail: ui.page==="alert"
    readonly property var events: [
        ["trophy","trophy","Conquista desbloqueada","Shutter Bug","Firewatch",files.Shutter,"Agora","#ffda91"],
        ["message","message-circle","Nova mensagem","Lia Martins","Bora jogar mais uma?",art["683320"].banner,"2 min","#b0d7ff"],
        ["installed","circle-check","Download concluído","Jusant","Pronto para jogar",art["1977170"].banner,"8 min","#8ee3bd"],
        ["invite","users-round","Convite para jogar","Rafa enviou um convite","Forza Horizon 5",art["1551360"].banner,"13 min","#a2c6ff"],
        ["nowPlaying","audio-lines","Tocando agora","Midnight City","M83",files.midnight,"18 min","#f0b7da"],
        ["quiet","moon","Não Perturbe","Avisos silenciados","Até o fim da partida","","25 min","#c8cafe"]
    ]
    readonly property var current: events.find(row=>row[0]===ui.page) || events[0]
    readonly property bool achievement: current[0]==="trophy"
    component Tile: Item {
        id: tile
        required property var row
        readonly property bool round: row[0]==="message"
        Cover {visible:!!tile.row[5];width:tile.width;corner:tile.round?width/2:13;file:tile.row[5]||""}
        Rectangle {
            width: tile.row[5]?32:tile.width
            height:width;radius:width/2
            anchors.right:parent.right;anchors.bottom:parent.bottom
            anchors.margins:tile.row[5]?-5:0
            color:tile.row[5]?tile.row[7]:"#22ffffff"
            border.color:tile.row[5]?"#171822":"transparent"
            border.width:2
            Symbol {
                name:tile.row[1]
                size:tile.row[5]?17:30
                anchors.centerIn:parent
                color:tile.row[5]?"#17151b":tile.row[7]
            }
        }
    }
    Item {
        id: banner
        visible:alerts.ui.popup
        width:Math.min(495,Math.max(374,words.implicitWidth+153))
        height:110
        x:parent.width-width-52
        y:43
        Rectangle {
            anchors.fill:parent
            radius:29
            color:"#f00a0c13"
            border.color:"#28ffffff"
            gradient:Gradient {
                orientation:Gradient.Horizontal
                GradientStop {position:0;color:alerts.achievement?"#f32e271f":"#f01d212d"}
                GradientStop {position:.51;color:"#f20c0e15"}
                GradientStop {position:1;color:"#f807090f"}
            }
        }
        Tile {x:22;width:66;height:width;anchors.verticalCenter:parent.verticalCenter;row:alerts.current}
        Column {
            id:words
            x:114
            spacing:5
            anchors.verticalCenter:parent.verticalCenter
            ConsoleText {
                text:alerts.current[0]==="message"?"Mensagem de "+alerts.current[3]:alerts.current[2]
                color:alerts.current[7]
                px:17;weight:Font.DemiBold
            }
            ConsoleText {
                text:alerts.current[0]==="message"?"Abrir conversa":alerts.current[3]
                px:26;weight:Font.DemiBold
            }
        }
    }
    Item {
        visible:!alerts.ui.popup
        width:520
        x:parent.width-alerts.ui.side-width
        y:144
        ConsoleText {text:alerts.detail?"Conquista":"Notificações";px:43;weight:Font.DemiBold}
        Symbol {
            name:"moon";size:26
            anchors.right:parent.right
            y:13
            visible:!alerts.detail
        }
        Column {
            visible:!alerts.detail
            spacing:15;y:90
            Repeater {
                model:alerts.events
                Item {
                    id: entry
                    required property var modelData
                    required property int index
                    width:520;height:83
                    Rectangle {
                        visible:entry.index===alerts.ui.itemIndex
                        anchors.fill:parent;anchors.margins:-8
                        anchors.leftMargin:-17;anchors.rightMargin:-17
                        color:"#1cffffff";border.color:"#f3f6fb";border.width:2;radius:20
                    }
                    Tile {
                        width:60;height:60;row:entry.modelData
                        anchors.verticalCenter:parent.verticalCenter
                    }
                    Column {
                        x:88
                        spacing:6
                        anchors.verticalCenter:parent.verticalCenter
                        ConsoleText {text:entry.modelData[3];weight:Font.DemiBold;px:23;width:329}
                        ConsoleText {
                            text:entry.index===0?"Conquista  ·  Firewatch":entry.index===1?"Nova mensagem":entry.modelData[4]
                            color:alerts.ui.secondary;px:18;width:345
                        }
                    }
                    ConsoleText {text:entry.modelData[6];anchors.right:parent.right;y:15;px:17;color:alerts.ui.secondary}
                }
            }
        }
        Column {
            y:98;visible:alerts.detail;spacing:17
            Cover {file:alerts.files.Shutter;width:138;corner:25}
            ConsoleText {text:"Shutter Bug";px:41;weight:Font.DemiBold}
            ConsoleText {text:"Use todas as fotos da câmera descartável.";px:22;color:alerts.ui.secondary}
            Row {
                spacing:10
                Symbol {name:"trophy";size:24;color:"#ffda91"}
                ConsoleText {text:"13,4% dos jogadores";px:20;color:"#ffda91"}
            }
            Item {width:1;height:26}
            ConsoleText {text:"Progresso em Firewatch";px:22}
            PlayBar {width:512;progress:.6;tone:"#ffda91";elapsed:"6 de 10 conquistas";total:"60%"}
            Item {width:1;height:18}
            Rectangle {
                radius:30;color:"#f6f7fb";width:273;height:60
                ConsoleText {anchors.centerIn:parent;text:"Ver todas as conquistas";px:20;color:"#10131c";weight:Font.DemiBold}
            }
        }
    }
    Row {
        visible:!alerts.ui.popup && !alerts.detail
        x:alerts.ui.side;y:parent.height-84;spacing:33
        PadKey {key:"X";caption:"Dispensar"}
        PadKey {key:"Y";caption:"Não Perturbe"}
    }
    Row {
        visible:!alerts.ui.popup
        anchors.right:parent.right;anchors.rightMargin:alerts.ui.side
        y:parent.height-84;spacing:33
        PadKey {key:"B";caption:"Voltar"}
        PadKey {key:"A";caption:alerts.detail?"Selecionar":"Abrir"}
    }
}
