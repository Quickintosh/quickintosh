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
s = replace(s, 'if (simulating) return selectPreview(enabled ? "Casa_5G" : "off")',
            'if (simulating) return selectPreview(enabled ? "Casa_5G" : "off")\n        if (_enableWifi.running) return')
path.write_text(s)

# The compact tile and expanded switch must never maintain separate radio states.
path = bar / 'controlcenter/ControlCenter.qml'
s = path.read_text()
a = s.index('    property bool   wifiOn:')
b = s.index('    readonly property string musicTitle:', a)
s = s[:a] + """    readonly property bool wifiOn: NetworkManager.wifiEnabled
    readonly property string wifiSSID: !wifiOn ? I18n.tr("Désactivé")
        : NetworkManager.active?.ssid || I18n.tr("Non connecté")

""" + s[b:]
# Fit translated status labels while retaining normal elision for long SSIDs.
a = s.index('text: root.wifiSSID')
b = s.index('elide: Text.ElideRight', a)
s = s[:a] + replace(s[a:b], 'width: root.box * 2 + root.boxMargin - 11 - 38 - 9 - 14',
                    """width: root.box * 2 + root.boxMargin - 11 - 38 - 9 - 6
                                                fontSizeMode: root.wifiOn && NetworkManager.active?.ssid ? Text.FixedSize : Text.HorizontalFit
                                                minimumPixelSize: 9""") + s[b:]
a = s.index('enabled: !root.wifiOpened', s.index('id: wifiWidget'))
b = s.index('                                        onPressAndHold:', a)
s = s[:a] + """enabled: !root.wifiOpened
                                        pressAndHoldInterval: 300
                                        onClicked: NetworkManager.enableWifi(!root.wifiOn)
""" + s[b:]
path.write_text(s)

for icon in here.glob('*.png'):
    shutil.copyfile(icon, root / 'assets/icons/wifi' / icon.name)
path = bar / 'wifi/Wifi.qml'
s = path.read_text()
a = s.index('    readonly property int networkStrength:')
b = s.index('    implicitWidth:', a)
s = s[:a] + '''    readonly property int networkStrength: NetworkManager.active?.strength || 0
    readonly property bool warning: NetworkManager.wifiEnabled && !NetworkManager.simulating && Wired.wifiError
    readonly property bool online: !!NetworkManager.active && (NetworkManager.simulating || !Wired.wifi || Wired.wifi.connected)
    opacity: online || warning ? 1 : 0.4
    readonly property string networkIcon: {
        if (!online && !warning) return "nm-signal-100-symbolic.png"
        if (networkStrength >= 85) return "nm-signal-100-symbolic.png"
        if (networkStrength >= 60) return "nm-signal-66-symbolic.png"
        if (networkStrength >= 30) return "nm-signal-33-symbolic.png"
        return "nm-signal-0-symbolic.png"
    }

''' + s[b:]
s = "import qs.components\n" + s
s = replace(s, 'VectorImage {', 'Image {')
s = s[:s.rindex('}')] + """
    ConnectionIcon {
        visible: root.warning
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: 5
        anchors.verticalCenterOffset: 4
        icon: "link-error.png"
        size: 8
        color: root.color
    }
}
"""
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

# Use the same settings row and native state binding in both pages.
row = s[s.index('        SettingsFormRow {'):s.index('        SettingsFormRow {', s.index('        SettingsFormRow {') + 1)]
row = row.replace('"Wi-Fi"', '"Bluetooth"').replace('WifiSwitch {}', 'WifiSwitch { bluetooth: true }')
row = row[:row.index('                    text: NetworkManager.simulating')] + '''                    text: BluetoothState.panelStatus || I18n.tr("Mes appareils")
''' + row[row.index('                }\n            }\n            WifiSwitch'):]
path = root / 'ui/settings/pages/BluetoothPage.qml'
s = path.read_text()
a = s.index('        ConfigSwitch {')
b = s.index('    }\n\n    ContentSection', a)
# Match SettingsRow typography instead of inheriting CFText's display face.
row = row.replace('CFText { text: "Bluetooth" }',
                  'Text { text: "Bluetooth"; font.family: "SF Pro Text"; font.pixelSize: 13; color: Theme.textPrimary }')
row = row.replace('CFText {', 'Text {').replace('gray: true', 'font.family: "SF Pro Text"; color: Theme.textSecondary')
s = s[:a] + row + s[b:]
s = s.replace('rowHeight: 52', 'rowHeight: 44')
path.write_text(s)

path = root / 'services/BluetoothState.qml'
s = path.read_text()
a = s.index('    function setDiscovering(on)')
b = s.index('    function rescan()', a)
s = s[:a] + '''    readonly property string panelStatus: {
        const pt = I18n.lang === "pt_BR"
        if (!adapter) return pt ? "Bluetooth indisponível" : "Bluetooth unavailable"
        if (!enabled) return pt ? "Bluetooth desativado" : "Bluetooth off"
        if (devices.length) return ""
        if (isScanning || discovering) return pt ? "Buscando dispositivos…" : "Searching for devices…"
        return pt ? "Nenhum dispositivo encontrado" : "No devices found"
    }

    property int viewers: 0
    function setDiscovering(on) {
        viewers = Math.max(0, viewers + (on ? 1 : -1))
        syncDiscovery()
    }
    onEnabledChanged: syncDiscovery()
    function syncDiscovery() {
        if (viewers && enabled) {
            if (!_discoveringStarted) rescan()
            return
        }
        _scanTimer.stop()
        if (adapter && enabled && _discoveringStarted) adapter.discovering = false
        _discoveringStarted = false
        isScanning = false
    }

''' + s[b:]
s = s.replace('if (!root._discoveringStarted) return', 'if (!root.adapter || !root._discoveringStarted) return')
path.write_text(s)

# The shell preloads both panels, so component lifetime is not visibility.
update(root / 'shell.qml', 'CCBluetoothPanel {}', 'CCBluetoothPanel { panelOpen: appRoot.bluetoothOpened }')
update(bar / 'controlcenter/ControlCenter.qml', 'id: _btPanel\n', 'id: _btPanel\n                                                panelOpen: root.btOpened\n')
panels = bar / 'controlcenter/panels'
path = panels / 'CCBluetoothPanel.qml'
s = path.read_text()
a = s.index('    Component.onCompleted: BluetoothState')
b = s.index('    Column {', a)
s = s[:a] + '''    property bool panelOpen: false
    property bool registered: false
    function syncPanel() {
        if (registered === panelOpen) return
        registered = panelOpen
        BluetoothState.setDiscovering(registered)
    }
    onPanelOpenChanged: syncPanel()
    Component.onCompleted: syncPanel()
    Component.onDestruction: if (registered) BluetoothState.setDiscovering(false)

''' + s[b:]
a = s.index('            CFSwitch {')
b = s.index('        Rectangle {', a)
s = s[:a] + '''            WifiSwitch {
                bluetooth: true
                anchors.right: parent.right
                anchors.rightMargin: 20
                anchors.verticalCenter: parent.verticalCenter
            }
        }

''' + s[b:]
s = s.replace('            visible: root._btOn\n', '').replace('height:  42', 'height:  44')
s = s.replace('rowHeight: 48', 'rowHeight: 44').replace('_content.implicitHeight + 20','_content.implicitHeight + 10')
s = replace(s, '        ScrollView {', '''        CFText {
            width: parent.width
            height: 40
            topPadding: 0
            bottomPadding: 10
            visible: BluetoothState.panelStatus.length > 0
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.pixelSize: 13
            text: BluetoothState.panelStatus
        }

        ScrollView {
            visible: root._devices.length > 0''')
s = s.replace('model: root._adapter ? root._adapter.devices : []','model: root._btOn && root._adapter ? root._adapter.devices : []')
path.write_text(s)
for panel in [path, panels / 'CCWifiPanel.qml']:
    s = panel.read_text()
    s = s.replace('font.weight:    Font.Bold','font.weight:    Font.DemiBold',1)
    s = s.replace('font.pixelSize: 18','font.pixelSize: 17',1)
    panel.write_text(s)

# Connecting headphones must not disconnect a keyboard or mouse.
path = panels / 'CCBluetoothPanel.qml'
s = path.read_text()
a = s.index('                    var paired = root._devices.filter')
b = s.index('                    BluetoothState.connectDevice', a)
path.write_text(s[:a] + s[b:])

for panel in [path, panels / 'CCWifiPanel.qml']:
    s = panel.read_text()
    mark = '    signal closeRequested()'
    s = replace(s, mark, mark + '''
    readonly property bool connectivityPanel: true
    readonly property color separatorInk: Theme.ink(root, false)
    readonly property color divider: Qt.rgba(separatorInk.r, separatorInk.g, separatorInk.b, 0.14)
''')
    s = s.replace('color:  "#20ffffff"', 'color: root.divider')
    s = s.replace('color:  "#10ffffff"', 'color: root.divider')
    s = s.replace('color:   "#10ffffff"', 'color: root.divider')
    panel.write_text(s)

height = 'height: loader.item ? loader.item.implicitHeight : 0'
update(bar / 'StatusSubMenuWindow.qml', height, height + '''
                    Behavior on height {
                        enabled: root.opened && panel.entered && loader.item?.connectivityPanel === true
                        NumberAnimation { duration: ShellMotion.duration(150); easing.type: Easing.OutCubic }
                    }''')

# Let the Column exclude hidden headers without rebinding Text.height.
for panel in [path, panels / 'CCWifiPanel.qml']:
    update_text = panel.read_text().replace('height:         shown ? implicitHeight : 0', 'visible:        shown')
    panel.write_text(update_text)

path = root / 'services/BluetoothState.qml'
s = path.read_text()
s = replace(s, '        if (devices.length) return ""', '''        if (failedDevice && !failedDevice.connected)
            return pt ? "Não foi possível conectar" : "Could not connect"
        if (devices.length) return ""''')
s = replace(s, '    function connectDevice(dev) {', '''    property var failedDevice: null
    Timer {
        id: connectionCheck
        property var device: null
        interval: 10000
        onTriggered: {
            if (!device || !root.enabled || device.connected) return
            if (root.isBusy(device) || device.pairing) {
                restart()
                return
            }
            root.failedDevice = device
            clearError.restart()
        }
    }
    Timer { id: clearError; interval: 5000; onTriggered: root.failedDevice = null }

    function connectDevice(dev) {
        failedDevice = null
        connectionCheck.device = dev
        connectionCheck.restart()''')
s = replace(s, '    function disconnectDevice(dev) {', '''    function disconnectDevice(dev) {
        if (connectionCheck.device === dev) connectionCheck.stop()''')
path.write_text(s)

# Match the Wi-Fi footer's secondary label and system terminology.
path = panels / 'CCBluetoothPanel.qml'
update(path, '''                text:           I18n.tr("Paramètres Bluetooth…")
                font.pixelSize: 14
                font.weight:    Font.Bold
                color: Theme.ink(parent, false)''', '''                text: I18n.lang === "pt_BR" ? "Ajustes de Bluetooth…" : I18n.tr("Paramètres Bluetooth…")
                font.pixelSize: 14
                gray: true''')

# Both Wi-Fi panels stay loaded while closed. nmcli asks the radio for a scan
# when its list is older than 30 seconds, so reading at that pace keeps a
# closed panel as fresh as reading every second did. Once open, read at once
# and then every second.
path = bar / 'controlcenter/panels/CCWifiPanel.qml'
s = path.read_text()
s = replace(s, '''    Timer {
        interval: 1000
        running:  true
''', '''    property bool opened: false
    onOpenedChanged: if (opened && !NetworkManager.busy) NetworkManager.refresh()

    Timer {
        interval: root.opened ? 1000 : 30000
        running:  NetworkManager.wifiEnabled && NetworkManager.wifiAvailable
''')
path.write_text(s)
update(root / 'shell.qml', 'CCWifiPanel {}', 'CCWifiPanel { opened: appRoot.wifiOpened }')
update(bar / 'controlcenter/ControlCenter.qml', '''                                            CCWifiPanel {
''', '''                                            CCWifiPanel {
                                                opened: root.wifiOpened
''')

# Closing Settings only hides its window.
path = root / 'ui/settings/pages/WifiPage.qml'
s = path.read_text()
s = replace(s, '''    Timer {
        interval: 4000
        running:  true
''', '''    readonly property bool watching: visible && !!QsWindow.window && QsWindow.window.visible

    Timer {
        interval: 4000
        running:  root.watching
''')
if 'import Quickshell\n' not in s:
    s = s.replace('import QtQuick\n', 'import QtQuick\nimport Quickshell\n', 1)
path.write_text(s)

# The menu bar no longer depends on those reads. The network daemon already
# reports every signal change; keep the list as its fallback.
path = bar / 'wifi/Wifi.qml'
s = path.read_text()
s = replace(s, 'readonly property int networkStrength: NetworkManager.active?.strength || 0', '''readonly property int networkStrength: {
        const network = NetworkManager.active
        if (!network) return 0
        return !NetworkManager.simulating && Rosa.Network.connected && Rosa.Network.ssid === network.ssid
            ? Rosa.Network.strength : network.strength
    }''')
path.write_text('import qs.rosa.services as Rosa\n' + s)
