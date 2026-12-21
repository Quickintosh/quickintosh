"""Use native maximize/minimize requests and PNG traffic lights for shell windows."""
from pathlib import Path
import json
import shutil
import sys

root = Path(sys.argv[1])
theme = Path(sys.argv[2])/'share/themes/MacTahoe-Dark/gtk-3.0/windows-assets'
here = Path(__file__).parent
python = sys.argv[3]
(root/'components/WindowControls.qml').write_text((here/'WindowControls.qml').read_text().replace('@PYTHON@', python))
assets = root/'assets/window-controls'
assets.mkdir(exist_ok=True)
for kind in ['close', 'minimize', 'maximize', 'restore']:
    for state in ['', '-hover', '-active']:
        name = f'titlebutton-{kind}{state}-dark@2.png'
        shutil.copyfile(theme/name, assets/name)

# The native control gallery must allow its green control to maximize.
# The widget gallery is a layer panel without native traffic lights.
for name in ['ui/topbar/statusarea/controlcenter/ControlGallery.qml']:
    p = root/name
    s = p.read_text()
    import re
    s, n = re.subn(r'\s*maximumSize:\s*Qt.size\(820,\s*(?:600|620)\)', '', s)
    assert n == 1, name
    s = s.replace('minimumSize: Qt.size(820, 600)', 'minimumSize: Qt.size(600, 360)')
    p.write_text(s)

# The installer previously dispatched against whichever window had focus.
p = root/'installer.qml'
s = '//@ pragma AppId org.quickintosh.Installer\n' + p.read_text()
s = s.replace('minimumSize: Qt.size(860, 560)', 'minimumSize: Qt.size(600, 360)')
a = s.index('                    Item {\n                        id: _trafficLights')
b = s.index('\n                    Item {', a + 30)
# Both the sidebar header and the page title support drag and double-click.
title_gestures = '''                        Item {
                            anchors.fill:parent
                            TapHandler{onDoubleTapped:installerControls.toggleMaximize()}
                            DragHandler{target:null;onActiveChanged:if(active)root.startSystemMove()}
                        }
'''
s = s[:a] + '''                    Item {
                        Layout.fillWidth:true;Layout.preferredHeight:24;Layout.topMargin:16;Layout.leftMargin:16
                        Shortcut{sequence:"F11";autoRepeat:false;onActivated:installerControls.toggleMaximize()}
''' + title_gestures + '''                        WindowControls{id:installerControls;window:root;anchors.left:parent.left;anchors.verticalCenter:parent.verticalCenter;onCloseRequested:Qt.quit()}
                    }
''' + s[b:]
title = '                            text: root.currentItem ? root.currentItem.name : ""'
assert s.count(title) == 1
s = s.replace(title, title + '\n' + title_gestures.rstrip())
p.write_text(s)

translations = {
    'en': {'Maximize Window': 'Maximize Window', 'Restore Window': 'Restore Window'},
    'pt_BR': {'Maximize Window': 'Maximizar janela', 'Restore Window': 'Restaurar janela'},
    'es': {'Maximize Window': 'Maximizar ventana', 'Restore Window': 'Restaurar ventana'},
}
for lang, entries in translations.items():
    p = root/f'assets/i18n/{lang}.json'
    if p.exists():
        data = json.loads(p.read_text()); data.update(entries)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1)+'\n')

from dock_integration import integrate_dock
integrate_dock(root, python)
