pragma ComponentBehavior: Bound
import QtQuick

Row {
    id: root
    required property var options
    property int current: 0
    property string prevKey:"LB"
    property string nextKey:"RB"
    property bool keys: true
    spacing: 16
    height: 54
    PadKey {key:root.prevKey;visible:root.keys;scaleBy:.9;anchors.verticalCenter:parent.verticalCenter}
    Rectangle {
        width: items.implicitWidth+10;height:root.height
        radius:height/2
        color:"#5705080f"
        border.color:"#24ffffff"
        Row {
            id: items
            anchors.centerIn:parent
            Repeater {
                model:root.options
                Rectangle {
                    id:tab
                    required property int index
                    required property string modelData
                    readonly property bool selected:root.current===index
                    width:label.implicitWidth+38
                    height:44
                    radius:22
                    color:selected?"#29ffffff":"transparent"
                    border.color:selected?"#3affffff":"transparent"
                    ConsoleText {
                        id:label
                        anchors.centerIn:parent;px:18;text:tab.modelData
                        color:tab.selected?"#ffffff":"#d3d6dc"
                        weight:tab.selected?Font.DemiBold:Font.Medium
                    }
                }
            }
        }
    }
    PadKey {key:root.nextKey;visible:root.keys;scaleBy:.9;anchors.verticalCenter:parent.verticalCenter}
}
