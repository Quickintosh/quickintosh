pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: heading
    required property var ui
    required property string title
    property var tabs:[]
    property int selected:0
    property string note:""
    property string symbol:""
    property string prevKey:"LB"
    property string nextKey:"RB"
    property bool showSession:true
    x:ui.side
    y:42
    height:56
    width:parent.width-2*x
    Row {
        spacing:14
        anchors.verticalCenter:parent.verticalCenter
        Symbol {name:"chevron-left";size:26;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:heading.title;px:24;weight:Font.DemiBold}
        TapHandler {onTapped:heading.ui.command("back")}
    }
    ConsoleTabs {
        prevKey:heading.prevKey;nextKey:heading.nextKey
        visible:heading.tabs.length>0;options:heading.tabs;current:heading.selected
        anchors.centerIn:parent
    }
    ActiveGame {
        id:active
        visible:heading.showSession&&!!game
        game:heading.ui.activeGame
        rest:heading.ui.runningGames.slice(1)
        selected:heading.ui.headerFocus
        compact:true
        anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
        TapHandler {onTapped:heading.ui.command("manage")}
    }
    Row {
        visible:!active.visible
        anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
        spacing:12
        Symbol {name:heading.symbol;visible:!!name;size:23;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:heading.note||"21:48";px:heading.note?19:23;weight:Font.Medium}
    }
}
