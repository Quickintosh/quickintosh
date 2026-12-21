pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
import qs.components

Button {
    id: control
    readonly property real factor: SettingsPreferences.accessibility.textScale
    property string glyph: ""
    property bool selected: false
    property bool round: false
    property bool prominent: false
    property bool flatStyle: false
    property bool centered: true
    property bool iconOnly: false
    property color ink: prominent ? Theme.window : Theme.textPrimary
    readonly property bool focusVisible: activeFocus && (Controllers.method!=="pointer" || visualFocus)
    implicitWidth: iconOnly ? implicitHeight : contentItem.implicitWidth+32
    implicitHeight: Math.max(39,Math.ceil(36*factor))
    Layout.minimumWidth: Math.min(implicitWidth,46)
    padding: 0
    leftPadding: iconOnly ? 0 : 12
    rightPadding: leftPadding
    hoverEnabled: true
    opacity: enabled ? 1 : .48
    Accessible.name: text
    Accessible.selected: selected
    ToolTip.visible: hovered && (iconOnly || label.truncated)
    ToolTip.text: text
    ToolTip.delay: 500
    background: Rectangle {
        radius: control.round ? height/2 : 11
        color: control.prominent ? Theme.textPrimary : Qt.alpha(Theme.textPrimary,
               control.down ? .23 : control.selected ? .145 : control.hovered || control.focusVisible ? .12 : control.flatStyle ? 0 : .073)
        border.width: control.focusVisible ? 2 : control.flatStyle && !control.selected ? 0 : 1
        border.color: control.focusVisible ? Theme.accent : control.selected ? Qt.alpha(Theme.textPrimary,.2) : Theme.separator
        Behavior on color {ColorAnimation {duration:GameMotion.duration(130)}}
    }
    contentItem: RowLayout {
        spacing: 10
        Item {visible:control.centered;Layout.fillWidth:true;Layout.preferredWidth:0}
        GalleryPngIcon {
            visible: !!control.glyph
            size: Math.round(17*control.factor)
            iconName: control.glyph || "play"
            foreground: control.ink
        }
        Text {
            id: label
            visible: !control.iconOnly
            Layout.fillWidth: !control.centered
            Layout.minimumWidth: 0
            Layout.preferredWidth: implicitWidth
            text: control.text
            textFormat: Text.PlainText
            color: control.ink
            elide: Text.ElideRight
            font.family: "SF Pro Text"
            font.pixelSize: Math.round(14*control.factor)
            font.weight: control.selected || control.prominent ? Font.DemiBold : Font.Medium
            horizontalAlignment: control.centered ? Text.AlignHCenter : Text.AlignLeft
        }
        Item {visible:control.centered;Layout.fillWidth:true;Layout.preferredWidth:0}
    }
}
