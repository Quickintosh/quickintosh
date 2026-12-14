"""Apply Wi-Fi controls after the shell's settings and bar transformations."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
bar = root / 'ui/topbar/statusarea'


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected Quickintosh source for {old!r}')
    return text.replace(old, new)


def update(path, old, new):
    path.write_text(replace(path.read_text(), old, new))


shutil.copyfile(here / 'WifiSwitch.qml', root / 'components/WifiSwitch.qml')
update(root / 'components/qmldir', 'CFSwitch CFSwitch.qml',
       'CFSwitch CFSwitch.qml\nWifiSwitch WifiSwitch.qml')
path = root / 'services/NetworkManager.qml'
s = path.read_text()
a = s.index('    readonly property list<AccessPoint> networks:')
b = s.index('    readonly property AccessPoint active:', a)
s = s[:a] + (here / 'state.qml.inc').read_text() + s[b:]
s = replace(s, '    property bool wifiEnabled:                         true\n', '')
s = replace(s, 'root.wifiEnabled = text.trim()', 'root.radioEnabled = text.trim()')
s = replace(s, 'var foundInterface = ""', '''root.adapterPresent = lines.some(line => line.split(":")[1] === "wifi")
                var foundInterface = ""''')
a = s.index('    function refreshKnownNetworks')
s = s[:a] + s[a:].replace('root.networksKnown', 'root.realKnown').replace('root.networks', 'root.realNetworks')
for method, action in {
    'enableWifi(enabled)': 'selectPreview(enabled ? "Casa_5G" : "off")',
    'connectToNetwork(ssid, password)': 'selectPreview(ssid)',
    'disconnectFromNetwork()': 'selectPreview("idle")',
    'forgetNetwork(ssid)': 'undefined',
    'renewDhcpLease(ssid)': 'undefined',
    'fetchConnectionDetails(ssid)': 'undefined',
    'refresh()': 'undefined',
    'rescan()': 'undefined',
}.items():
    key = '    function ' + method + ' {'
    s = replace(s, key, key + '\n        if (simulating) return ' + action)
path.write_text(s)

for icon in here.glob('*.png'):
    shutil.copyfile(icon, root / 'assets/icons/wifi' / icon.name)
path = bar / 'wifi/Wifi.qml'
s = path.read_text()
a = s.index('    readonly property int networkStrength:')
b = s.index('    implicitWidth:', a)
s = s[:a] + '''    readonly property int networkStrength: NetworkManager.active?.strength || 0
    readonly property string networkIcon: {
        if (!NetworkManager.active) return "wifi-off-clear.png"
        if (networkStrength >= 85) return "nm-signal-100-symbolic.png"
        if (networkStrength >= 60) return "nm-signal-66-symbolic.png"
        if (networkStrength >= 30) return "nm-signal-33-symbolic.png"
        return "nm-signal-0-symbolic.png"
    }

''' + s[b:]
s = replace(s, 'VectorImage {', 'Image {')
s = replace(s, 'preferredRendererType: VectorImage.CurveRenderer', 'smooth: true')
path.write_text(s)
update(bar / 'StatusArea.qml', 'ShellConfig.options.topbar.showWifi',
       'ShellConfig.options.topbar.showWifi || NetworkManager.simulating')

path = bar / 'controlcenter/panels/CCWifiPanel.qml'
s = path.read_text()
a = s.index('            CFSwitch {')
b = s.index('            }', a)
s = s[:a] + '''            WifiSwitch {
                anchors.right: parent.right
                anchors.rightMargin: 20
                anchors.verticalCenter: parent.verticalCenter
''' + s[b:]
key = '                Item { width: parent.width; height: 10 }'
s = replace(s, key, key + '''

                CFText {
                    width: parent.width
                    height: 30
                    visible: NetworkManager.networks.length === 0
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    font.pixelSize: 13
                    text: NetworkManager.emptyMessage
                }

                AbstractButton {
                    width: parent.width
                    height: 30
                    visible: NetworkManager.simulating
                    onClicked: NetworkManager.selectPreview("")
                    contentItem: CFText {
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        font.pixelSize: 13
                        text: I18n.lang === "pt_BR" ? "Encerrar simulação" : "End simulation"
                    }
                }''')
path.write_text(s)

path = root / 'ui/settings/pages/WifiPage.qml'
s = path.read_text()
a = s.index('        ConfigSwitch {')
b = s.index('        SettingsFormRow {', a)
s = s[:a] + '''        SettingsFormRow {
            Layout.fillWidth: true
            spacing: 12
            ColumnLayout {
                Layout.fillWidth: true
                CFText { text: "Wi-Fi" }
                CFText {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    gray: true
                    font.pixelSize: 12
                    text: NetworkManager.simulating ? (I18n.lang === "pt_BR" ? "Simulação" : "Simulation")
                        : !NetworkManager.networks.length ? NetworkManager.emptyMessage
                        : I18n.tr("Configurer le Wi-Fi pour connecter cet appareil à internet.")
                }
            }
            WifiSwitch {}
        }

''' + s[b:]
path.write_text(s)
