pragma ComponentBehavior: Bound
import QtQuick

Row {
    id: keys
    property bool playing: true
    property bool focused: true
    property bool dense: false
    property var icons: ["shuffle","skip-back",playing?"pause":"play","skip-forward","repeat-2"]
    property int selected: 2
    property real size: dense ? 56 : 72
    spacing: dense?14:26
    height: size
    Repeater {
        model:keys.icons
        Item {
            id:key
            required property string modelData
            required property int index
            readonly property bool main: keys.selected===index
            width:main?keys.size:keys.size*.77
            height:keys.size
            Rectangle {
                visible:key.main
                anchors.centerIn:parent
                width:key.width
                height:width
                radius:width/2
                color:keys.focused?"#fafbff":"#20ffffff"
            }
            Symbol {
                name:key.modelData
                size:key.main?(keys.dense?26:33):(key.index%2===1?30:24)*(keys.dense?.82:1)
                color:key.main&&keys.focused?"#101119":key.main||key.index%2===1?"#ffffff":"#bfc2cf"
                anchors.centerIn:parent
                visible:!key.main||!keys.playing||key.modelData!=="pause"
            }
            Row {
                anchors.centerIn:parent
                visible:key.main && keys.playing && key.modelData==="pause"
                spacing:keys.dense?5:7
                Repeater {
                    model:2
                    Rectangle {width:keys.dense?6:7;height:keys.dense?20:25;radius:2;color:keys.focused?"#12151f":"white"}
                }
            }
        }
    }
}
