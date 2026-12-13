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

# Replace Settings' separate, inconsistent traffic lights with the same controls.
p = root/'settings.qml'
s = p.read_text()
s = s.replace('minimumSize:Qt.size(820,560)', 'minimumSize:Qt.size(600,360)')
a = s.index('      Row{anchors.left:parent.left;anchors.verticalCenter:parent.verticalCenter;anchors.leftMargin:6;spacing:8')
b = s.index('\n     }\n     TahoeField', a)
s = s[:a] + '''      WindowControls{id:settingsWindowControls;window:window;buttonSize:12;anchors.left:parent.left;anchors.leftMargin:6;anchors.verticalCenter:parent.verticalCenter;onCloseRequested:window.visible=false}''' + s[b:]
s = s.replace("else if(action==='minimize')window.minimized=true", "else if(action==='minimize')settingsWindowControls.minimize()")
s = s.replace('window.minimized=false;window.visible=false;Qt.callLater(()=>window.visible=true)', 'settingsWindowControls.restore();window.visible=true')
p.write_text(s)

# The installer previously dispatched against whichever window had focus.
p = root/'installer.qml'
s = p.read_text()
s = s.replace('minimumSize: Qt.size(860, 560)', 'minimumSize: Qt.size(600, 360)')
a = s.index('                    Item {\n                        id: _trafficLights')
b = s.index('\n                    Item {', a + 30)
s = s[:a] + '''                    Item {
                        Layout.fillWidth:true;Layout.preferredHeight:24;Layout.topMargin:16;Layout.leftMargin:16
                        MouseArea{anchors.fill:parent;onPressed:root.startSystemMove()}
                        WindowControls{window:root;anchors.left:parent.left;anchors.verticalCenter:parent.verticalCenter;onCloseRequested:Qt.quit()}
                    }
''' + s[b:]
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

# Re-map a closed Settings backing window before restoring native focus.
p=root/'settings.qml';s=p.read_text()
s=s.replace('function open(page:string):void{if(page)window.navigate(page);settingsWindowControls.restore();window.visible=true}', 'function open(page:string):void{if(page)window.navigate(page);settingsWindowControls.restore();window.visible=false;Qt.callLater(()=>{window.visible=true;Qt.callLater(()=>settingsWindowControls.focusWindow())})}')
p.write_text(s)
