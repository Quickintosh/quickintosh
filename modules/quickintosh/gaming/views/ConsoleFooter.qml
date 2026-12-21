pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: footer
    required property var ui
    property var extra: []
    property var actions: [["B","Voltar"],["A","Selecionar"]]
    height: 37
    transform:Cue {ui:footer.ui;subject:footer;part:footer.ui.full?"footer":"idle"}
    anchors.left:parent.left
    anchors.right:parent.right
    anchors.leftMargin:ui.side
    anchors.rightMargin:ui.side
    anchors.bottom:parent.bottom
    anchors.bottomMargin:43
    component Group: Row {
        required property var options
        id: group
        spacing: 35
        anchors.verticalCenter:parent.verticalCenter
        Repeater {
            model: group.options
            PadKey {
                required property var modelData
                key:modelData[0];caption:modelData[1]
            }
        }
    }
    Group {options:footer.extra}
    Group {options:footer.actions;anchors.right:parent.right}
}
