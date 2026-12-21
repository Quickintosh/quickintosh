pragma ComponentBehavior: Bound
import QtQuick

Column {
    id: list
    required property var ui
    property var tracks: ui.songs
    property int current: 0
    property int playing: -1
    property bool numbers: false
    property bool compact: false
    property bool small: false
    property bool showTime: true
    property bool menu: false
    property bool album: false
    property real line: compact ? 63 : small?69:82
    spacing:compact?10:16
    Repeater {
        model:list.tracks
        Item {
            id: track
            required property int index
            required property var modelData
            width:list.width
            height:list.line
            readonly property bool active: index===list.playing
            readonly property bool selected: index===list.current
            readonly property int indent:list.numbers?53:art.width+20
            Rectangle {
                visible:track.selected
                anchors.fill:parent
                anchors.leftMargin:-16;anchors.rightMargin:-16
                anchors.topMargin:-5;anchors.bottomMargin:-5
                radius:17
                color:"#1bffffff"
                border.color:"#f6f7fb";border.width:2
            }
            Cover {
                id:art
                visible:!list.numbers
                file:list.ui.resourcesModel.music[track.modelData[2]]||""
                width:track.height-8
                corner:11
                anchors.verticalCenter:parent.verticalCenter
            }
            Symbol {
                name:"audio-lines"
                visible:list.numbers && track.active
                size:24
                x:4;anchors.verticalCenter:parent.verticalCenter
            }
            ConsoleText {
                text:track.index+1
                visible:list.numbers&&!track.active
                width:32;horizontalAlignment:Text.AlignHCenter
                anchors.verticalCenter:parent.verticalCenter
                color:"#ced2de";px:19
            }
            Column {
                x:track.indent
                width:track.width-x-(list.showTime?73:0)-(list.menu?66:0)
                anchors.verticalCenter:parent.verticalCenter;spacing:4
                ConsoleText {text:track.modelData[0];weight:Font.DemiBold;px:list.small?21:23;width:parent.width}
                ConsoleText {text:track.modelData[1];visible:!list.album;color:"#d1d4df";px:list.small?17:18;width:parent.width}
            }
            Row {
                spacing:26
                anchors.verticalCenter:parent.verticalCenter;anchors.right:parent.right
                Symbol {visible:!list.numbers&&track.active;name:"audio-lines";size:20;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {visible:list.showTime;text:track.modelData[3];color:"#d4d7e1";px:18;anchors.verticalCenter:parent.verticalCenter}
                Symbol {visible:list.menu;name:"ellipsis";size:24;anchors.verticalCenter:parent.verticalCenter}
            }
        }
    }
}
