"""Install the lock-screen physical-network indicator and privacy preference."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
assets = root / 'assets/icons/lock-network'
assets.mkdir(parents=True, exist_ok=True)
for icon in (here / 'assets').glob('*.png'):
    shutil.copyfile(icon, assets / icon.name)
shutil.copyfile(here / 'status.py', root / 'services/lock-network-status.py')
p = root / 'services/NetworkManager.qml'
s = p.read_text()
anchor = '    property bool wifiEnabled:'
assert anchor in s
s = s.replace(anchor, '    property string primaryLinkKind: "offline"\n' + anchor, 1)
anchor = '_getEthernet.running=true}'
assert anchor in s
s = s.replace(anchor, '_getEthernet.running=true;_getPrimaryLink.running=true}', 1)
s = s[:s.rfind('}')] + '''    Process {
        id: _getPrimaryLink
        running: true
        command: ["python3", Quickshell.shellDir + "/services/lock-network-status.py"]
        stdout: StdioCollector {
            onStreamFinished: {
                try { root.primaryLinkKind = JSON.parse(text).kind || "offline" }
                catch (error) { root.primaryLinkKind = "offline" }
            }
        }
    }
}'''
p.write_text(s)
p = root / 'ui/lockscreen/LockStatusIndicators.qml'
s = p.read_text().replace('import QtQuick\n', 'import QtQuick\nimport QtQuick.Effects\nimport Quickshell\n', 1)
a = s.index('    CFVI {\n        visible: NetworkManager.wifiEnabled')
b = s.index('\n    Row {', a)
s = s[:a] + '''    Image {
        objectName: "lockNetworkIndicator"
        visible: SettingsPreferences.profile.showLockNetwork && NetworkManager.primaryLinkKind !== "offline"
        anchors.verticalCenter: parent.verticalCenter
        readonly property bool wired: NetworkManager.primaryLinkKind === "ethernet"
        // The port has transparent padding. Match its visible width to the Wi-Fi arcs.
        width: wired ? 26 : 22
        height: width
        source: Quickshell.shellDir + (wired ? "/assets/icons/lock-network/ethernet.png" : "/assets/control-gallery/nearby_wifi.png")
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        // Tint only the black port PNG. Keep its thin contacts above the final resolution.
        layer.enabled: wired
        layer.textureSize: Qt.size(width * 4, height * 4)
        layer.smooth: true
        layer.mipmap: true
        layer.effect: MultiEffect { brightness: 1 }
        Accessible.name: wired ? I18n.tr("Ethernet") : I18n.tr("Wi-Fi")
    }

    Image {
        objectName: "lockBluetoothIndicator"
        visible: BluetoothState.enabled
        anchors.verticalCenter: parent.verticalCenter
        width: 20
        height: width
        source: Quickshell.shellDir + "/assets/control-gallery/nearby_bt.png"
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        Accessible.name: I18n.tr("Bluetooth")
    }
''' + s[b:]
p.write_text(s)
# Keep the status row above the notification stack, with room even when hidden.
p = root / 'ui/lockscreen/LockSurface.qml'
s = p.read_text()
anchor = '            id: statusIndicators\n'
assert anchor in s
s = s.replace(anchor, anchor + '            height: Math.max(20, implicitHeight)\n', 1)
p.write_text(s)
