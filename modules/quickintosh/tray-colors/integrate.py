"""Adaptive bar ink for achromatic tray symbols, without tinting app artwork."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
p=root/'components/TrayIcon.qml';p.write_text((here/'TrayIcon.qml').read_text())
p=root/'components/tray-tint.frag';p.write_text((here/'tray-tint.frag').read_text())
p=root/'components/qmldir';p.chmod(p.stat().st_mode|0o200);p.write_text(p.read_text()+'\nTrayIcon TrayIcon.qml\n')
p=root/'ui/topbar/statusarea/systemtray/SysTrayItem.qml';s=p.read_text().replace('import qs.services','import qs.services\nimport qs.components')
a='    property var hostWindow: null';assert s.count(a)==1;s=s.replace(a,a+'\n    readonly property color foreground:TopBarStyle.colorFor(root.hostWindow?.screen || QsWindow.window?.screen,"right")')
a='            IconImage {\n                id: trayIcon';assert s.count(a)==1;s=s.replace(a,'            TrayIcon {\n                id: trayIcon\n                foreground:root.foreground')
s=s.replace('color: "#FFFFFF"','color: root.foreground');p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=root/'ui/topbar/statusarea/systemtray/SystemTray.qml';s=p.read_text().replace('import qs.components','import qs.components\nimport qs.services');a='            icon: "chevron-left.svg"';assert s.count(a)==1;s=s.replace(a,a+'\n            color:TopBarStyle.colorFor(root.hostWindow?.screen || QsWindow.window?.screen,"right")');p.chmod(p.stat().st_mode|0o200);p.write_text(s)

# Reuse the overflow drawer for opt-in click-to-reveal, regardless of icon count.
p=root/'ui/topbar/statusarea/systemtray/SystemTray.qml';s=p.read_text().replace('import Quickshell.Services.SystemTray','import Quickshell.Services.SystemTray as TrayService')
s=s.replace('SystemTray.items.values','TrayService.SystemTray.items.values')
s=s.replace('    property bool expanded: false','    property bool expanded: false\n    readonly property bool revealOnArrowOnly:ShellConfig.options.topbar.trayOnArrowOnly\n    onRevealOnArrowOnlyChanged:expanded=false\n    onHasOverflowChanged:if(!hasOverflow)expanded=false')
s=s.replace('root.allItems.length > root.maxVisibleItems','root.allItems.length>0 && (root.revealOnArrowOnly || root.allItems.length>root.maxVisibleItems)')
s=s.replace('        id: chevronBtn','        id: chevronBtn\n        objectName:"system-tray-chevron"')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)

# Change direction immediately; rotating through intermediate angles is distracting.
p=root/'ui/topbar/statusarea/systemtray/SystemTray.qml';s=p.read_text()
old='            Behavior on rotation {\n                NumberAnimation { duration: 150 }\n            }'
assert s.count(old)==1
s=s.replace(old,'',1).replace('            rotation: root.expanded ? 180 : 0','            objectName:"system-tray-direction"\n            rotation: root.expanded ? 180 : 0',1)
p.write_text(s)
