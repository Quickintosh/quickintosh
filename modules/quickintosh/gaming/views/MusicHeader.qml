pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: header
    required property var library
    property string section:"Música"
    property bool nowPlaying:true
    x:library.margin
    y:45
    width:library.span
    height:58
    Row {
        spacing:13
        anchors.verticalCenter:parent.verticalCenter
        Symbol {name:"chevron-left";size:25;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:header.section;px:24;weight:Font.DemiBold}
    }
    Row {
        spacing:15
        visible:header.nowPlaying
        anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
        Symbol {name:"audio-lines";size:24;anchors.verticalCenter:parent.verticalCenter}
        Cover {file:header.library.artwork;width:50;corner:9}
        Column {
            anchors.verticalCenter:parent.verticalCenter;spacing:2
            ConsoleText {text:header.library.song[0];px:18;weight:Font.DemiBold}
            ConsoleText {text:header.library.song[1];px:16;color:"#c9ccd9"}
        }
    }
}
