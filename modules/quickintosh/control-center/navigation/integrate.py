"""Install navigation only in Control Center delegates, never standalone panels."""
from pathlib import Path
import re
import sys

path = Path(sys.argv[1]) / "ui/topbar/statusarea/controlcenter/ControlCenter.qml"
source = path.read_text()


def insert(anchor, code):
    global source
    if source.count(anchor) != 1:
        raise ValueError(f"Expected one Control Center anchor: {anchor}")
    source = source.replace(anchor, anchor + code)


insert("WlrLayershell.keyboardFocus: ", "root.opened && (root.subOpened || root.playerExpanded) ? WlrKeyboardFocus.Exclusive : ")

# Replace the upstream per-tile lists of other panels. A tile that expands
# in place keeps its surface while it shrinks. All siblings return together.
insert("property bool themeClosing: false", """
    readonly property bool gridCovered: subOpened || playerExpanded || themeClosing
        || wifiClosing || btClosing || playerClosing || timerClosing || alarmClosing || stopwatchClosing""")
source, count = re.subn(
    r"(?m)^ +hideCause: *root\.\w+(?: *\|\| *root\.\w+)*\n", "", source)
if not count:
    raise ValueError("Missing Control Center tile visibility rules")
source, count = re.subn(
    r"property bool hideCause: .*", """property bool ownsPanel: false
                        readonly property bool hideCause: root.gridCovered && !ownsPanel""", source)
if count != 1:
    raise ValueError("Expected one BoxButton visibility binding")

# Appearance fades out faster than the expanding tiles shrink. Release the
# grid as soon as that surface disappears, keeping the timer as a fallback.
insert("id: themeFan", """
                        onVisibleChanged: if (!visible && root.themeClosing) {
                            _themeCloseTimer.stop()
                            root.themeClosing = false
                        }""")

insert("id: ccContent", """
                    property var currentBack: null
                    Keys.onShortcutOverride: event => {
                        if (currentBack?.visible && event.key === Qt.Key_Escape) event.accepted = true
                    }
                    Keys.onEscapePressed: event => {
                        if (currentBack?.visible) {
                            event.accepted = true
                            if (!event.isAutoRepeat) currentBack.goBack()
                        }
                    }
                    component PanelBack: MouseArea {
                        id: back
                        required property string stateKey
                        property var panel: null
                        anchors.fill: parent
                        z: -1
                        visible: root.opened && root[stateKey] && !ControlCatalog.galleryOpen
                        acceptedButtons: Qt.RightButton

                        function goBack() {
                            if (panel && (panel._ctxNet || panel._ctxDevice)) {
                                panel.closeContextMenu()
                                return
                            }
                            if (panel && panel._passwordForSSID) {
                                const field = ccContent.Window.window.activeFocusItem
                                if (field instanceof TextInput && field.echoMode === TextInput.Password)
                                    field.clear()
                                panel._passwordForSSID = ""
                                return
                            }
                            root[stateKey] = false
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
                            ccContent.currentBack = back
                            if (!panel?.needsKeyboard) forceActiveFocus(Qt.OtherFocusReason)
                        }
                        Keys.onShortcutOverride: event => {
                            if (event.key === Qt.Key_Escape) event.accepted = true
                        }
                        Keys.onEscapePressed: event => {
                            event.accepted = true
                            if (!event.isAutoRepeat) goBack()
                        }
                        Connections {
                            target: back.panel
                            function onNeedsKeyboardChanged() {
                                Qt.callLater(back.focusBack)
                            }
                        }
                    }
""")
insert("id: musicWidget", """
                                ownsPanel: root.playerExpanded || root.playerClosing
                                PanelBack { stateKey: "playerExpanded" }""")
for name in ("wifi", "bt", "timer", "alarm", "stopwatch", "theme"):
    anchor = "id: themeFan" if name == "theme" else f"id: {name}Widget"
    panel = {"wifi": "; panel: _wPanel", "bt": "; panel: _btPanel"}.get(name, "")
    insert(anchor, f'\n                                PanelBack {{ stateKey: "{name}Opened"{panel} }}')
    if name != "theme":
        insert(anchor, f'\n                                ownsPanel: root.{name}Opened || root.{name}Closing')

path.write_text(source)
