"""Keep password markers deterministic and render input outside glass masking."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / 'ui/lockscreen/LockSurface.qml'
s = p.read_text()
# The input is authoritative. Retiring delegates on a timer can leave extra
# dots when clearing and immediately typing again.
start = s.index('                ListModel { id: passwordDots }')
end = s.index('                CFClippingRect {', start)
s = s[:start] + s[end:]
start = s.index('                                    model: passwordDots')
end = s.index('                                        Rectangle {', start)
s = s[:start] + '''                                    model: passInput.length
                                    delegate: Item {
                                        width: 12 * root.layoutScale
                                        height: 12 * root.layoutScale
                                        property real grow: 0
                                        Component.onCompleted: grow = 1
                                        Behavior on grow { NumberAnimation { duration: root.reduceMotion ? 1 : 160; easing.type: Easing.OutCubic } }
''' + s[end:]
start = s.index('                                        Timer {', start)
end = s.index('\n                                    }', start)
s = s[:start] + s[end:]
s = s.replace('                            passField.syncDots()\n', '', 1)
s = s.replace('                                passField.syncDots()', '                                passInput.cursorPosition = passInput.length', 1)
# NoEcho has no visible character positions. A click can put the cursor
# at zero. Let Qt handle selections, IME composition and normal deletion.
s = s.replace('                        onActiveFocusChanged: {', '''                        function moveToEnd() {
                            if (!inputMethodComposing && selectionStart === selectionEnd)
                                cursorPosition = length
                        }
                        TapHandler { onTapped: passInput.moveToEnd() }
                        onActiveFocusChanged: {
                            if (activeFocus) moveToEnd()''', 1)
s = s.replace('if (!activeFocus && !root.unlocking)', 'if (enabled && !activeFocus && !root.unlocking)', 1)
s = s.replace('                            passField.engaged = true\n                            if (event.key', '''                            passField.engaged = true
                            if (event.key === Qt.Key_Backspace && cursorPosition === 0 && length > 0)
                                moveToEnd()
                            if (event.key''', 1)
s = s.replace('    property bool controlCenterOpen: false', '''    property bool controlCenterOpen: false
    onControlCenterOpenChanged: {
        if (!controlCenterOpen && !root.unlocking && passInput.enabled) {
            passInput.forceActiveFocus()
            passInput.moveToEnd()
        }
    }''', 1)
s = s.replace('function onFailed() { passField.engaged = true;', 'function onFailed() { passInput.clear(); passField.submitPressed = false; passField.engaged = true; Qt.callLater(function() { passInput.forceActiveFocus() });')
# Only the background glass needs rounded masking. Keep text and dots outside the mask.
s = s.replace('                CFClippingRect {\n                    id: pill\n                    rasterScale:2\n                    antialiasing:true', '                Item {\n                    id: pill\n                    // Rounded geometry belongs to the glass background.')
# Preserve the width transition; use scalable text and antialiased markers.
a = s.index('                id: passField')
b = s.index('            Text {\n                id: subtitleLabel', a)
b = s.index('\n            }', b)
field_height = 'height: 36 * root.layoutScale'
# The pill moves during engagement. Keep small glyphs scalable throughout.
field = s[a:b].replace(field_height, 'height: Math.max(36, Math.round(36 * root.layoutScale))')
field = field.replace('width: (passInput.text.length > 0 || engaged ? 236 : 210) * root.layoutScale',
                      'width: (passInput.text.length > 0 || engaged ? 236 : 210) * Math.max(0.9, root.layoutScale)')
field = field.replace('font.family: "SF Pro Display"', 'font.family: "SF Pro Text"')
field = field.replace('renderType: Text.NativeRendering', 'renderType: Text.QtRendering')
field = field.replace('                            renderType: Text.QtRendering',
                      '                            font.weight: Font.Medium\n                            renderType: Text.QtRendering\n                            renderTypeQuality: Text.VeryHighRenderTypeQuality')
field = field.replace('                font.pixelSize: 12 * root.layoutScale',
                      '                font.pixelSize: Math.max(13, Math.round(13 * root.layoutScale))\n                renderTypeQuality: Text.VeryHighRenderTypeQuality')
field = field.replace('font.pixelSize: 14 * root.layoutScale', 'font.pixelSize: Math.max(15, Math.round(15 * root.layoutScale))')
field = field.replace('Qt.rgba(1, 1, 1, 0.68)', 'Qt.rgba(1, 1, 1, 0.96)')
field = field.replace('Qt.rgba(1, 1, 1, 0.65)', 'Qt.rgba(1, 1, 1, 0.92)')
field = field.replace('                                            color: "white"', '                                            antialiasing: true\n                                            color: "white"')
s = s[:a] + field + s[b:]
s = s.replace("                    radius: height / 2\n\n                    Glass {", "                    readonly property real radius: height / 2\n\n                    Glass {", 1)
for token in ('model: passInput.length', 'onTapped: passInput.moveToEnd()', 'event.key === Qt.Key_Backspace', 'onControlCenterOpenChanged:'):
    if s.count(token) != 1:
        raise ValueError(f"Missing lock input binding: {token}")
if 'passwordDots' in s or 'syncDots()' in s:
    raise ValueError('Unexpected legacy marker state')
p.write_text(s)
