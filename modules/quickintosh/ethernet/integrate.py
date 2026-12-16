"""Add physical Ethernet alongside Wi-Fi after the status-area passes."""
import json
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
bar = root / 'ui/topbar/statusarea'
services = root / 'services'
panels = bar / 'controlcenter/panels'


def edit(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        raise ValueError(f'{path}: expected one {old!r}')
    path.write_text(s.replace(old, new))


for file in ('wired.py', 'Wired.qml'):
    shutil.copyfile(here / file, services / file)
shutil.copyfile(here / 'EthernetPanel.qml', panels / 'EthernetPanel.qml')
for folder, line in [(services, 'singleton Wired Wired.qml'), (panels, 'EthernetPanel EthernetPanel.qml')]:
    with (folder / 'qmldir').open('a') as f:
        f.write('\n' + line + '\n')

edit(services / 'ShellConfig.qml', 'property bool showWifi:', 'property bool showEthernet: true\n                property bool showWifi:')
edit(services / 'NetworkManager.qml', '_getEthernet.running=true;', '_getEthernet.running=true;Wired.refresh();')
edit(services / 'MenuBarMetrics.qml', "'wifiOpened',", "'wifiOpened','ethernetOpened',")
page = root / 'ui/settings/pages/TopBarPage.qml'
anchor = '        ConfigSwitch {\n            objectName: "menubar-volume-visibility"'
edit(page, anchor, '''        ConfigSwitch {
            objectName: "menubar-ethernet-visibility"
            text: "Ethernet"
            checked: ShellConfig.options.topbar.showEthernet
            onToggled: value => ShellConfig.options.topbar.showEthernet = value
        }

''' + anchor)
catalog = root / 'settingsapp/catalog.json'
data = json.loads(catalog.read_text())
for item in data:
    if item['id'] in ('menubar', 'network'):
        item['keywords'] += ' Ethernet cabo cable'
catalog.write_text(json.dumps(data, ensure_ascii=False, indent=1))
settings = root / 'settingsapp/SettingsContent.qml'
anchor = "   if(pageId==='sharing')result.push"
edit(settings, anchor, '''   if(pageId==='network') {
    for(const d of Wired.links) result.push(card('Ethernet · '+d.device,[
     info('Ethernet',Wired.status(d)),info('MAC',d.mac),info('IPv4',d.ip),info('IPv6',d.ipv6),
     info('Gateway',d.gateway),info('DNS',d.dns),info(Wired.tr('Velocidade','Speed','Velocidad'),d.speed)
    ]))
   }
''' + anchor)
for path in (bar / 'StatusArea.qml', bar.parent / 'TopBar.qml'):
    edit(path, 'signal toggleWifi(int xPos)', 'signal toggleWifi(int xPos)\n    signal toggleEthernet(int xPos)')
edit(bar.parent / 'TopBar.qml', 'onToggleWifi:', 'onToggleEthernet: x => root.toggleEthernet(x)\n                onToggleWifi:')
anchor = '        Item {\n            id: spotlightBtn'
edit(bar / 'StatusArea.qml', anchor, '''        Item {
            id: ethernetButton
            objectName: "menubar-target-ethernetOpened"
            implicitWidth: 16 + 2 * MenuBarMetrics.controlPadding
            implicitHeight: MenuBarMetrics.controlHeight
            Layout.alignment: Qt.AlignVCenter
            visible: ShellConfig.options.topbar.showEthernet && !!Wired.first
            Accessible.role: Accessible.Button
            Accessible.name: "Ethernet · " + Wired.status(Wired.first)
            BarMenuHighlight { active: StatusMenuState.openedPanels.ethernetOpened === true }
            ConnectionIcon {
                anchors.centerIn: parent
                icon: "ethernet.png"
                size: 14
                color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
                opacity: Wired.first?.connected || Wired.cableError ? 1 : 0.4
                anchors.horizontalCenterOffset: Wired.cableError ? -2 : 0
            }
            ConnectionIcon {
                visible: Wired.cableError
                anchors.centerIn: parent
                anchors.horizontalCenterOffset: 5
                anchors.verticalCenterOffset: 4
                icon: "link-error.png"
                size: 8
                color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.toggleEthernet(parent.mapToItem(null,parent.width/2,0).x)
            }
        }

''' + anchor)
shell = root / 'shell.qml'
s = shell.read_text()
a = s.index('    StatusSubMenuWindow {\n        opened: appRoot.wifiOpened')
b = s.index('    StatusSubMenuWindow {', a+10)
menu = s[a:b].replace('wifi','ethernet')
panel = 'CCWifiPanel { opened: appRoot.ethernetOpened }'
assert menu.count(panel) == 1
s = s[:b] + menu.replace(panel, 'EthernetPanel {}') + s[b:]
s = s.replace('wifiOpened:appRoot.wifiOpened,','wifiOpened:appRoot.wifiOpened,ethernetOpened:appRoot.ethernetOpened,')
s = s.replace('appRoot.wifiOpened=false;', 'appRoot.wifiOpened=false;appRoot.ethernetOpened=false;')
s = s.replace('wifiOpened || bluetoothOpened', 'wifiOpened || ethernetOpened || bluetoothOpened')
s = s.replace('|| appRoot.wifiOpened\n','|| appRoot.wifiOpened || appRoot.ethernetOpened\n')
lines = []
for line in s.splitlines():
    lines.append(line)
    if any(key in line for key in ['function onWifiOpenedChanged()', 'property bool wifiOpened:', 'property int  wifiX:', 'onToggleWifi:', 'appRoot.wifiOpened        = false']):
        lines.append(line.replace('Wifi','Ethernet').replace('wifi','ethernet'))
shell.write_text('\n'.join(lines)+'\n')

# Ensure the settings process subscribes to the existing nmcli event monitor.
edit(settings, " property string pageId:'general'", """ property string pageId:'general'
 readonly property var ethernetMonitor: pageId === 'network' ? NetworkManager : null
 onEthernetMonitorChanged: if (ethernetMonitor) Wired.refresh()""")
