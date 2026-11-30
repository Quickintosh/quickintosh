"""Neutral Quickintosh menu material; panel materials remain independent."""
from pathlib import Path
import sys,re
root=Path(sys.argv[1])
paths=['ui/topbar/menubar/globalmenu/PopupMenu.qml','ui/topbar/menubar/applemenu/AppleMenu.qml','ui/topbar/statusarea/notifcenter/NotifContextMenu.qml','ui/topbar/statusarea/StatusSubMenuWindow.qml']
for name in paths:
 p=root/name;s=p.read_text()
 # BoxGlass-specific properties cannot survive conversion to a native rectangle.
 s=s.replace('BoxGlass {','Rectangle {')
 s=re.sub(r'^\s*(rimStrength|light):[^\n]*\n','\n',s,flags=re.M)
 s=re.sub(r'color:\s*Qt.rgba\(0\.(?:10|08), 0\.(?:10|08), 0\.(?:11|08), 0\.(?:80|75)\)',"color: Theme.isLight ? '#fcfcfd':'#29292e'; border.width:1; border.color:Theme.isLight ? '#1a000000':'#21ffffff'",s)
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

# Desktop/widget menus already use a non-refractive rectangle; match both themes.
p=root/'ui/widgets/WidgetContextMenu.qml'
s=p.read_text().replace('color: Qt.rgba(0.16, 0.16, 0.18, 0.97)',"color:Theme.isLight ? '#fcfcfd':'#29292e'")
s=re.sub(r"        BoxGlass \{[^{}]*\}\n",'',s)
s=s.replace("visible:WidgetState.desktopMenuMaterial!=='glass'",'visible:true')
s=s.replace("color:WidgetState.desktopMenuMaterial==='transparent' ? 'transparent':(Theme.isLight ? '#f3f3f6':'#252529')", "color:Theme.isLight ? '#fcfcfd':'#29292e'")
s=re.sub(r"GlassBackdrop\{element:'menus';[^\n]*\}",'',s)
s=s.replace('border.color: Qt.rgba(1, 1, 1, 0.12)',"border.color:Theme.isLight ? '#1a000000':'#21ffffff'")
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# The tray host is itself a menu, not the Control Center panel.
p=root/'ui/topbar/statusarea/StatusSubMenuWindow.qml';s=p.read_text()
s=re.sub(r'GlassBackdrop \{ element: "menus"[^\n]*\}', '', s)
p.write_text(s)
# Download preferences reuse the same menu surface; retain every action and model.
p=root/'tahoedock/DockStack.qml';s=p.read_text()
s=re.sub(r'id:preferences;parent:window.contentItem[^\n]*',"id:preferences;parent:window.contentItem; background:Rectangle{radius:10;color:Theme.isLight ? '#fcfcfd':'#29292e';border.width:1;border.color:Theme.isLight ? '#1a000000':'#21ffffff'}",s)
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Keep the editor intact while the panel fades; do not swap its children mid-exit.
p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=p.read_text()
s=s.replace('            ControlCatalog.galleryOpen = false\n            _ccCloseTimer.restart()', '            _ccCloseTimer.restart()')
s=s.replace('onTriggered: root._ccLoaderActive = false','onTriggered: if(!root.opened){ControlCatalog.galleryOpen=false;root._ccLoaderActive=false}')
s=s.replace('easing.type: Easing.BezierSpline\n                            easing.bezierCurve: ShellMotion.effectsCurve','easing.type: Easing.OutCubic')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)

# Remove the obsolete menu-only material selector; widget surfaces stay configurable.
p=root/'ui/settings/pages/WidgetsPage.qml';s=p.read_text()
s=re.sub(r"\s*RowLayout\{Layout.fillWidth:true\s*Text\{text:(?:I18n.tr\()?['\"]Desktop context menu['\"](?:\))?;[^\n]*\}\s*TahoeCombo\{[^\n]*desktopMenuMaterial[^\n]*\}\s*\}",'',s)
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Tahoe labels its full-width Display and Sound controls above the slider.
p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=p.read_text()
for ident,label in [('displayWidget','Display'),('volumeWidget','Sound')]:
 a=s.index('                                id: '+ident)
 b=s.index('\n                    Repeater {',a)
 section=s[a:b]
 marker='                                CFSlider {'
 if 'id: tahoeControlTitle' not in section:
  section=section.replace(marker,"                                CFText { id: tahoeControlTitle; x:14; y:10; text:I18n.tr('"+label+"'); font.pixelSize:13; font.weight:Font.DemiBold; color:Theme.ink(parent,false) }\n"+marker,1)
  section=section.replace('anchors.fill: parent\n                                    anchors.leftMargin: 40','anchors.fill: parent\n                                    anchors.topMargin:24\n                                    anchors.bottomMargin:6\n                                    anchors.leftMargin: 40',1)
  section=section.replace('anchors.verticalCenter: parent.verticalCenter','anchors.verticalCenter: parent.verticalCenter\n                                    anchors.verticalCenterOffset:10')
 s=s[:a]+section+s[b:]
p.write_text(s)
# A selected Focus tile must not put white labels on its previous white fill.
p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=p.read_text()
a=s.index('                                id: focusWidget');b=s.index('\n                    Repeater {',a);section=s[a:b]
section=section.replace('color: focusWidget.enabled ? "#fff" : root.glassColor','color: root.glassColor')
section=section.replace('color: "transparent"','color: "#ffffff"',1)
section=section.replace('color: root.focusOn ? Theme.accent : "#fff"','color: root.focusOn ? "#7662e8":"#5b5b60"')
section=section.replace('text: I18n.tr("Focus")','text: root.focusOn ? I18n.tr("Do Not Disturb"):I18n.tr("Focus")')
s=s[:a]+section+s[b:];p.write_text(s)
# A native-looking menu needs an external soft shadow, not a refractive rim.
# RectangularShadow draws the rounded shape directly without capturing its contents.
for name in paths+['island-shelf/ShelfMenu.qml','ui/widgets/WidgetContextMenu.qml','tahoedock/DockStack.qml']:
 p=root/name;s=p.read_text()
 if 'RectangularShadow {' not in s:
  lines=s.splitlines();result=[]
  for line in lines:
   result.append(line)
   if '#29292e' in line:
    # Compact popup background declarations have to receive the child inside
    # the Rectangle, rather than after its closing brace.
    shadow="RectangularShadow { anchors.fill:parent; z:-1; radius:parent.radius; blur:22; offset.y:6; color:'#59000000' }"
    if 'background:Rectangle{' in line:
     result[-1]=line.replace('background:Rectangle{','background:Rectangle{'+shadow,1)
    else:result.append('                        '+shadow)
  s='\n'.join(result)+'\n'
  if 'RectangularShadow {' in s and 'import QtQuick.Effects' not in s:s='import QtQuick.Effects\n'+s
  p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Keep the backing panel until the actual presence animation completes, even
# when rendering is slower than the configured duration. Stop input immediately.
p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=p.read_text()
if 'function finishControlCenterClose()' not in s:
 s=s.replace('    property bool _ccLoaderActive: false','''    property bool _ccAnimating:false
    function finishControlCenterClose(){if(!root.opened){ControlCatalog.galleryOpen=false;root._ccLoaderActive=false}}
    property bool _ccLoaderActive: false''',1)
 s=s.replace('onTriggered: if(!root.opened){ControlCatalog.galleryOpen=false;root._ccLoaderActive=false}', 'onTriggered: if(!root.opened && !root._ccAnimating)root.finishControlCenterClose()',1)
 marker='''                    Behavior on showProgress {
                        NumberAnimation {'''
 replacement='''                    Behavior on showProgress {
                        NumberAnimation {
                            onRunningChanged:{root._ccAnimating=running;if(!running && !root.opened && ccContent.showProgress<=0.001)root.finishControlCenterClose()}'''
 if marker not in s:raise ValueError('Control Center presence animation anchor missing')
 s=s.replace(marker,replacement,1)
 s=s.replace('mask: ControlCatalog.galleryOpen ? editMask : null','mask: !root.opened ? closedInputMask:ControlCatalog.galleryOpen ? editMask:null',1)
 s=s.replace('                Region {\n                    id: editMask','                Region{id:closedInputMask;width:0;height:0}\n                Region {\n                    id: editMask',1)
 p.write_text(s)

# Keep compact native control details in a separately testable adapter.
import subprocess
subprocess.run([sys.executable,str(Path(__file__).with_name("control_details.py")),str(root)],check=True)

# Match the personal Super+equal / Super+L shortcuts in the menu hints.
p=root/'ui/topbar/menubar/applemenu/AppleMenu.qml';s=p.read_text()
s=s.replace('shortcut: "⌃⌘L"','shortcut: "⌘L"')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=root/'ui/topbar/menubar/globalmenu/data/Terminal.qml';s=p.read_text()
s=s.replace('mods: "CTRL SHIFT", key: "plus"','mods: "CTRL", key: "plus"')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
