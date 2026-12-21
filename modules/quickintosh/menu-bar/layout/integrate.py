"""One menubar geometry/material policy, applied after all menu integrations."""
from pathlib import Path
import re, shutil, sys
root=Path(sys.argv[1]); here=Path(__file__).parent

def edit(name, old, new, count=1):
    p=root/name; s=p.read_text()
    assert s.count(old)==count, (name, old[:100], s.count(old))
    p.chmod(p.stat().st_mode|0o200); p.write_text(s.replace(old,new))

def save(name,s):
    p=root/name; p.chmod(p.stat().st_mode|0o200); p.write_text(s)

for name,dest in [('MenuBarMetrics.qml','services'),('BarMenuHighlight.qml','components')]:
    shutil.copyfile(here/name,root/dest/name)
    q=root/dest/'qmldir'; save(str(q.relative_to(root)),q.read_text()+'\n'+('singleton ' if dest=='services' else '')+name[:-4]+' '+name+'\n')

# Publish actual shell flags, including keyboard/IPC openings and dismissals.
flags=['ccOpened','wifiOpened','bluetoothOpened','batteryOpened','volumeOpened']
q='services/StatusMenuState.qml'
edit(q,'    property var activeMenu:null','    property var activeMenu:null\n    property var openedPanels:({})')
connections='\n'.join('        function on'+key[0].upper()+key[1:]+'Changed(){appRoot.publishMenuButtons()}' for key in flags)
edit('shell.qml','    id: appRoot','''    id: appRoot
    function publishMenuButtons(){StatusMenuState.openedPanels=({'''+','.join(key+':appRoot.'+key for key in flags)+'''})}
    Connections {target:appRoot
'''+connections+'''
        Component.onCompleted:appRoot.publishMenuButtons()
    }
''')

# Native menus: preserve every action, item, shortcut and submenu offset.
for n in ['ui/topbar/menubar/applemenu/AppleMenu.qml','ui/topbar/menubar/globalmenu/PopupMenu.qml']:
    edit(n,"color: Theme.isLight ? '#fcfcfd':'#29292e'; border.width:1; border.color:Theme.isLight ? '#1a000000':'#21ffffff'",'color: MenuBarMetrics.menuFill; border.width:1; border.color:MenuBarMetrics.menuBorder',count=2 if n.endswith('AppleMenu.qml') else 1)
    edit(n,'RectangularShadow { anchors.fill:parent;', 'RectangularShadow { visible:!MenuBarMetrics.glassEnabled; anchors.fill:parent;',count=2 if n.endswith('AppleMenu.qml') else 1)
# Global menus had lost the backdrop altogether; restore real scene glass.
edit('ui/topbar/menubar/globalmenu/PopupMenu.qml','                Rectangle {\n                    id: menuContainer','                GlassBackdrop { element:"menus";gateEnabled:false }\n\n                Rectangle {\n                    id: menuContainer')
# Apple already owns a prewarmed GlassBackdrop. All native status popovers use
# the statusmenu namespace, with actual compositor glass (not transparent text).
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','property bool glassMaterial:false','property bool glassMaterial:true')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','color:root.glassEnabled ? "#05000000":Theme.isLight ? "#fcfcfd":"#29292e";border.width:1;border.color:root.glassEnabled ? "#18ffffff":Theme.isLight ? "#1a000000":"#21ffffff"','color:MenuBarMetrics.menuFill;border.width:1;border.color:MenuBarMetrics.menuBorder')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','y:      36','y:      MenuBarMetrics.panelTop')
edit('ui/topbar/menubar/applemenu/AppleMenuWindow.qml','y: 36','y: MenuBarMetrics.panelTop')
edit('ui/topbar/menubar/applemenu/AppleMenuWindow.qml','Qt.rect(12,36,appleMenu.width,appleMenu.height)','Qt.rect(12,MenuBarMetrics.panelTop,appleMenu.width,appleMenu.height)')
edit('ui/topbar/menubar/globalmenu/GlobalMenuBar.qml','popup.yPos = 36','popup.yPos = MenuBarMetrics.panelTop')
edit('ui/topbar/menubar/globalmenu/GlobalMenuBar.qml','overflowPopup.yPos = 36','overflowPopup.yPos = MenuBarMetrics.panelTop')
# Text padding creates a real hit target; gaps are between targets, not glyphs.
n='ui/topbar/menubar/globalmenu/GlobalMenuBar.qml'
edit(n,'spacing: 16','spacing: MenuBarMetrics.controlGap')
edit(n,'            text: modelData.label','''            text: modelData.label
            leftPadding:MenuBarMetrics.controlPadding;rightPadding:MenuBarMetrics.controlPadding
            topPadding:0;bottomPadding:0
            Layout.preferredHeight:MenuBarMetrics.barHeight
            verticalAlignment:Text.AlignVCenter
            BarMenuHighlight{width:parent.width;active:root.openIndex===menuLabel.index}''')
edit(n,'import qs.services','import qs.components\nimport qs.services')
edit(n,'        text: I18n.tr("··")','''        text: I18n.tr("··")
        leftPadding:MenuBarMetrics.controlPadding;rightPadding:MenuBarMetrics.controlPadding
        topPadding:0;bottomPadding:0
        Layout.preferredHeight:MenuBarMetrics.barHeight
        verticalAlignment:Text.AlignVCenter
        BarMenuHighlight{width:parent.width;active:root.openIndex===-2}''')
n='ui/topbar/menubar/MenuBar.qml'
edit(n,'spacing: 16','spacing: MenuBarMetrics.controlGap')
edit(n,'    spacing: MenuBarMetrics.controlGap','''    spacing: MenuBarMetrics.controlGap
    implicitHeight:MenuBarMetrics.barHeight''')
edit(n,'Layout.preferredHeight:logo.implicitHeight;Layout.preferredWidth:logo.implicitWidth','Layout.preferredHeight:MenuBarMetrics.barHeight;Layout.preferredWidth:logo.implicitWidth+2*MenuBarMetrics.controlPadding')
edit(n,'BarLogo {id:logo;anchors.fill:parent;opacity:menuBarRoot.appleActive ? 0.7 : 1}','BarMenuHighlight{active:menuBarRoot.appleActive}\n        BarLogo {id:logo;objectName:"menubar-apple-logo";anchors.centerIn:parent}')

# Enlarge the status targets symmetrically; retain their original glyph sizes.
n='ui/topbar/statusarea/StatusArea.qml';s=(root/n).read_text().replace('spacing: 15','spacing: MenuBarMetrics.controlGap')
s=s.replace('import qs.services','import qs.components\nimport qs.services',1)
# Find a balanced QML block, not a regex that swallows adjacent controls.
def endblock(text,start):
    pos=text.index('{',start); depth=1; pos+=1
    while depth:
        if text[pos]=='{':depth+=1
        elif text[pos]=='}':depth-=1
        pos+=1
    return pos
for kind,ident,flag in [('Volume','volumeIcon','volumeOpened'),('Battery','batteryIcon','batteryOpened'),('Bluetooth','btIcon','bluetoothOpened'),('Wifi','wifiIcon','wifiOpened')]:
    start=s.index('        '+kind+' {\n            id: '+ident);end=endblock(s,start)
    block=s[start:end].replace('            Layout.alignment: Qt.AlignVCenter\n','',1)
    visible='ShellConfig.options.topbar.batteryVisible' if kind=='Battery' else 'true'
    m=re.search(r'            visible: ([^\n]+)\n',block)
    if m:visible=m.group(1);block=block[:m.start()]+block[m.end():]
    block=block.replace('id: '+ident,'id: '+ident+'\n            z:1;anchors.centerIn:parent',1)
    s=s[:start]+'''        Item {
            objectName:"menubar-target-'''+flag+'''"
            implicitWidth:'''+ident+'''.implicitWidth+2*MenuBarMetrics.controlPadding
            implicitHeight:MenuBarMetrics.controlHeight
            Layout.alignment:Qt.AlignVCenter
            visible:'''+visible+'''
            MouseArea{anchors.fill:parent;onClicked:root.'''+{'Volume':'toggleVolume','Battery':'toggleBattery','Bluetooth':'toggleBluetooth','Wifi':'toggleWifi'}[kind]+'''(parent.mapToItem(null,parent.width/2,0).x)}
            BarMenuHighlight{active:StatusMenuState.openedPanels.'''+flag+'''===true}
'''+block+'''\n        }'''+s[end:]
# CC has no QML id upstream, so assign one and reserve padding in its own item.
start=s.index('        MouseArea {\n            width: 14');end=endblock(s,start);block=s[start:end]
block=block.replace('            width: 14\n            height: 14','''            id:controlCenterButton
            objectName:"menubar-target-ccOpened"
            width:24
            height:MenuBarMetrics.controlHeight
            BarMenuHighlight{active:StatusMenuState.openedPanels.ccOpened===true}''',1)
s=s[:start]+block+s[end:]
# Search and AI keep no active pill but get the same usable target size.
for ident in ['spotlightBtn','aiBtn']:
    start=s.index('            id: '+ident);end=endblock(s,s.rfind('        Item {',0,start));block=s[start:end]
    block=block.replace('width: 16\n            height: 16','width:24\n            height:MenuBarMetrics.controlHeight',1)
    edge = 20 if ident == 'aiBtn' else 16
    block=block.replace('anchors.fill: parent\n                source:',f'anchors.centerIn:parent;width:{edge};height:{edge}\n                source:',1)
    s=s[:start]+block+s[end:]
save(n,s)

# The privacy caption is a separate row above CC, not a tooltip drawn over it.
n='ui/topbar/statusarea/controlcenter/ControlCenter.qml'
edit(n,'anchors.topMargin: MediaCaptureState.controlCenterActive ? 58:30','anchors.topMargin: MediaCaptureState.controlCenterActive ? MenuBarMetrics.tooltipTop+26+MenuBarMetrics.panelGap:MenuBarMetrics.panelTop')
edit(n,'anchors.horizontalCenter:parent.horizontalCenter;y:-32;','anchors.horizontalCenter:parent.horizontalCenter;y:-(26+MenuBarMetrics.panelGap);')
n='ui/topbar/statusarea/ScreenSharingIndicator.qml'
edit(n,'y: Math.max(30, root.mapToItem(null, 0, root.height).y + 8)','y: MenuBarMetrics.panelTop')
# Notification center is anchored; Spotlight/search and assistant remain centered
# utilities and must not be relocated as if they were small dropdown menus.
n='ui/topbar/statusarea/notifcenter/NotifCenter.qml'
s=(root/n).read_text();s=re.sub(r'property int topOffset:\s*\d+', 'property int topOffset: MenuBarMetrics.panelTop',s);save(n,s)

# Same context-menu material for desktop/widget menus and nested style/size menus.
n='ui/widgets/WidgetContextMenu.qml'
edit(n,"color:Theme.isLight ? '#fcfcfd':'#29292e'",'color:MenuBarMetrics.menuFill')
edit(n,"border.width:1;border.color:Theme.isLight ? '#22000000':'#24ffffff'",'border.width:1;border.color:MenuBarMetrics.menuBorder')
edit(n,'RectangularShadow { anchors.fill:parent;', 'RectangularShadow { visible:!MenuBarMetrics.glassEnabled; anchors.fill:parent;')
edit(n,'    MouseArea {\n        anchors.fill: parent','    GlassBackdrop{element:"menus";gateEnabled:false}\n    MouseArea {\n        anchors.fill: parent')

# Notification actions use their own context surface but share menu styling.
n='ui/topbar/statusarea/notifcenter/NotifContextMenu.qml'
s=(root/n).read_text()
assert s.count("color:Theme.isLight ? '#fcfcfd':'#29292e'")==1,n
s=s.replace("color:Theme.isLight ? '#fcfcfd':'#29292e'",'color:MenuBarMetrics.menuFill')
s=s.replace("border.color:Theme.isLight ? '#1a000000':'#21ffffff'",'border.color:MenuBarMetrics.menuBorder')
s=s.replace('RectangularShadow { anchors.fill:parent;', 'RectangularShadow { visible:!MenuBarMetrics.glassEnabled; anchors.fill:parent;')
s=s.replace('GlassBackdrop { element: "menus" }','GlassBackdrop { element:"menus";gateEnabled:false }')
# This Item stays inside the notification panel, whose backdrop owns capture.
save(n,s)

# Request compositor blur only behind the actual rounded menu surfaces. This
# also works when scene capture is unavailable; never blur a fullscreen shield.
for n,anchor,item in [
 ('ui/topbar/menubar/applemenu/AppleMenuWindow.qml','                id: panel','appleMenu'),
 ('ui/topbar/menubar/globalmenu/PopupMenu.qml','                id: panel','menuContainer'),
]:
 edit(n,anchor,anchor+'\n                BackgroundEffect.blurRegion:Region{item:MenuBarMetrics.blurMenus ? '+item+':null;radius:'+('menuContainer.radius' if item=='menuContainer' else '12')+'}')
edit('ui/widgets/WidgetContextMenu.qml','        id:overlay','''        id:overlay
        BackgroundEffect.blurRegion:Region{
            Region{item:MenuBarMetrics.blurMenus ? panel:null;radius:12}
            Region{item:MenuBarMetrics.blurMenus && subPanel.visible ? subPanel:null;radius:12}
        }''')

n='services/NativeGlassState.qml'
edit(n,' property var targets:[]',' property var targets:[]\n property var baselineTargets:[]')
edit(n,'function applied(target){return targets.includes(target)}','function applied(target){return targets.includes(target) || baselineTargets.includes(target)}')
s=(root/n).read_text();pos=s.rfind('}')
s=s[:pos]+''' FileView{
  id:baseline;watchChanges:true
  path:(Quickshell.env('XDG_STATE_HOME') || Quickshell.env('HOME')+'/.local/state')+'/quickintosh/settings/native-glass-baseline.json'
  onFileChanged:baseline.reload()
  onLoaded:{try{const data=JSON.parse(text());root.baselineTargets=data.instance===Quickshell.env('HYPRLAND_INSTANCE_SIGNATURE') ? data.targets || []:[]}catch(_){root.baselineTargets=[]}}
  onLoadFailed:root.baselineTargets=[]
 }
'''+s[pos:];save(n,s)

# Respect existing boolean preferences until the user chooses a specific mode.
edit('services/ShellConfig.qml', 'property bool autoHide: false',
     'property bool autoHide: false\n                property string hideMode: ""')
p=root/'shell.qml'
s=p.read_text()
start=s.index('            id: topBarWindow')
end=s.index('                    onHoveredChanged:',start)
end=s.index('                    }',s.index('_topBarHideTimer.restart()',end))
panel=s[start:end].replace('ShellConfig.options.menuBar.autoHide','topBarWindow.hideBar')
a=panel.index('            Connections {\n                target: ShellConfig.options.menuBar')
b=panel.index('            Connections {\n                target: appRoot',a)
panel=panel[:a]+'''            readonly property bool hideBar: MenuBarMetrics.hides(MenuBarMetrics.hideMode,
                PrivacyPresentation.fullscreen(topBarWindow.screen?.name || ""))
            onHideBarChanged: {
                if (hideBar && !appRoot.anySubmenuOpened && !_topBarLeaveDetector.hovered)
                    _topBarHideTimer.restart()
                else {
                    _topBarHideTimer.stop()
                    _revealed = true
                }
            }

'''+panel[b:]
save('shell.qml',s[:start]+panel+s[end:])
p=root/'ui/settings/pages/TopBarPage.qml'
s=p.read_text()
a=s.rindex('    ContentSection {',0,s.index('checked: ShellConfig.options.menuBar.autoHide'))
b=s.index('\n    }',s.index('checked: ShellConfig.options.menuBar.autoHide'))+6
s=s[:a]+s[b:]
start=s.index('    ContentSection {')
save('ui/settings/pages/TopBarPage.qml',s[:start]+'''    SettingsCard {
        SettingsRow {
            label: I18n.tr("Automatically hide and show the menu bar")
            kind: "choice"
            choices: [I18n.tr("Always"), I18n.tr("On Desktop Only"), I18n.tr("In Full Screen Only"), I18n.tr("Never")]
            selection: MenuBarMetrics.hideModes.indexOf(MenuBarMetrics.hideMode)
            onPicked: index => {
                const mode = MenuBarMetrics.hideModes[index]
                if (!mode) return
                ShellConfig.options.menuBar.hideMode = mode
                ShellConfig.options.menuBar.autoHide = mode === 'always' || mode === 'desktop'
            }
        }
    }
'''+s[start:])

# These two popovers are hosted outside StatusSubMenuWindow.
n = 'ui/osd/BTBatteryPopup.qml'
edit(n, 'GlassBackdrop { id: glassBackdrop; element: "osd" }',
     'BackgroundEffect.blurRegion: Region { item: MenuBarMetrics.blurMenus ? pill : null; radius: 27 }')
edit(n, '''                    BoxGlass {
                        anchors.fill: parent
                        backdrop:     glassBackdrop
                        radius:       27
                        color:        "#30000000"
                        light:        "#55ffffff"
                        rimSize:      0.014
                        rimStrength:  1.1
                    }''', '''                    Rectangle {
                        anchors.fill: parent
                        radius: 27
                        color: MenuBarMetrics.menuFill
                        border.color: MenuBarMetrics.submenuBorder
                    }''')
edit(n, '"#ccffffff"', 'Theme.textPrimary')
edit(n, 'Qt.rgba(1, 1, 1, 0.55)', 'Theme.textSecondary')
edit(n, 'Qt.rgba(1, 1, 1, 0.4)', 'Theme.textSecondary')
edit(n, 'Theme.ink(parent, false)', 'Theme.textPrimary', count=2)

n = 'ui/topbar/statusarea/ai/SlashMenu.qml'
edit(n, 'BoxGlass {', 'Rectangle {', count=2)
for padding in (' ' * 8, ' ' * 12):
    old = ('\n'+padding).join(['color: Qt.rgba(1, 1, 1, 0.06)', 'light: Qt.rgba(1, 1, 1, 0.20)',
                               'lightDir: Qt.vector2d(0.0, -1.0)', 'rimStrength: 0.6'])
    edit(n, old, 'color: MenuBarMetrics.submenuFill\n'+padding+'border.color: MenuBarMetrics.submenuBorder')
edit(n, 'Theme.ink(parent, false)', 'Theme.textPrimary', count=4)
