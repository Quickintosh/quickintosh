"""Mount the same control faces inside regular and session-lock hosts."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
components = root / 'components'
for name in ('PanelLevel', 'PanelToggle'):
    (components / (name+'.qml')).write_text((here / (name+'.qml')).read_text())
    with (components / 'qmldir').open('a') as manifest:
        manifest.write(f'\n{name} {name}.qml\n')


def block(text, at):
    depth = 0
    for i in range(text.index('{', at), len(text)):
        depth += (text[i] == '{') - (text[i] == '}')
        if not depth:
            return i + 1
    raise ValueError(text[at:at+60])


def substitute(text, start, end, replacement):
    padding = text[text.rfind('\n', 0, start)+1:start]
    return text[:start] + replacement.replace('\n', '\n'+padding) + text[end:]


def mount(path, locked):
    text = path.read_text()
    suffix = 'Box' if locked else 'Widget'
    if locked:
        text = text.replace('    property bool enabled: false','    property bool selected: false')
        text = text.replace('boxbutton.enabled','boxbutton.selected').replace('enabled: root.btOn','selected: root.btOn').replace('enabled: root.focusOn','selected: root.focusOn')
        text = text.replace('    readonly property bool wifiOn:', '''    readonly property bool wired: NetworkManager.primaryLinkKind === "ethernet"
    readonly property bool wifiOn:''')
        text = text.replace('color: boxbutton.selected ? "#fff" : "transparent"', 'color: "transparent"')
    for key, kind, state in [('wifi','Network','root.wifiOn'), ('bt','BluetoothRadio','root.btOn' if locked else 'btWidget.btOn'), ('focus','Focus','root.focusOn')]:
        name = key + suffix
        base = text.index('id: '+name+'\n')
        # Preserve the menu host, its hover animation and unlocked long press.
        if locked:
            start = text.index('CFVI {' if key == 'focus' else 'CFClippingRect {',base)
        elif key == 'bt':
            start = text.index('Rectangle {', text.index('opacity: (!root.btOpened && !root.btClosing)',base))
        else:
            start = text.rindex('CFClippingRect {',base,text.index('id: '+key+'Circle',base))
        end = block(text,start)
        if key == 'wifi' or (key == 'focus' and not locked):
            end = block(text,text.index('Column {',end))
        if key == 'bt' and not locked:
            end = block(text,text.index('CFClippingRect {',end))
        extra = '\n    wired: root.wired' if key=='wifi' and locked else ''
        face = f'''PanelToggle {{
    id: {key}Face
    anchors.fill: parent
    kind: PanelToggle.{kind}
    active: {state}{extra}
}}'''
        text = substitute(text,start,end,face)
        start = text.index('onClicked:' if locked else 'function padActivate()',start)
        if locked:
            end = block(text,start) if key=='bt' else text.index('\n',start)
            action = ('enabled: !root.wired\n' if key=='wifi' else '')+f'onClicked: {key}Face.activate()'
        else:
            end = block(text,start)
            action = f'function padActivate() {{ {key}Face.activate() }}'
        text = substitute(text,start,end,action)
    for key, sound in [('display','false'),('volume','true')]:
        if locked:
            base = text.index('visible: root.hasBacklight' if key=='display' else 'yPos: root.hasBacklight')
            start = text.index('CFSlider {',base)
            end = block(text,text.index('CFVI {',block(text,text.index('CFVI {',start))))
        else:
            base = text.index('id: '+key+'Widget\n')
            start = text.index('CFText { id: tahoeControlTitle;',base)
            end = block(text,text.rindex('delegate: BoxButton {',0,base))-1
            end = len(text[:end].rstrip())
        text = substitute(text,start,end,'''PanelLevel {
    anchors.fill: parent
    sound: %s
    backdrop: %s
    restricted: %s
}''' % (sound, 'root.glassBackdrop' if locked else 'ccBackdrop', str(locked).lower()))
    if locked:
        text = text.replace('radius: 25','radius: 26')
    else:
        a = text.index('    readonly property string wifiSSID:')
        text = text[:a]+text[text.index('\n\n',a):]
    if text.count('PanelLevel {') != 2 or text.count('PanelToggle {') != 3:
        raise ValueError(path)
    path.write_text(text)


mount(root/'ui/lockscreen/LockControlCenter.qml', True)
mount(root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml', False)
