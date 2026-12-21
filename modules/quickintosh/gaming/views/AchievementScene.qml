pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: awards
    readonly property var feature:parent.context
    readonly property var ui:feature.ui
    readonly property bool time:feature.page==="playtime"
    readonly property bool detail:feature.page==="awardView"
    Item {
        x:awards.feature.margin;y:146
        width:awards.feature.span
        ConsoleText {
            text:awards.time?"Tempo em foco":awards.detail?"Shutter Bug":"Conquistas"
            px:49;weight:Font.DemiBold
        }
        Column {
            visible:!awards.detail
            y:112;spacing:27
            Cover {width:407;height:222;corner:20;file:awards.time?awards.feature.game.still2:awards.feature.game.still1}
            ConsoleText {text:awards.time?"6 h 08 min":"6 de 10";px:54;weight:Font.DemiBold}
            PlayBar {visible:!awards.time;width:407;progress:.6;elapsed:"Concluído";total:"60%";tone:"#ffdfaa"}
            ConsoleText {visible:awards.time;text:"Medido pelo QuickGaming";px:21;color:"#cdd2df"}
            Row {
                spacing:13
                Symbol {name:awards.time?"clock-3":"trophy";size:22;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:awards.time?"Nesta máquina":"Mais recente   ·   Shutter Bug";px:20}
            }
        }
        Column {
            x:566;y:101;width:parent.width-x-18;spacing:23
            visible:!awards.detail&&!awards.time
            Item {
                width:parent.width;height:38
                ConsoleText {text:"Todas";px:26;weight:Font.DemiBold}
                Row {
                    anchors.right:parent.right;spacing:12
                    ConsoleText {text:"Mais recentes";px:19}
                    Symbol {name:"chevron-down";size:21}
                }
            }
            ProgressRows {width:parent.width;ui:awards.ui}
        }
        Item {
            visible:awards.detail
            y:161;width:parent.width
            Cover {file:awards.ui.resourcesModel.music.Shutter;width:226;corner:43}
            Column {
                x:339;spacing:24
                Row {
                    spacing:13
                    Symbol {name:"trophy";size:25;color:"#ffda96"}
                    ConsoleText {text:"Desbloqueada hoje às 18:28";px:22;color:"#ffda96"}
                }
                ConsoleText {text:"Esgote o filme da câmera.";px:36;weight:Font.DemiBold}
                ConsoleText {text:"13,4% dos jogadores conseguiram esta conquista.";px:21;color:"#d3d9e4"}
                Item {width:1;height:23}
                Row {spacing:14;ConsoleAction {title:"Comparar com amigos";icon:"users-round";primary:true}
                    ConsoleAction {title:"Compartilhar";icon:"share"}}
            }
        }
        Column {
            x:576;y:136;visible:awards.time;spacing:27
            ConsoleText {text:"Atividade local";px:27;weight:Font.DemiBold}
            StreamList {
                width:772;lineHeight:70
                rows:[["clock-3","Hoje às 16:51","1 h 51 min"],["clock-3","Ontem às 20:21","55 min"],
                    ["clock-3","Domingo às 15:27","1 h 25 min"],["clock-3","Sábado às 17:56","1 h 12 min"],["clock-3","Sexta às 19:38","45 min"]]
            }
        }
    }
    ConsoleFooter {
        ui:awards.ui
        extra:awards.detail?[]:awards.time?[["Y","Privacidade"]]:[["X","Filtrar"],["Y","Comparar conquistas"]]
        actions:[["B","Voltar"],["A",awards.time?"Detalhes":awards.detail?"Comparar":"Ver conquista"]]
    }
}
