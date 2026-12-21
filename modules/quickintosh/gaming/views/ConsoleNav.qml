pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: navigation
    required property var ui
    property var options: ["Início","Biblioteca","Loja","Mídia","Social"]
    property int current: 2
    property bool search: true
    width:parent.width-2*ui.side
    x:ui.side
    height:54
    y:40
    ConsoleStatus {anchors.fill:parent;ui:navigation.ui;mode:"full";showSearch:navigation.search}
    ConsoleTabs {
        id:tabs
        transform:Cue {ui:navigation.ui;subject:tabs;part:"bar";match:"tabs"}
        anchors.centerIn:parent
        options:navigation.options
        visible:options.length>0
        current:navigation.current
    }
}
