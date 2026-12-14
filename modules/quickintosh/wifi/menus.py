"""Install shared network menus and filtered high-resolution icons."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
components = root / 'components'
bar = root / 'ui/topbar/statusarea'
shutil.copytree(here / 'symbols', root / 'assets/icons/connections')
with (components / 'qmldir').open('a') as manifest:
    for file in sorted(here.glob('Connection*.qml')):
        shutil.copyfile(file, components / file.name)
        kind = 'singleton ' if file.stem == 'ConnectionIconContrast' else ''
        manifest.write(f'\n{kind}{file.stem} {file.name}\n')

# Preserve the host's row model, device actions and coordinate mapping.
for wifi in [True, False]:
    name = 'Wifi' if wifi else 'Bluetooth'
    for settings in [True, False]:
        path = (root / f'ui/settings/pages/{name}Page.qml' if settings else
                bar / f'controlcenter/panels/CC{name}Panel.qml')
        s = path.read_text()
        a = s.index('    component CtxItem:')
        b = s.index('    Loader {', s.index('active: root._ctxNet', a)) if settings and wifi else s.rindex('}')
        target = 'root._ctxNet' if wifi else 'root._ctxDevice'
        action = '''if (!root._ctxNet) return
            if (root._ctxNet.active) {
                root._disconnectingSSID = root._ctxNet.ssid
                NetworkManager.disconnectFromNetwork()
            } else {
                root._connectingSSID = root._ctxNet.ssid
                NetworkManager.connectToNetwork(root._ctxNet.ssid, "")
            }''' if wifi else 'if (root._ctxDevice) BluetoothState.toggleConnection(root._ctxDevice)'
        forget = 'NetworkManager.forgetNetwork(root._ctxNet.ssid)' if wifi else 'BluetoothState.forgetDevice(root._ctxDevice)'
        removable = 'NetworkManager.networksKnown.includes(root._ctxNet)' if wifi else 'root._ctxDevice.paired'
        label = 'I18n.tr("Oublier ce réseau")' if wifi else '(I18n.lang === "pt_BR" ? "Esquecer dispositivo" : I18n.tr("Supprimer"))'
        s = s[:a] + f'''    ConnectionMenu {{
        parent: root
        visible: !!{target}
        pointerX: root._ctxX
        pointerY: root._ctxY
        command: {target}?.{"active" if wifi else "connected"} ? I18n.tr("Déconnecter") : I18n.tr("Connecter")
        removable: !!{target} && {removable}
        removal: {label}
        onDismissed: root.closeContextMenu()
        onExecute: {{
            {action}
        }}
        onForget: if ({target}) {forget}
    }}

''' + s[b:]
        if not settings:
            if wifi:
                s = s.replace('needsKeyboard:       _passwordForSSID', 'needsKeyboard:       !!_ctxNet || _passwordForSSID')
            else:
                s = s.replace('    signal closeRequested()', '    readonly property bool needsKeyboard: !!_ctxDevice\n    signal closeRequested()')
            s = s.replace('    signal closeRequested()', '''    signal closeRequested()
    onVisibleChanged: if (!visible) closeContextMenu()''')
        def icon(match):
            segment = match[0]
            if not any(key in segment for key in ('signalIcon', 'deviceIcon')):
                return segment
            return segment.replace('CFVI {', 'ConnectionIcon {').replace('Theme.accent : "#fff"', 'ConnectionIconContrast.activeInk : (Theme.isLight ? "#202125" : "#fff")').replace('color: Theme.accent','color: ConnectionIconContrast.activeInk')
        s = re.sub(r'CFVI \{[^{}]+\}', icon, s)
        assert 'ConnectionIcon {' in s
        s = s.replace('? "#fff" : "#25ffffff"', '? "#fff" : (Theme.isLight ? "#18000000" : "#25ffffff")')
        path.write_text(s)

# The tint pass samples the reduced texture, so filter that layer too.
for path in bar.rglob('*.qml'):
    if 'spotlight' in path.parts:
        continue
    s = path.read_text()
    if path.name == 'Bluetooth.qml':
        s = s.replace('VectorImage {', 'Image {').replace('bluetooth/bluetooth.svg','connections/bluetooth.png')
        s = s.replace('preferredRendererType: VectorImage.CurveRenderer','smooth: true; mipmap: true')
    if 'bar-tint.frag.qsb' in s:
        s = s.replace('layer.mipmap: false', 'layer.mipmap: true')
        if path.name in ('StatusArea.qml','Wifi.qml','Bluetooth.qml'):
            s = s.replace('Math.max(64,Math.ceil(width*Screen.devicePixelRatio*3))','Math.ceil(width*Screen.devicePixelRatio*4)')
            s = s.replace('Math.max(64,Math.ceil(height*Screen.devicePixelRatio*3))','Math.ceil(height*Screen.devicePixelRatio*4)')
        path.write_text(s)

# Preloaded status panels outlive their window. Clear stale right-click targets.
def edit(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f'Unexpected {path.name}: {old}')
    path.write_text(text.replace(old, new))


edit(bar / 'StatusSubMenuWindow.qml', '    property bool needsKeyboard: false',
     '''    property bool needsKeyboard: false
    onOpenedChanged: {
        if (!opened && loader.item && loader.item.hasOwnProperty("connectivityPanel"))
            loader.item.closeContextMenu()
    }''')
for name, flag in [('Wifi', 'wifiOpened'), ('Bluetooth', 'btOpened')]:
    anchor = f'onCloseRequested: root.{flag} = false'
    edit(bar / 'controlcenter/ControlCenter.qml', anchor, anchor + '''
                                                Connections {
                                                    target: root
                                                    function on''' + flag[0].upper() + flag[1:] + '''Changed() {
                                                        if (!root.''' + flag + ''') ''' + ('_wPanel' if name == 'Wifi' else '_btPanel') + '''.closeContextMenu()
                                                    }
                                                }''')
