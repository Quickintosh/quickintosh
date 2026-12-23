import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

Button {
    id: control
    required property string glyph
    required property string label
    property bool help: false
    implicitWidth: 30
    implicitHeight: 30
    readonly property bool disclosure: glyph === "chevron"
    property bool expanded: false
    Layout.leftMargin: disclosure ? -10 : 0
    padding: 0
    rotation: disclosure && expanded ? 90 : 0
    Behavior on rotation { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
    hoverEnabled: true
    display: AbstractButton.IconOnly
    icon.source: Qt.resolvedUrl("../island-shelf/icons/review/" + glyph + ".png")
    // Shelf artwork occupies 368 of 512 pixels, including transparent padding.
    icon.width: disclosure ? 17 : 22
    icon.height: disclosure ? 17 : 22
    icon.color: hovered || down || visualFocus ? Theme.accent : Theme.textSecondary
    Accessible.name: label
    SettingsTip { visible: control.help && control.hovered && !control.down; text: control.label }
    background: Rectangle {
        radius: width/2
        color: Qt.alpha(Theme.accent, control.down ? .24 : control.hovered ? .10 : 0)
        border.width: control.visualFocus ? 2 : 0
        border.color: Theme.accent
    }
}
