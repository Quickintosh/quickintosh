pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: social
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property bool socialHome:page==="social"
    readonly property bool panel:ui.sheet
    readonly property bool friendList:page==="friends"
    readonly property bool isFriend:["friendCard","friendGames","friendAwards","block"].includes(page)
    readonly property bool editing:["profileEdit","newProfile","selectProfile","shareProfile","privacy","profileAvatars","profileArt","status","profileRemove"].includes(page)
    readonly property bool connected:page!=="offline"
    readonly property var art:ui.art
    readonly property var friends:[
        ["Lia Martins","@liam",art["683320"].banner,"Jogando GRIS","online","Me avisa quando terminar a corrida?","683320"],
        ["Rafa Lima","@rafal",art["638230"].banner,"Jogando Forza Horizon 5","online","Mais uma volta?","1551360"],
        ["Luna","@luna",art["1382070"].still1,"Disponível","online","Amanhã às oito, então!","1382070"],
        ["Marcos P.","@marcosp",art["1551360"].still2,"Não Perturbe","busy","Mandei a captura.","383870"],
        ["Nina Souza","@ninas",art["384190"].still2,"Ausente","away","Que trilha linda!","384190"],
        ["Theo","@tho",art["753640"].still0,"Offline há 2 h","offline","Até mais.","753640"]
    ]
    readonly property var me:["Pedro","@pedro",art["1977170"].still1,"Jogando Forza Horizon 5","online","","1551360"]
    readonly property var person:isFriend||socialHome||panel?friends[0]:me
    readonly property var picture:editing ? art["1977170"].still0 : isFriend||socialHome?art["683320"].still1:art["1551360"].still2
    readonly property bool profile: ["friendCard","profile"].includes(page)
    readonly property int count:friends.filter(f=>f[4]==="online").length
    Loader {
        active:!social.panel
        anchors.fill:parent
        sourceComponent: Cinema {picture:social.picture;rightEdge:true;end:1;leftEdge:.91;mass:.93}
    }
    Rectangle {
        visible:social.profile
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:.14;color:"#00080a12"}
            GradientStop {position:.425;color:"#53080a12"}
            GradientStop {position:.64;color:"#ad080a12"}
            GradientStop {position:.895;color:"#fb080b12"}
        }
    }
    Rectangle {
        visible:!social.panel && !social.profile
        anchors.fill:parent
        color:social.socialHome?"#49040710":"#97040810"
    }
    ConsoleNav {
        visible:!social.panel
        ui:social.ui;current:4
    }
    Item {
        visible:social.socialHome || social.friendList
        anchors.fill:parent
        Item {
            x:social.ui.side
            y:210
            visible:social.socialHome
            Row {
                spacing:26
                Avatar {photo:social.person[2];size:112}
                Column {
                    anchors.verticalCenter:parent.verticalCenter
                    spacing:8
                    ConsoleText {text:social.person[0];px:51;weight:Font.DemiBold}
                    ConsoleText {text:social.person[1];px:21;color:"#d5d8de"}
                }
            }
            Row {
                y:168;spacing:25
                Cover {file:social.art["683320"].capsule;width:207;height:117;corner:15}
                Column {
                    spacing:6
                    anchors.verticalCenter:parent.verticalCenter
                    ConsoleText {text:"Jogando agora";px:18;color:"#d1d8de"}
                    ConsoleText {text:"GRIS";px:35;weight:Font.DemiBold}
                    Row {
                        spacing:10
                        Symbol {name:"clock-3";size:20;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:"42 min";px:19}
                        ConsoleText {text:" · ";px:19}
                        Symbol {name:"trophy";size:20;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:"8 de 17";px:19}
                    }
                }
            }
            Row {
                y:347;spacing:17
                ConsoleAction {title:"Mensagem";icon:"message-circle";primary:true}
                ConsoleAction {title:"Ver perfil"}
                ConsoleAction {icon:"ellipsis"}
            }
        }
        Item {
            x:parent.width-social.ui.side-520
            y:social.panel ? 145:158
            width:520
            Row {
                spacing:15
                ConsoleText {text:"Amigos";px:42;weight:Font.DemiBold}
                ConsoleText {text:social.count+" disponíveis";px:18;color:"#dcdee4";anchors.verticalCenter:parent.verticalCenter;anchors.verticalCenterOffset:4}
            }
            Row {
                anchors.right:parent.right;spacing:15;y:7
                ConsoleAction {icon:"user-round-plus";mini:true}
                ConsoleAction {icon:"messages-square";mini:true}
            }
            Column {
                y:98;spacing:15
                Repeater {
                    model:social.friends
                    Item {
                        id: peer
                        required property int index
                        required property var modelData
                        width:520;height:81
                        Rectangle {
                            visible:peer.index===social.ui.itemIndex
                            anchors.fill:parent;anchors.leftMargin:-17;anchors.rightMargin:-17;anchors.topMargin:-9;anchors.bottomMargin:-9
                            radius:20;color:"#1cffffff";border.color:"white";border.width:2
                        }
                        Avatar {
                            photo:peer.modelData[2];stateLabel:peer.modelData[4];size:65
                            anchors.verticalCenter:parent.verticalCenter
                        }
                        Column {
                            anchors.verticalCenter:parent.verticalCenter
                            x:87;spacing:5
                            ConsoleText {text:peer.modelData[0];px:23;weight:Font.DemiBold}
                            ConsoleText {text:peer.modelData[3];px:18;color:"#d2d5de"}
                        }
                        Rectangle {
                            visible:peer.index===0||peer.index===2
                            anchors.right:parent.right
                            anchors.verticalCenter:parent.verticalCenter
                            color:"white";width:27;height:27;radius:14
                            ConsoleText {text:peer.index===0?"2":"1";anchors.centerIn:parent;px:17;weight:Font.Bold;color:"#171822"}
                        }
                    }
                }
            }
        }
        ConsoleFooter {
            ui:social.ui
            extra:[["X","Adicionar amigo"],["Y","Pedidos (2)"]]
            actions:[["B","Voltar"],["A","Conversar"]]
        }
    }
    Loader {
        anchors.fill:parent
        property var context:social
        active:!social.friendList&&!social.socialHome
        source:active ? social.profile?"ProfileScene.qml":social.editing?"IdentityScene.qml":
            ["chat","chatWrite","voice","group","quickReply","messages","party"].includes(social.page)?"ChatScene.qml":"ContactScene.qml":""
    }
}
