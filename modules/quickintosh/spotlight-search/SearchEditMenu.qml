import QtQuick
import QtQuick.Controls.Basic
import qs.services

Menu {
    id: root
    required property var field
    objectName: 'launcher-search-edit-menu'
    width: 220
    padding: 5
    readonly property color ink: Theme.isLight ? '#202024' : '#f2f2f5'
    readonly property color muted: Theme.isLight ? '#77777c' : '#94949b'
    background: Rectangle {
        radius: 10
        color: Theme.isLight ? '#fcfcfd' : '#29292e'
        border.width: 1
        border.color: Theme.isLight ? '#1a000000' : '#21ffffff'
    }
    delegate: MenuItem {
        id: entry
        implicitHeight: 30
        leftPadding: 10
        rightPadding: 10
        contentItem: Text {
            text: entry.text
            font.family: 'SF Pro Text'
            font.pixelSize: 13
            color: !entry.enabled ? root.muted : entry.highlighted ? 'white' : root.ink
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 6
            color: entry.highlighted && entry.enabled ? '#0a74e8' : 'transparent'
        }
    }
    function openAt(item, px, py) {
        const position = item.mapToItem(parent, px, py)
        x = Math.max(6, Math.min(position.x, parent.width - width - 6))
        y = Math.max(6, Math.min(position.y, parent.height - implicitHeight - 6))
        open()
    }
    Action { text: qsTr('Undo'); enabled: root.field.canUndo; onTriggered: root.field.undo() }
    Action { text: qsTr('Redo'); enabled: root.field.canRedo; onTriggered: root.field.redo() }
    MenuSeparator { contentItem: Rectangle { implicitHeight: 1; color: Theme.isLight ? '#16000000' : '#21ffffff' } }
    Action { text: qsTr('Cut'); enabled: root.field.selectedText.length > 0 && !root.field.readOnly; onTriggered: root.field.cut() }
    Action { text: qsTr('Copy'); enabled: root.field.selectedText.length > 0; onTriggered: root.field.copy() }
    Action { text: qsTr('Paste'); enabled: root.field.canPaste && !root.field.readOnly; onTriggered: root.field.paste() }
    Action { text: qsTr('Delete'); enabled: root.field.selectedText.length > 0 && !root.field.readOnly; onTriggered: root.field.remove(root.field.selectionStart, root.field.selectionEnd) }
    MenuSeparator { contentItem: Rectangle { implicitHeight: 1; color: Theme.isLight ? '#16000000' : '#21ffffff' } }
    Action { text: qsTr('Select All'); enabled: root.field.length > 0; onTriggered: root.field.selectAll() }
}
