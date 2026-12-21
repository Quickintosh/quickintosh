pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: chat
    readonly property var social: parent.context
    readonly property var ui:social.ui
    readonly property var person:social.friends[0]
    readonly property bool quick:social.page==="quickReply"
    readonly property bool compose:["group","messages","party"].includes(social.page)
    readonly property bool voice:social.page==="voice"
    readonly property bool write:social.page==="chatWrite"
    readonly property var messages:[
        ["Terminou aquela trilha?","21:36",false],
        ["Sim! Olha a vista lá de cima.","21:38",true],
        ["","21:38",true],
        ["Que lugar lindo!","21:46",false],
        [person[5],"21:47",false]
    ]
    Item {
        id:convo
        visible:!chat.compose
        width:520
        x:chat.write ? chat.ui.side : parent.width-chat.ui.side-width
        y:147
        Row {
            spacing:17
            Avatar {photo:chat.person[2];size:70}
            Column {
                spacing:4
                anchors.verticalCenter:parent.verticalCenter
                ConsoleText {text:chat.person[0];px:29;weight:Font.DemiBold}
                ConsoleText {text:chat.person[3];px:18;color:"#c6cbd7"}
            }
        }
        Row {
            anchors.right:parent.right;y:9;spacing:15
            ConsoleAction {icon:"headset";mini:true;active:chat.voice}
            ConsoleAction {icon:"ellipsis";mini:true}
        }
        Rectangle {y:96;width:parent.width;height:1;color:"#28ffffff"}
        Column {
            visible:!chat.voice&&!chat.quick
            y:119;spacing:10
            Repeater {
                model:chat.messages
                Item {
                    id: msg
                    required property var modelData
                    required property int index
                    readonly property bool fromMe:modelData[2]
                    readonly property bool photo: !modelData[0]
                    width:convo.width
                    height:photo?136:55
                    Rectangle {
                        visible:!msg.photo
                        anchors.verticalCenter:parent.verticalCenter
                        x:msg.fromMe?parent.width-width:0
                        color:msg.fromMe?"#e9ebf0":"#1dffffff"
                        width:words.implicitWidth+36;height:51;radius:22
                        topLeftRadius:msg.index===4?6:radius
                        bottomRightRadius:msg.index===1?6:radius
                        ConsoleText {
                            id:words
                            anchors.centerIn:parent
                            text:msg.modelData[0];px:19
                            color:msg.fromMe?"#141620":"#f4f6fb"
                        }
                    }
                    Cover {
                        visible:msg.photo
                        file:chat.social.art["1977170"].still2
                        width:235;height:132;corner:17
                        anchors.right:parent.right
                    }
                }
            }
        }
        ConsoleText {text:"21:47";px:16;color:chat.ui.muted;y:529;visible:!chat.voice&&!chat.quick}
        Rectangle {
            visible:!chat.voice&&!chat.quick&&!chat.write
            y:579;width:parent.width;height:71;radius:24
            color:"#23ffffff";border.color:"#f7f9ff";border.width:2
            Symbol {x:19;name:"keyboard";size:25;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:chat.write?"Te chamo já!":"Escrever mensagem";px:20;x:62;color:chat.write?"white":"#cbd0db";anchors.verticalCenter:parent.verticalCenter}
            Symbol {name:"send-horizontal";size:25;anchors.right:parent.right;anchors.rightMargin:21;anchors.verticalCenter:parent.verticalCenter}
        }
        Column {
            visible:chat.quick
            width:520;y:141;spacing:31
            ConsoleText {text:"Respostas rápidas";px:29;weight:Font.DemiBold}
            StreamList {
                width:parent.width;compact:true;lineHeight:65
                rows:[["check","Combinado!"],["clock-3","Termino em 5 minutos."],["gamepad-2","Vamos jogar?"],["headset","Pode falar agora?"],["message-circle","Já te chamo."],["pencil-line","Editar respostas"]]
            }
        }
        Column {
            visible:chat.voice;y:155;spacing:27
            ConsoleText {text:"Conversa de voz";px:34;weight:Font.DemiBold}
            ConsoleText {text:"2 participantes  ·  12:49";px:20;color:chat.ui.secondary}
            Repeater {
                model:[chat.social.me,chat.person]
                Row {
                    id:talk
                    required property var modelData
                    required property int index
                    spacing:20
                    Avatar {photo:talk.modelData[2];status:false}
                    ConsoleText {text:talk.modelData[0]+(talk.index===0?" (você)":"");px:23;width:353;anchors.verticalCenter:parent.verticalCenter}
                    Symbol {name:talk.index===0?"mic":"audio-lines";color:talk.index===0?"white":"#80e7b1";anchors.verticalCenter:parent.verticalCenter}
                }
            }
            StreamList {width:520;compact:true;rows:[["mic-off","Silenciar microfone","-"],["volume-2","Volume da conversa","76%"],["log-out","Sair da conversa","","","#ffa08d"]]}
        }
    }
    EntryBoard {
        visible:chat.write
        value:"Te chamo já!";selection:"Enviar";icon:"message-circle";accept:"Enviar"
        width:690;x:parent.width-chat.ui.side-width;y:242
    }
    Loader {
        anchors.fill:parent;active:chat.compose
        property var context:chat.social
        source:active?"ConversationList.qml":""
    }
    ConsoleFooter {
        visible:!chat.compose
        ui:chat.ui
        extra:chat.write?[["X","Apagar"],["Y","Espaço"]]:chat.quick?[["Y","Editar"]]:chat.voice?[["X","Silenciar"],["Y","Áudio"]]:[["X","Respostas rápidas"],["Y","Ver perfil"]]
        actions:[["B","Voltar"],["A",chat.voice?"Selecionar":chat.quick||chat.write?"Enviar":"Escrever"]]
    }
}
