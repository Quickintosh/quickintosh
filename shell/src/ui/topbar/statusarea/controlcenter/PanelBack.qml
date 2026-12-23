import QtQuick
import QtQuick.Controls
import qs.services

// Closes a panel with the right button or Escape, one step at a time: first its context
// menu, then its password field, then the panel.
MouseArea {
    id: back
    required property ExpandingPanel panel
    property var content: null
    required property bool shown
    signal activated()
    anchors.fill: parent
    z: -1
    visible: back.shown && back.panel.opened && !ControlCatalog.galleryOpen
    acceptedButtons: Qt.RightButton

    function goBack() {
        if (content && (content._ctxNet || content._ctxDevice)) {
            content.closeContextMenu()
            return
        }
        if (content && content._passwordForSSID) {
            const field = back.Window.window.activeFocusItem
            if (field instanceof TextInput && field.echoMode === TextInput.Password)
                field.clear()
            content._passwordForSSID = ""
            return
        }
        panel.opened = false
    }

    // Left-only controls pass right clicks through. Leave those hits alone.
    function interactive(item, x, y) {
        for (const child of item.children) {
            if (child === back || !child.visible || !child.enabled || child.opacity === 0)
                continue
            const p = item.mapToItem(child, x, y)
            if (!child.contains(p)) continue
            if (child instanceof Control || child instanceof TextInput ||
                (child instanceof MouseArea && (child.width < width || child.height < height)) ||
                interactive(child, p.x, p.y)) return true
        }
        return false
    }
    onClicked: mouse => {
        if (!interactive(parent, mouse.x, mouse.y)) goBack()
    }
    onVisibleChanged: if (visible) Qt.callLater(focusBack)
    function focusBack() {
        if (!visible) return
        back.activated()
        if (!content?.needsKeyboard) forceActiveFocus(Qt.OtherFocusReason)
    }
    Keys.onShortcutOverride: event => {
        if (event.key === Qt.Key_Escape) event.accepted = true
    }
    Keys.onEscapePressed: event => {
        event.accepted = true
        if (!event.isAutoRepeat) goBack()
    }
    Connections {
        target: back.content
        function onNeedsKeyboardChanged() {
            Qt.callLater(back.focusBack)
        }
    }
}
