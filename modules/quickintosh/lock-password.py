"""Keep password markers deterministic and render input outside glass masking."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / 'ui/lockscreen/LockSurface.qml'
s = p.read_text()
a = s.index('                ListModel { id: passwordDots }')
b = s.index('                CFClippingRect {', a)
s = s[:a] + '''                function syncDots() {} // Markers derive directly from text length.

''' + s[b:]
s = s.replace('model: passwordDots', 'model: passInput.text.length')
s = s.replace('                                        required property bool dying\n', '')
s = s.replace('                                        onDyingChanged: if (dying) { grow = 0; dotGone.start() }\n', '')
s = s.replace('(dying ? 200 : 240)', '240')
a = s.index('                                        Timer {\n                                            id: dotGone')
b = s.index('\n                                    }', a)
s = s[:a] + s[b:]
s = s.replace('function onFailed() { passField.engaged = true;', 'function onFailed() { passInput.clear(); passField.submitPressed = false; passField.engaged = true; Qt.callLater(function() { passInput.forceActiveFocus() });')
# Only the background glass needs rounded masking. Keep text/dots native.
s = s.replace('                CFClippingRect {\n                    id: pill\n                    rasterScale:2\n                    antialiasing:true', '                Item {\n                    id: pill\n                    // Rounded geometry belongs to the glass background.')
# Avoid resampling the entire password field during the authentication pulse.
s = s.replace('xScale: passField.pressed ? 1.045 : 1', 'xScale: 1').replace('yScale: passField.pressed ? 0.86 : 1', 'yScale: 1')
# Preserve the width transition; use scalable text and antialiased markers.
a = s.index('                id: passField')
b = s.index('            Text {\n                id: subtitleLabel', a)
field = s[a:b].replace('renderType: Text.NativeRendering', 'renderType: Text.CurveRendering')
field = field.replace('                                            color: "white"', '                                            antialiasing: true\n                                            color: "white"')
s = s[:a] + field + s[b:]
s = s.replace("                    radius: height / 2\n\n                    Glass {", "                    readonly property real radius: height / 2\n\n                    Glass {", 1)
p.write_text(s)
