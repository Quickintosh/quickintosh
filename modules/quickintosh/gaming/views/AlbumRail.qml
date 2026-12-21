pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: shelf
    required property var entries
    required property var library
    required property string heading
    property int current:0
    property int columns:entries.length
    property bool circular:false
    property real gap:24
    property real size:(width-gap*(columns-1))/columns
    property bool showInfo:true
    height:size+65+(showInfo?62:0)
    ConsoleText {text:shelf.heading;px:28;weight:Font.DemiBold}
    Row {
        y:57;spacing:shelf.gap
        Repeater {
            model:shelf.entries
            Item {
                id:album
                required property int index
                required property var modelData
                width:shelf.size;height:width
                Cover {
                    file:shelf.library.covers[album.modelData[2]] || ""
                    width:parent.width;corner:shelf.circular?width/2:16
                }
                FocusFrame {
                    visible:shelf.current===album.index
                    corner:shelf.circular?width/2:16
                }
                ConsoleText {
                    visible:shelf.showInfo
                    text:album.modelData[0];y:parent.height+17;px:20;weight:Font.DemiBold
                    width:parent.width
                }
                ConsoleText {
                    visible:shelf.showInfo
                    text:album.modelData[1];y:parent.height+46;px:17;color:"#c6cbd4"
                    width:parent.width
                }
            }
        }
    }
}
