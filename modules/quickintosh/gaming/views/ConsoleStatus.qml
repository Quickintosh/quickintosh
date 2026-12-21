pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: root
    required property var ui
    property string mode: "quick"
    property bool showSearch: true
    height: 50
    transform:Cue {ui:root.ui;subject:root;part:"bar";match:"status-"+root.mode}
    Row {
        anchors.left: parent.left
        anchors.leftMargin: -12
        anchors.verticalCenter: parent.verticalCenter
        spacing: 2
        Image {
            width: 57
            height: width
            source: root.ui.resourcesModel.leaf
            anchors.verticalCenter: parent.verticalCenter
        }
        ConsoleText {visible: !session.visible;text:"QuickGaming";px:26;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
        Item {width:10;height:1;visible:session.visible}
        ActiveGame {
            id: session
            visible:root.mode==="full" && !!game
            game:root.ui.activeGame
            rest:root.ui.runningGames.slice(1)
            selected:root.ui.headerFocus
            TapHandler {onTapped: root.ui.command("manage")}
            Accessible.onPressAction:root.ui.command("manage")
            compact:true
            anchors.verticalCenter:parent.verticalCenter
        }
    }
    Row {
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        spacing: 25
        Symbol {name:"search";size:25;anchors.verticalCenter:parent.verticalCenter;visible:root.mode==="full" && root.showSearch}
        Symbol {name:"download";size:24;anchors.verticalCenter:parent.verticalCenter;visible:!root.ui.sheet && !root.ui.popup}
        Row {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 9
            Symbol {name:"gamepad-2";visible:root.mode!=="full";size:30;anchors.verticalCenter:parent.verticalCenter}
            Symbol {name:root.mode==="full"?"settings":"battery-full";size:root.mode==="full"?25:29;anchors.verticalCenter:parent.verticalCenter}
        }
        ConsoleText {text:"21:48";px:24;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
        Item {
            width: 44;height:44
            Cover {file:root.ui.art["1977170"].still1;width:44;corner:22}
            Rectangle {x:32;y:32;width:14;height:14;radius:7;color:"#67e7a1";border.width:2;border.color:"#142124"}
        }
    }
}
