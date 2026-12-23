pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

RowLayout {
    id: root
    required property int action
    required property string caption
    property var device: Controllers.driver || Controllers.pad
    Layout.fillWidth:false
    Layout.preferredWidth:implicitWidth
    property bool prominent:false
    property bool actionable:false
    signal activated()
    property color foreground: Theme.textPrimary
    property real factor: SettingsPreferences.accessibility.textScale
    property string keyboardSymbol:""
    readonly property int physical: Controllers.promptButton(device,action)
    readonly property bool pointer: Controllers.method==="pointer"
    readonly property bool keyboard: Controllers.method==="keyboard" || Controllers.promptStyle==="keyboard" || !device || Controllers.overlayBlocked
    readonly property string symbol: {
        if (pointer) return action===0?"↖":action===1?"‹":""
        if (keyboard) return keyboardSymbol || ["↵","Esc","F","S","Tab","F1","Menu","O","I","Q","E","↑","↓","←","→"][action] || ""
        return physical<0 ? "" : Controllers.promptName(physical,device)
    }
    spacing: Math.round(8*root.factor)
    Accessible.role: actionable?Accessible.Button:Accessible.StaticText
    Accessible.onPressAction:if(actionable)activated()
    HoverHandler {id:hover;enabled:root.actionable;cursorShape:Qt.PointingHandCursor}
    TapHandler { id:tap;enabled:root.actionable;onTapped:root.activated() }
    opacity:tap.pressed?.6:hover.hovered || prominent || SettingsPreferences.accessibility.increaseContrast?1:.91
    Behavior on opacity { NumberAnimation {duration:ShellMotion.duration(90)} }
    Accessible.name: symbol+" "+caption
    Rectangle {
        visible: root.symbol.length > 0
        implicitHeight: Math.round((root.prominent?26:24)*root.factor)
        implicitWidth: !root.keyboard && mark.face ? implicitHeight : Math.ceil(Math.max(implicitHeight,mark.implicitWidth+(root.keyboard?12:7)))
        radius: root.keyboard || root.physical>=9 ? height*.275 : height/2
        color: root.foreground
        ControllerGlyph {
            id: mark
            anchors.fill: parent
            text: root.symbol
            color: Theme.luma(root.foreground) > .5 ? "#141521" : "white"
            pixels: (root.keyboard ? 12 : mark.face ? 16 : 14)*root.factor
        }
    }
    Text {
        Layout.fillWidth: true
        visible: root.caption!==""
        text: root.caption
        color: root.foreground
        font.family:"SF Pro Text"
        font.pixelSize: Math.round((root.prominent?15:14)*root.factor)
        font.weight: root.prominent ? Font.DemiBold : Font.Medium
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
}
