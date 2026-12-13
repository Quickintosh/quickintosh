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
b = s.index('\n    CFVI {', a + 8)
s = s[:a] + '''    Image {
        objectName: "lockNetworkIndicator"
        visible: SettingsPreferences.profile.showLockNetwork && NetworkManager.primaryLinkKind !== "offline"
        anchors.verticalCenter: parent.verticalCenter
        width: 20
        height: 20
        source: Quickshell.shellDir + "/assets/icons/lock-network/" + (NetworkManager.primaryLinkKind === "ethernet" ? "ethernet" : "wifi") + ".png"
        sourceSize: Qt.size(128, 128)
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        layer.enabled: true
        layer.effect: MultiEffect { brightness: 1; shadowEnabled: true; shadowColor: "#80000000"; shadowBlur: 0.15; shadowVerticalOffset: 1 }
        Accessible.name: NetworkManager.primaryLinkKind === "ethernet" ? I18n.tr("Ethernet") : I18n.tr("Wi-Fi")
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
