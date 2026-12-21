pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: strip
    required property var ui
    height: 102
    readonly property var items: [
        ["house","Início"], ["gamepad-2","Jogo atual"], ["trophy","Conquistas"], ["camera","Capturas"],
        ["",""], ["users-round","Amigos"], ["bell","Notificações"], ["music-2","Música"],
        ["download","Downloads"], ["",""], ["volume-2","Áudio"], ["sliders-horizontal","Ajustes"], ["power","Energia"]
    ]
    Row {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -13
        spacing: 19
        Repeater {
            model: strip.items
            Item {
                id: cell
                required property var modelData
                required property int index
                readonly property bool divider: !modelData[0]
                readonly property bool selected: !divider && strip.ui.icon===modelData[0]
                width: divider?20:64
                height: 68
                Accessible.ignored:divider
                Accessible.role:Accessible.Button
                Accessible.focused:selected
                Accessible.name:modelData[1]
                Accessible.onPressAction:if(!divider)strip.ui.command("strip",index)
                TapHandler {enabled:!cell.divider;onTapped:strip.ui.command("strip",cell.index)}
                Rectangle {
                    anchors.centerIn: parent
                    visible: cell.divider
                    color:"#4effffff"
                    width:1;height:26
                }
                Rectangle {
                    anchors.centerIn:parent
                    width:65;height:65;radius:33
                    color:cell.selected ? (strip.ui.page==="center"?"#f7f8fc":"#28ffffff"):"transparent"
                    scale:cell.selected?1:.83
                    Behavior on scale {NumberAnimation {duration:strip.ui.motion?165:0;easing.type:Easing.OutCubic}}
                }
                Symbol {
                    name:cell.divider?"":cell.modelData[0]
                    size:cell.selected?32:29
                    anchors.centerIn:parent
                    color:cell.selected && strip.ui.page==="center"?"#12141d":"#e6e8ec"
                }
                Rectangle {
                    visible:cell.modelData[0]==="bell" && !cell.selected
                    x:40;y:16
                    width:9;height:9;radius:5;color:"#ff855c"
                    border.width:1;border.color:"#321e20"
                }
                ConsoleText {
                    visible:cell.selected
                    text:cell.modelData[1]
                    anchors.horizontalCenter:parent.horizontalCenter
                    y:78;px:18;weight:Font.DemiBold
                }
            }
        }
    }
    PadKey {key:"Y";caption:strip.ui.inMusic?"Buscar":"Personalizar";y:25}
    PadKey {key:"B";caption:"Voltar";anchors.right:parent.right;y:25}
}
