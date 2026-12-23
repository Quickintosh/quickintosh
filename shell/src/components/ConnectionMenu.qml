pragma ComponentBehavior: Bound
import qs as PadUI
import qs.services as PadServices
import QtQuick
import QtQuick.Effects
import qs.services

FocusScope {
    id: menu

PadUI.ControllerScope {
        area: "connection"
        scope: menu
        priority: 96
        active: menu.visible
        onDismissed: { menu.dismissed() }
        autoSelect:false
        handler: code=>{
            if(code===1)menu.dismissed()
            else if(code===0 && menu.current>=0)menu.choose(menu.current)
            else if(menu.options.length) {
                const index=menu.options.indexOf(menu.current)
                menu.current=menu.options[(index+menu.options.length+(code===11?-1:1))%menu.options.length]
            }
            return true
        }
    }
    required property real pointerX
    required property real pointerY
    required property string command
    required property string removal
    required property bool removable
    property string extraLabel: ""
    property string copyLabel: ""
    property bool commandEnabled: true
    readonly property var options: (commandEnabled ? [0] : []).concat(extraLabel ? [2] : [],copyLabel ? [3] : [],removable ? [1] : [])
    signal extra()
    signal copyAddress()
    signal dismissed()
    signal execute()
    signal forget()
    anchors.fill: parent
    z: 1000
    property int current: -1
    readonly property bool light: Theme.isLight
    onVisibleChanged: {
        current = -1
        if (visible) forceActiveFocus(Qt.PopupFocusReason)
    }
    onRemovableChanged: current = -1
    function choose(index) {
        if (index === 0 && commandEnabled) execute()
        else if (index === 2 && extraLabel) extra()
        else if (index === 3 && copyLabel) copyAddress()
        else if (index === 1 && removable) forget()
        else return
        dismissed()
    }
    Keys.onPressed: event => {
        switch (event.key) {
        case Qt.Key_Escape: dismissed(); break
        case Qt.Key_Up: current = options[current < 0 ? options.length-1 : (options.indexOf(current)+options.length-1)%options.length]; break
        case Qt.Key_Down: current = options[(options.indexOf(current)+1)%options.length]; break
        case Qt.Key_Return:
        case Qt.Key_Enter:
        case Qt.Key_Space: choose(current); break
        default: return
        }
        event.accepted = true
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.AllButtons
        onClicked: menu.dismissed()
        onWheel: event => event.accepted = true
    }
    Rectangle {
        id: card
        width: Math.min(menu.width - 16, MenuBarMetrics.menuWidth(rows, 180, 320))
        height: rows.implicitHeight + 12
        x: Math.max(8, Math.min(menu.pointerX, menu.width - width - 8))
        y: Math.max(8, Math.min(menu.height - height - 8,
            menu.pointerY + height + 8 <= menu.height ? menu.pointerY : menu.pointerY - height))
        radius: 12
        color: MenuBarMetrics.submenuFill
        border.color: MenuBarMetrics.submenuBorder
        RectangularShadow {
            anchors.fill: parent
            z: -1
            radius: 12
            blur: 18
            offset.y: 5
            color: "#48000000"
        }
        Column {
            id: rows
            x: 6
            y: 6
            width: parent.width - 12
            ActionRow { index: 0; label: menu.command; visible: menu.commandEnabled }
            ActionRow { index: 2; label: menu.extraLabel; visible: !!menu.extraLabel }
            ActionRow { index: 3; label: menu.copyLabel; visible: !!menu.copyLabel }
            Item {
                visible: menu.removable
                width: parent.width
                height: 9
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    height: 1
                    color: MenuBarMetrics.menuBorder
                }
            }
            ActionRow { index: 1; label: menu.removal; visible: menu.removable }
        }
    }
    component ActionRow: Rectangle {
        id: row
        required property int index
        required property string label
        readonly property bool selected: menu.current === index
        width: parent.width
        implicitWidth: caption.implicitWidth + 20
        height: MenuBarMetrics.menuRowHeight
        radius: 6
        color: selected ? MenuBarMetrics.menuHighlight : "transparent"
        Accessible.role: Accessible.MenuItem
        Accessible.name: label
        Accessible.onPressAction: menu.choose(index)
        Text {
            id: caption
            anchors.fill: parent
            anchors.leftMargin: 10
            anchors.rightMargin: 10
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
            text: row.label
            font.family: "SF Pro Text"
            font.pixelSize: 13
            color: row.selected ? (ConnectionIconContrast.luminance(row.color) > 0.179 ? "black" : "white")
                : row.index === 1 ? (menu.light ? "#b32320" : "#ff8b85")
                : menu.light ? "#19191b" : "#fafafa"
        }
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            onPositionChanged: menu.current = row.index
            onExited: if (menu.current === row.index) menu.current = -1
            onClicked: menu.choose(row.index)
        }
    }
}
