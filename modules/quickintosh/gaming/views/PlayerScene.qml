pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: body
    readonly property var ui: parent.context
    readonly property var covers: ui.resourcesModel.music
    readonly property bool queue: ui.page==="queue"
    Item {
        visible:body.ui.page==="player"
        x:body.ui.side
        y:parent.height-465
        width:parent.width-2*x
        height:265
        Cover {
            id: album
            file:body.covers.midnight
            width:247;corner:19
            anchors.bottom:parent.bottom
        }
        Item {
            x:282;width:Math.min(582,parent.width*.43)
            height:album.height
            anchors.bottom:parent.bottom
            Row {
                spacing:10
                Symbol {name:"audio-lines";size:22;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"Tocando agora";px:19;color:"#eeeef4"}
            }
            ConsoleText {
                text:"Midnight City";y:27;px:53;weight:Font.DemiBold
                font.letterSpacing:-1.3
            }
            ConsoleText {y:94;text:"M83  ·  Hurry Up, We’re Dreaming";px:22;color:"#d7d8df"}
            PlayBar {y:134;width:parent.width}
            PlayerKeys {y:184;dense:true;anchors.horizontalCenter:parent.horizontalCenter}
        }
        Item {
            width:394;anchors.right:parent.right;y:45;height:220
            Row {
                spacing:11
                Symbol {name:"list-music";size:23;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"A seguir";px:22;weight:Font.DemiBold}
                Symbol {name:"chevron-right";size:21;anchors.verticalCenter:parent.verticalCenter;color:"#c6c9cf"}
            }
            Column {
                y:47
                spacing:20
                Repeater {
                    model:body.ui.songs.slice(1,3)
                    delegate: Row {
                        id: next
                        required property var modelData
                        spacing:16
                        Cover {file:body.covers[next.modelData[2]];width:61;corner:10}
                        Column {
                            anchors.verticalCenter:parent.verticalCenter
                            spacing:4
                            ConsoleText {text:next.modelData[0];px:21;weight:Font.DemiBold;width:316}
                            ConsoleText {text:next.modelData[1];px:17;color:body.ui.secondary}
                        }
                    }
                }
            }
        }
    }
    Item {
        visible:body.queue
        anchors.fill:parent
        Item {
            x:body.ui.side;y:parent.height-320
            width:640
            height:160
            Cover {file:body.covers.midnight;width:158;corner:17}
            Column {
                x:187
                spacing:5
                Row {
                    spacing:9
                    Symbol {name:"audio-lines";size:20;anchors.verticalCenter:parent.verticalCenter}
                    ConsoleText {text:"Tocando agora";px:18}
                }
                ConsoleText {text:"Midnight City";px:44;weight:Font.DemiBold}
                ConsoleText {text:"M83";px:22;color:body.ui.secondary}
                PlayBar {width:404;compact:true}
            }
        }
        Column {
            x:parent.width-body.ui.side-518
            y:145
            spacing:21
            Item {
                width:518;height:66
                ConsoleText {text:"Fila de reprodução";px:41;weight:Font.DemiBold}
                ConsoleText {text:"5 músicas";px:18;color:body.ui.secondary;anchors.right:parent.right;y:18}
            }
            Repeater {
                model:body.ui.songs.slice(1)
                Item {
                    id: track
                    required property var modelData
                    required property int index
                    width:518;height:80
                    Rectangle {
                        anchors.fill:parent;anchors.margins:-12
                        anchors.leftMargin:-18;anchors.rightMargin:-18
                        radius:19
                        visible:track.index===body.ui.itemIndex
                        color:"#1fffffff";border.color:"#f3f5fa";border.width:2
                    }
                    Cover {file:body.covers[track.modelData[2]];width:70;corner:10;anchors.verticalCenter:parent.verticalCenter}
                    Column {
                        anchors.verticalCenter:parent.verticalCenter
                        x:90;spacing:6
                        ConsoleText {text:track.modelData[0];px:22;weight:Font.DemiBold;width:345}
                        ConsoleText {text:track.modelData[1];px:18;color:body.ui.secondary}
                    }
                    ConsoleText {
                        text:track.modelData[3];px:18;color:body.ui.secondary
                        anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
                    }
                }
            }
        }
        Row {
            spacing:35
            x:body.ui.side;y:parent.height-85
            PadKey {key:"X";caption:"Mover"}
            PadKey {key:"Y";caption:"Remover da fila"}
        }
        Row {
            spacing:35
            anchors.right:parent.right;anchors.rightMargin:body.ui.side;y:parent.height-85
            PadKey {key:"B";caption:"Voltar"}
            PadKey {key:"A";caption:"Ouvir agora"}
        }
    }
}
