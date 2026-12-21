pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: list
    readonly property var social:parent.context
    readonly property var ui:social.ui
    readonly property bool group:social.page==="group"
    readonly property bool party:social.page==="party"
    Item {
        x:list.ui.side;y:163;width:parent.width-2*x
        ConsoleText {text:list.party?"Conversa em grupo":list.group?"Criar grupo":"Mensagens";px:49;weight:Font.DemiBold}
        Column {
            y:112;spacing:20
            Repeater {
                model:list.social.friends.slice(0,5)
                Item {
                    id: contact
                    required property var modelData
                    required property int index
                    width:614;height:82
                    Rectangle {
                        visible:!contact.index;anchors.fill:parent;anchors.margins:-11
                        color:"#17ffffff";radius:20;border.color:"white";border.width:2
                    }
                    Avatar {photo:contact.modelData[2];size:65;anchors.verticalCenter:parent.verticalCenter;stateLabel:contact.modelData[4]}
                    Column {
                        x:87;anchors.verticalCenter:parent.verticalCenter;spacing:5
                        ConsoleText {text:contact.modelData[0];px:23;weight:Font.DemiBold}
                        ConsoleText {text:list.group||list.party?contact.modelData[3]:contact.modelData[5];px:18;color:list.ui.secondary}
                    }
                    Symbol {
                        anchors.right:parent.right;anchors.rightMargin:13;anchors.verticalCenter:parent.verticalCenter
                        name:list.group||list.party?contact.index<2?"circle-check":"circle":"chevron-right";size:24
                    }
                }
            }
        }
        Column {
            x:796;y:121;spacing:22
            Row {
                spacing:list.group||list.party?-11:0
                Avatar {photo:list.social.friends[0][2];size:97;status:false}
                Avatar {visible:list.group||list.party;photo:list.social.friends[1][2];size:97;status:false}
            }
            ConsoleText {text:list.group||list.party?"Lia e Rafa":"Lia Martins";px:34;weight:Font.DemiBold}
            ConsoleText {
                text:list.group?"2 amigos selecionados":list.party?"3 participantes  ·  Chamando Rafa":"Me avisa quando terminar a corrida?"
                px:21;color:list.ui.secondary
            }
            Row {
                spacing:15
                ConsoleAction {icon:list.group?"users-round":list.party?"mic-off":"message-circle";primary:true;title:list.group?"Criar grupo":list.party?"Silenciar":"Abrir conversa"}
                ConsoleAction {title:list.group?"Renomear":list.party?"Sair":"Ver perfil"}
            }
        }
    }
    ConsoleFooter {
        ui:list.ui
        extra:list.group?[["X","Criar grupo"]]:[["X","Novo grupo"],["Y","Amigos"]]
        actions:[["B","Voltar"],["A",list.group?"Marcar":"Abrir"]]
    }
}
