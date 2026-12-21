pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: profile
    readonly property var social:parent.context
    readonly property var ui:social.ui
    readonly property var person:social.person
    readonly property bool mine:!social.isFriend
    readonly property var keys:mine?["1551360","1977170","383870","384190","638230"]:["683320","383870","1977170","753640","1382070"]
    readonly property var durations:mine?["24 h 18 min","7 h 42 min","6 h 08 min","4 h 12 min","2 h 54 min"]:["4 h 20 min","9 h 15 min","8 h 34 min","12 h 12 min","7 h 30 min"]
    readonly property var scores:mine?["57 / 89","16 / 21","6 / 10","8 / 12","9 / 14"]:["8 / 17","10 / 10","13 / 21","21 / 31","26 / 46"]
    Item {
        x:profile.ui.side
        width:parent.width-2*x
        y:178
        Avatar {photo:profile.person[2];size:150}
        Column {
            x:183;y:3;spacing:8
            ConsoleText {text:profile.person[0];px:55;weight:Font.DemiBold}
            ConsoleText {text:profile.person[1];px:21;color:"#dadde4"}
            Row {
                spacing:11
                Symbol {name:"gamepad-2";size:25;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:profile.person[3];px:20}
            }
        }
        Row {
            y:189;spacing:16
            ConsoleAction {icon:profile.mine?"pencil-line":"message-circle";title:profile.mine?"Editar perfil":"Mensagem";primary:true}
            ConsoleAction {title:profile.mine?"Privacidade":"Comparar conquistas"}
            ConsoleAction {icon:"ellipsis"}
        }
        Row {
            anchors.right:parent.right
            y:185;spacing:54
            Repeater {
                model:profile.mine?[["46","Jogos"],["253 h","Tempo de jogo"],["312","Conquistas"]]:[["32","Jogos"],["185 h","Tempo de jogo"],["198","Conquistas"]]
                Column {
                    id:stat
                    required property var modelData
                    spacing:5
                    ConsoleText {text:stat.modelData[0];px:37;weight:Font.DemiBold}
                    ConsoleText {text:stat.modelData[1];px:18;color:"#d6d8df"}
                }
            }
        }
        ConsoleText {y:328;text:"Atividade recente";px:28;weight:Font.DemiBold}
        Row {
            anchors.right:parent.right;y:332;spacing:9
            ConsoleText {text:profile.mine?"Todos os jogos":"6 jogos em comum";px:19}
            Symbol {name:"chevron-right";size:22}
        }
        Row {
            y:384;spacing:26
            Repeater {
                model:profile.keys
                Item {
                    id: game
                    required property string modelData
                    required property int index
                    width:(profile.width-profile.ui.side*2-4*26)/5
                    height:width*.56
                    Cover {file:profile.social.art[game.modelData].capsule;width:parent.width;height:parent.height;corner:16}
                    FocusFrame {visible:game.index===0}
                    Row {
                        y:parent.height+23;spacing:9
                        Symbol {name:"clock-3";size:19;anchors.verticalCenter:parent.verticalCenter;color:"#d0d6de"}
                        ConsoleText {text:profile.durations[game.index];px:18;color:"#d9dde4"}
                    }
                    Row {
                        y:parent.height+23;anchors.right:parent.right;spacing:9
                        Symbol {name:"trophy";size:20;anchors.verticalCenter:parent.verticalCenter;color:"#ffdc9a"}
                        ConsoleText {text:profile.scores[game.index];px:18;color:"#f8ede0"}
                    }
                }
            }
        }
    }
    ConsoleFooter {
        ui:profile.ui
        extra:profile.mine?[["X","Editar perfil"],["Y","Compartilhar"]]:[["X","Mensagem"],["Y","Comparar"]]
        actions:[["B","Voltar"],["A","Ver atividade"]]
    }
}
