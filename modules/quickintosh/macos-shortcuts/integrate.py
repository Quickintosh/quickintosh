"""Restore application windows selected through the Command/Alt switcher."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'ui/switcher/WindowSwitcher.qml'
s=p.read_text()
anchor="                Hyprland.dispatch('hl.dsp.focus({ window = \"address:' + t.addr + '\" })')"
assert anchor in s
s=s.replace(anchor,'''                if (t.ws < 0) {
                    restoreHidden.command=['hyprctl','eval',
                        'if hl._quickintoshMacState then hl._quickintoshMacState.restore('+JSON.stringify(t.addr)+') end']
                    restoreHidden.running=true
                    return
                }
'''+anchor)
s=s.replace('    Timer {\n        id: focusTimer', '    Process { id: restoreHidden }\n\n    Timer {\n        id: focusTimer')
p.write_text(s)
here=Path(__file__).parent
(root/'services/MacKeyboard.qml').write_text((here/'MacKeyboard.qml').read_text())
p=root/'services/qmldir';p.write_text(p.read_text()+'\nsingleton MacKeyboard MacKeyboard.qml\n')
p=root/'shell.qml';s=p.read_text();assert '    id: appRoot' in s
p.write_text(s.replace('    id: appRoot','    id: appRoot\n    property var macKeyboard: MacKeyboard',1))
