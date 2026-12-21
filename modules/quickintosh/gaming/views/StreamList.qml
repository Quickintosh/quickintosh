pragma ComponentBehavior: Bound
import QtQuick

Column {
    id: root
    property var rows: []
    signal chosen(int index)
    property int selected: 0
    property bool compact: false
    property int gap: compact?8:20
    property int lineHeight: compact?63:78
    property real textSize: compact?20:22
    spacing: gap
    Repeater {
        model: root.rows
        delegate: Item {
            id: row
            required property int index
            required property var modelData
            readonly property bool focusHere: index===root.selected
            readonly property string value: modelData[2] || ""
            readonly property bool toggle: value==="+" || value==="-"
            readonly property bool disabled: modelData[5]===true
            width:root.width
            height:root.lineHeight
            opacity:disabled?.56:1
            Accessible.name: modelData.slice(1,4).join(" ")
            Accessible.role: toggle?Accessible.CheckBox:Accessible.Button
            Accessible.checked: value==="+"
            Accessible.focused:focusHere
            Accessible.onPressAction:if(!disabled)root.chosen(index)
            TapHandler {enabled:!row.disabled;onTapped:root.chosen(row.index)}
            Rectangle {
                anchors.fill:parent
                anchors.leftMargin:-17
                anchors.rightMargin:-17
                anchors.topMargin:-root.gap*.24
                anchors.bottomMargin:-root.gap*.24
                radius:root.compact?16:21
                visible:row.focusHere
                color:"#1affffff"
                border.width:2
                border.color:"#fbfcff"
            }
            Symbol {
                name:row.modelData[0]||""
                anchors.verticalCenter:parent.verticalCenter
                size:root.compact?23:26
                color:row.modelData[4]||"#e2e5ea"
            }
            Column {
                x:row.modelData[0]?root.compact?41:49:0
                anchors.verticalCenter:parent.verticalCenter
                spacing:5
                width:row.width-x-result.width-14
                ConsoleText {text:row.modelData[1];px:root.textSize;weight:Font.DemiBold;width:parent.width}
                ConsoleText {
                    text:row.modelData[3]||"";visible:!!text
                    color:"#c1c5ce";px:root.compact?16:18;width:parent.width
                }
            }
            Row {
                id:result
                anchors.right:parent.right
                anchors.verticalCenter:parent.verticalCenter
                spacing:15
                Rectangle {
                    visible:row.toggle
                    width:54;height:31;radius:16
                    color:row.value==="+"?"#76deac":"#36ffffff"
                    Rectangle {x:row.value==="+"?26:3;y:3;width:25;height:25;radius:13;color:row.value==="+"?"#132c2b":"white"}
                }
                ConsoleText {
                    visible:!!row.value && !row.toggle
                    text:row.value
                    color:row.modelData[4]||"#d9dde4"
                    px:root.compact?17:19
                    anchors.verticalCenter:parent.verticalCenter
                }
                Symbol {
                    name:"chevron-right";size:21;color:"#b8bec8"
                    visible:!row.toggle && row.modelData[6]!==false
                    anchors.verticalCenter:parent.verticalCenter
                }
            }
        }
    }
}
