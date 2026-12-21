pragma ComponentBehavior: Bound
import QtQuick
import "PadPages.js" as Pads

Item {
    id:list
    required property var ui
    readonly property bool order:ui.page==="padOrder"
    readonly property bool driver:ui.page==="padDriver"
    readonly property real space:(width-2*ui.side-90)/4
    readonly property var selected:Pads.players[ui.itemIndex]||Pads.players[0]
    SectionHeader {ui:list.ui;title:list.driver||list.order?"Controles":"Ajustes";note:"4 conectados";symbol:"gamepad-2"}
    ConsoleText {
        x:list.ui.side;y:147
        text:list.order?"Ordem dos jogadores":list.driver?"Quem controla os menus?":"Controles e jogadores"
        px:53;weight:Font.DemiBold
    }
    ConsoleText {
        x:list.ui.side;y:224
        text:list.order?"Escolha a nova posição do DualSense.":list.driver?"Apenas um jogador por vez move o foco do QuickGaming.":"Escolha um controle para ajustar os botões, o perfil e a resposta."
        px:22;color:"#cfd7e4"
    }
    Row {
        x:list.ui.side;y:303;spacing:30
        Repeater {
            model:Pads.players
            Item {
                id:card
                required property var modelData
                required property int index
                width:list.space;height:404
                readonly property bool selected:index===list.ui.itemIndex
                Accessible.role:Accessible.Button
                Accessible.name:"Jogador "+(index+1)+", "+modelData.slice(1,5).join(", ")
                Accessible.focused:selected
                Accessible.onPressAction:list.ui.command("row",index)
                TapHandler {onTapped:list.ui.command("row",card.index)}
                Rectangle {
                    anchors.fill:parent;radius:25
                    color:card.selected?"#20ffffff":"#0cffffff"
                    border.color:card.selected?"#f8fcff":"#1effffff";border.width:card.selected?2:1
                }
                ConsoleText {x:25;y:25;text:"Jogador "+(card.index+1);px:23;weight:Font.DemiBold}
                Symbol {visible:!card.index;name:"navigation";size:21;x:parent.width-47;y:29;color:"#bce4ff"}
                Image {
                    width:parent.width-78;height:181;y:86;anchors.horizontalCenter:parent.horizontalCenter
                    fillMode:Image.PreserveAspectFit;source:list.ui.resourcesModel.pads[card.modelData[0]]||"";mipmap:true
                    scale:card.selected?1.05:.97
                    Behavior on scale {NumberAnimation {duration:list.ui.motion?245:0;easing.type:Easing.OutCubic}}
                }
                ConsoleText {x:24;y:295;width:parent.width-41;text:card.modelData[1];px:22;weight:Font.DemiBold}
                Row {
                    x:24;y:345;spacing:10
                    Symbol {name:card.modelData[2]==="USB"?"usb":"bluetooth";size:20;anchors.verticalCenter:parent.verticalCenter}
                    ConsoleText {text:card.modelData[2];px:18;color:"#ced8e5"}
                    Symbol {name:card.index===2?"battery-low":card.index===1?"battery-charging":"battery-full";visible:!!card.modelData[3];size:22;color:card.index===2?"#ffbd9f":"white"}
                    ConsoleText {text:card.modelData[3];px:18;color:card.index===2?"#ffbd9f":"#e4ebf3"}
                }
            }
        }
    }
    Row {
        anchors.horizontalCenter:parent.horizontalCenter
        y:747;spacing:13
        Symbol {name:"layers";size:22}
        ConsoleText {text:"Perfil "+list.selected[4];px:19}
        ConsoleText {visible:!list.ui.itemIndex;text:"  ·  Navega nos menus";px:19;color:"#d6e4f5"}
    }
    ConsoleFooter {
        ui:list.ui
        extra:list.order||list.driver?[["X","Identificar"]]:[["X","Identificar"],["Y","Trocar ordem"],["LB","Navegação"],["RB","Parear"]]
        actions:[["B","Voltar"],["A",list.order?"Trocar":list.driver?"Escolher":"Configurar"]]
    }
}
