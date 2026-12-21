pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: root
    property real progress: .367
    property string elapsed: "1:29"
    property string total: "4:03"
    property color tone: "#fbfdff"
    property bool focused: false
    property bool compact: false
    property bool numbers: true
    height: numbers ? 44 : 8
    Rectangle {
        y:7
        width:parent.width
        height:root.compact?4:6
        radius:height/2
        color:"#36ffffff"
        Rectangle {
            width:parent.width*Math.max(0,Math.min(1,root.progress))
            height:parent.height
            radius:parent.radius
            color:root.tone
            Rectangle {
                visible:root.focused
                anchors.verticalCenter:parent.verticalCenter
                x:parent.width-width/2
                width:17;height:17;radius:9
                color:root.tone
            }
        }
    }
    ConsoleText {text:root.elapsed;visible:root.numbers;px:16;y:23;color:"#d5d7de"}
    ConsoleText {text:root.total;visible:root.numbers;px:16;y:23;color:"#d5d7de";anchors.right:parent.right}
}
