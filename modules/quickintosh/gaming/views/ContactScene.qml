pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: contact
    readonly property var social:parent.context
    readonly property var ui:social.ui
    readonly property string page:ui.page
    readonly property bool requests:page==="requests"
    readonly property bool adding:page==="addFriend"
    readonly property bool nearby:page==="nearby"
    readonly property bool compare:["friendGames","friendAwards"].includes(page)
    readonly property bool blocking:page==="block"
    readonly property bool invite:page==="friendInvite"
    readonly property bool pending:page==="pending"
    readonly property bool empty:page==="friendsEmpty" || page==="offline"
    readonly property bool offline:page==="offline"
    readonly property var peer:blocking||compare||page==="sendInvite"?social.friends[0]:["Bia Rodrigues","@biarod",ui.art["753640"].still2]
    readonly property var sections:({
        requests:"Pedidos de amizade",nearby:"Na mesma rede",block:"Bloquear pessoa?",friendGames:"Jogos em comum",
        friendAwards:"Comparar conquistas",pending:"Pedido enviado",sendInvite:"Convidar para jogar",
        friendInvite:"Confirmar convite",friendsEmpty:"Encontre seus amigos",offline:"Você está offline",addFriend:"Adicionar amigo"
    })
    readonly property var shared:[["383870","Firewatch","6 de 10","10 de 10","6 h 08 min","9 h 15 min"],
        ["1977170","Jusant","16 de 21","13 de 21","7 h 42 min","8 h 34 min"],
        ["683320","GRIS","4 de 17","8 de 17","2 h 20 min","4 h 20 min"],
        ["1382070","Viewfinder","19 de 46","26 de 46","5 h 20 min","7 h 30 min"]]
    Item {
        x:contact.ui.side;y:160;width:parent.width-2*x
        ConsoleText {text:contact.sections[contact.page]||"";px:47;weight:Font.DemiBold}
        EntryBoard {
            visible:contact.adding
            width:683;y:124;icon:"link";value:"Convite de Lia Martins";accept:"Conferir";selection:"Conferir"
        }
        Column {
            visible:contact.adding
            x:803;y:135;spacing:36;width:parent.width-x-22
            ConsoleText {text:"Use o convite de um amigo";px:30;weight:Font.DemiBold}
            StreamList {
                width:parent.width
                rows:[["clipboard","Colar convite"],["wifi","Procurar na rede local"],["share","Meu convite"]]
                selected:-1
            }
            ConsoleText {
                text:"Cole o convite completo ou use um arquivo. Confira a identidade da pessoa antes de conectar."
                px:21;lineHeight:1.22;wrapMode:Text.WordWrap;width:parent.width;color:"#d2dae7"
            }
        }
        Column {
            visible:contact.empty;y:147;spacing:24
            Symbol {name:contact.offline?"wifi-off":"users-round";size:59}
            ConsoleText {
                text:contact.offline?"Suas conversas continuam aqui. Mensagens pendentes aguardam uma conexão com seus amigos.":
                    "Adicione alguém por convite ou procure por jogadores que estejam visíveis na sua rede."
                width:700;wrapMode:Text.WordWrap;lineHeight:1.3;px:26;color:"#d7dbe6"
            }
            Item {height:15;width:1}
            Row {
                spacing:17
                ConsoleAction {title:contact.offline?"Verificar rede":"Adicionar amigo";primary:true;icon:contact.offline?"wifi":"user-plus"}
                ConsoleAction {title:contact.offline?"Ver mensagens":"Meu convite"}
            }
        }
        Column {
            y:117;spacing:29
            visible:!contact.adding&&!contact.empty&&!contact.compare
            Avatar {photo:contact.peer[2];size:152;status:false}
            Column {
                spacing:9
                ConsoleText {text:contact.peer[0];px:42;weight:Font.DemiBold}
                ConsoleText {text:contact.peer[1];px:21;color:"#cfd2de"}
            }
            ConsoleText {
                width:620;wrapMode:Text.WordWrap;lineHeight:1.23
                text:contact.requests?"Enviou um pedido há 12 minutos.":contact.nearby?"Visível na sua rede local.":contact.pending?"Aguardando a outra pessoa aceitar o convite.":
                    contact.blocking?"Esta pessoa não poderá escrever para você nem acompanhar sua atividade.":contact.invite?"Ao conectar, a outra pessoa poderá ver seu endereço IP. Somente aceite convites de quem você conhece.":"A pessoa receberá um convite para sua sessão."
                px:21;color:"#d4d8e3"
            }
            Row {
                spacing:14
                ConsoleAction {
                    title:contact.requests?"Aceitar":contact.blocking?"Voltar":contact.pending?"Concluir":contact.page==="sendInvite"?"Enviar convite":"Enviar pedido"
                    primary:true
                }
                ConsoleAction {title:contact.blocking?"Bloquear":contact.pending?"Cancelar pedido":contact.requests?"Recusar":"Voltar"}
            }
        }
        Column {
            x:799;y:125;spacing:27;width:parent.width-x-10
            visible:!contact.compare&&!contact.empty&&!contact.adding
            ConsoleText {text:contact.requests?"Recebidos (2)":contact.nearby?"Dispositivos visíveis":contact.page==="sendInvite"?"Jogo atual":"Privacidade";px:30;weight:Font.DemiBold}
            StreamList {
                visible:contact.page!=="sendInvite"
                width:parent.width;selected:contact.requests||contact.nearby?0:-1
                rows:contact.requests||contact.nearby?[
                    ["user-round","Bia Rodrigues",contact.requests?"12 min":"Online","@biarod"],["user-round","Max Costa",contact.requests?"1 dia":"Online","@maxc"]]:
                    [["message-circle","Mensagens","Amigos"],["radio","Atividade","Amigos"],["clock","Tempo de jogo","Só eu"],["trophy","Conquistas","Amigos"]]
            }
            Cover {visible:contact.page==="sendInvite";file:contact.ui.art["1551360"].capsule;width:455;height:253;corner:19}
        }
        Column {
            visible:contact.compare
            y:112;spacing:25;width:parent.width
            Item {
                width:parent.width;height:50
                ConsoleText {text:"Jogos em comum";px:25;weight:Font.DemiBold}
                Row {x:685;spacing:15;Avatar {photo:contact.social.me[2];size:44;status:false} ConsoleText {text:"Você";px:22;anchors.verticalCenter:parent.verticalCenter}}
                Row {x:1060;spacing:15;Avatar {photo:contact.peer[2];size:44;status:false} ConsoleText {text:contact.peer[0];px:22;anchors.verticalCenter:parent.verticalCenter}}
            }
            Repeater {
                model:contact.shared
                Item {
                    id: row
                    required property int index
                    required property var modelData
                    width:parent.width;height:90
                    Rectangle {
                        visible:!row.index;anchors.fill:parent;anchors.margins:-13
                        radius:18;color:"#14ffffff";border.color:"#eff5fa";border.width:2
                    }
                    Cover {file:contact.ui.art[row.modelData[0]].capsule;width:146;height:83;corner:12;anchors.verticalCenter:parent.verticalCenter}
                    ConsoleText {text:row.modelData[1];px:24;x:173;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
                    Repeater {
                        model:2
                        Row {
                            id: statistic
                            required property int index
                            x:685+375*index;spacing:14
                            anchors.verticalCenter:parent.verticalCenter
                            Symbol {name:contact.page==="friendGames"?"clock-3":"trophy";size:22;color:contact.page==="friendGames"?"white":"#ffda9d"}
                            ConsoleText {text:row.modelData[(contact.page==="friendGames"?4:2)+statistic.index];px:22}
                        }
                    }
                }
            }
        }
    }
    ConsoleFooter {
        ui:contact.ui
        extra:contact.adding?[["X","Apagar"],["Y","Colar"]]:contact.requests?[["X","Recusar"],["Y","Enviados"]]:contact.compare?[["Y",contact.page==="friendGames"?"Conquistas":"Tempo de jogo"]]:[]
    }
}
