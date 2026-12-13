"""Keep password markers deterministic and render input outside glass masking."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / 'ui/lockscreen/LockSurface.qml'
s = p.read_text()
# Keep the original grow/shrink animations, but remove by stable identity.
s = s.replace('ListModel { id: passwordDots }', 'property int nextPasswordDotId: 0\n                ListModel { id: passwordDots }')
s = s.replace('passwordDots.append({ dying: false })', 'passwordDots.append({ dying: false, dotId: ++passField.nextPasswordDotId })')
s = s.replace('required property bool dying', 'required property bool dying\n                                        required property int dotId')
s = s.replace('if (passwordDots.get(i).dying) { passwordDots.remove(i); break }', 'if (passwordDots.get(i).dotId === dotId) { passwordDots.remove(i); break }')
s = s.replace('function onFailed() { passField.engaged = true;', 'function onFailed() { passInput.clear(); passField.submitPressed = false; passField.engaged = true; Qt.callLater(function() { passInput.forceActiveFocus() });')
# Only the background glass needs rounded masking. Keep text/dots native.
s = s.replace('                CFClippingRect {\n                    id: pill\n                    rasterScale:2\n                    antialiasing:true', '                Item {\n                    id: pill\n                    // Rounded geometry belongs to the glass background.')
# Preserve the width transition; use scalable text and antialiased markers.
a = s.index('                id: passField')
b = s.index('            Text {\n                id: subtitleLabel', a)
field = s[a:b].replace('renderType: Text.NativeRendering', 'renderType: Text.CurveRendering')
field = field.replace('                                            color: "white"', '                                            antialiasing: true\n                                            color: "white"')
s = s[:a] + field + s[b:]
s = s.replace("                    radius: height / 2\n\n                    Glass {", "                    readonly property real radius: height / 2\n\n                    Glass {", 1)
p.write_text(s)
