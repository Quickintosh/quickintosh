pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import qs.services

// A real button so mouse, keyboard, accessibility and SpatialFocus share one action.
Button {
    id: control
    required property var panel
    property string glyph: ""
    property bool prominent: false
    property bool single: true
    readonly property bool roundFocus:true
    property bool flatStyle: false
    property bool marked: false
    property real extent: prominent ? 48 : 38
    property real iconSize: prominent ? 24 : 18
    property real turn: 0
    readonly property color ink: prominent ? (panel.immersive ? "#10141c":Theme.window) : panel.ink
    readonly property real size: Math.round(extent * panel.factor)
    implicitWidth: single ? size : contentItem.implicitWidth + 28
    implicitHeight: size
    Layout.minimumWidth: single ? size : Math.round(45 * panel.factor)
    padding: 0
    hoverEnabled: true
    opacity: enabled ? 1 : .42
    Accessible.name: text
    Accessible.selected: marked
    ToolTip.visible: hovered && single
    ToolTip.text: text
    ToolTip.delay: 450
    onActiveFocusChanged: if (activeFocus) panel.navigator.reveal(control)
    background: Rectangle {
        radius: height / 2
        color: control.prominent ? Qt.alpha(control.panel.ink,control.down ? .7 : control.hovered ? .86 : 1)
            : control.marked ? (control.panel.immersive?"#32ffffff":Qt.alpha(Theme.accent,.26))
            : control.hovered || control.down ? Qt.alpha(control.panel.ink,control.down ? .22 : .14)
            : control.flatStyle ? "transparent" : control.panel.fill
        border.width: control.visualFocus ? 2 : (control.marked || control.panel.contrast) ? 1 : 0
        border.color: control.visualFocus || control.marked ? (control.panel.immersive ? "white":Theme.accent) : control.panel.edge
        Behavior on color { ColorAnimation { duration: GameMotion.duration(100) } }
    }
    contentItem: RowLayout {
        spacing: control.single ? 0 : 7
        Item { Layout.fillWidth: true }
        Image {
            visible: !!control.glyph
            Accessible.ignored: true
            source: control.glyph ? Quickshell.shellDir + "/assets/icons/" + control.glyph + ".svg" : ""
            Layout.preferredWidth: Math.round(control.iconSize * control.panel.factor)
            Layout.preferredHeight: Layout.preferredWidth
            sourceSize: Qt.size(Layout.preferredWidth * Screen.devicePixelRatio, Layout.preferredWidth * Screen.devicePixelRatio)
            fillMode: Image.PreserveAspectFit
            rotation: control.turn
            layer.enabled: visible && control.ink.r < .93
            layer.effect: MultiEffect { colorization: 1; colorizationColor: control.ink }
        }
        Text {
            visible: !control.single
            text: control.text
            textFormat: Text.PlainText
            font.family: "SF Pro Text"
            font.pixelSize: Math.round(14 * control.panel.factor)
            font.weight: Font.Medium
            color: control.ink
            elide: Text.ElideRight
            Layout.maximumWidth: Math.max(0,control.width - 18 - (control.glyph ? control.iconSize * control.panel.factor + 7 : 0))
        }
        Item { Layout.fillWidth: true }
    }
}
