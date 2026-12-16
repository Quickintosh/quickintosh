import QtQuick
import QtQuick.Controls.Basic
import Quickshell
import qs.services

Button {
    id: control
    required property string glyph
    required property string label
    property bool help: false
    implicitWidth: 30
    implicitHeight: 30
    padding: 5
    hoverEnabled: true
    display: AbstractButton.IconOnly
    icon.source: Quickshell.shellPath("assets/icons/notch/"+glyph+".svg")
    icon.width: 18
    icon.height: 18
    icon.color: Theme.accent
    Accessible.name: label
    SettingsTip { visible: control.help && control.hovered && !control.down; text: control.label }
    background: Rectangle {
        radius: width/2
        color: Qt.alpha(Theme.accent, control.down ? .24 : control.hovered ? .14 : .045)
        border.width: control.visualFocus ? 2 : 0
        border.color: Theme.accent
    }
}
