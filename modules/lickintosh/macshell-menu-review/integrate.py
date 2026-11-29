"""Neutral MacShell menu material; panel materials remain independent."""
from pathlib import Path
import sys,re
root=Path(sys.argv[1])
paths=['ui/topbar/menubar/globalmenu/PopupMenu.qml','ui/topbar/menubar/applemenu/AppleMenu.qml','ui/topbar/statusarea/notifcenter/NotifContextMenu.qml']
for name in paths:
 p=root/name;s=p.read_text()
 # BoxGlass-specific properties cannot survive conversion to a native rectangle.
 s=s.replace('BoxGlass {','Rectangle {')
 s=re.sub(r'^\s*(rimStrength|light):[^\n]*\n','\n',s,flags=re.M)
 s=re.sub(r'color: Qt.rgba\(0\.(?:10|08), 0\.(?:10|08), 0\.(?:11|08), 0\.(?:80|75)\)',"color: Theme.isLight ? '#fcfcfd':'#29292e'; border.width:1; border.color:Theme.isLight ? '#1a000000':'#21ffffff'",s)
 # Prepared live captures would otherwise continue consuming resources under opaque menus.
 if name.endswith('PopupMenu.qml'):
  s=re.sub(r'GlassBackdrop \{id:menuBackdrop;[^\n]*\}', '',s)
  s=re.sub(r'\s*Rectangle\{anchors.fill:parent;radius:parent.radius;color:Theme.isLight[^\n]*captureSettled\}', '',s)
 s=re.sub(r'color:\s*Qt.rgba\(0.08, 0.10, 0.18, 0.92\)', "color:Theme.isLight ? '#fcfcfd':'#29292e';border.width:1;border.color:Theme.isLight ? '#1a000000':'#21ffffff'",s)
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)

# Shelf menus share one material without keeping a capture or frame callback alive.
p=root/'island-shelf/ShelfMenu.qml'
s=p.read_text();a=s.index(' background:Item{') if ' background:Item{' in s else -1
if a>=0:
 b=s.index('\n delegate:',a)
 s=s[:a]+" background:Rectangle{radius:10;color:Theme.isLight ? '#fcfcfd':'#29292e';border.width:1;border.color:Theme.isLight ? '#1a000000':'#21ffffff'}\n"+s[b:]
 s=s.replace('readonly property bool glassReady:background?.captureReady || false','readonly property bool glassReady:true')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
