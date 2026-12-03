"""Separate native tray menus from the volume glass and coordinate status popovers."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1])
def edit(name,old,new):
 p=root/name;s=p.read_text();assert s.count(old)==1,(name,old[:70]);p.chmod(0o644);p.write_text(s.replace(old,new,1))
shutil.copyfile(Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).with_name('StatusMenuState.qml'),root/'services/StatusMenuState.qml')
p=root/'services/qmldir';p.chmod(0o644);p.write_text(p.read_text()+'\nsingleton StatusMenuState 1.0 StatusMenuState.qml\n')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','    id: root','''    id: root
    property bool glassMaterial:false
    readonly property bool glassEnabled:glassMaterial && RenderingState.options.glassEnabled && !SettingsPreferences.accessibility.reduceTransparency
    Connections {target:root;function onOpenedChanged(){if(root.opened)StatusMenuState.activate(root);else StatusMenuState.release(root)}}
    Component.onDestruction:StatusMenuState.release(root)''')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','mask: Region {item:root.opened ? panel.contentItem : null}', 'mask: Region {x:0;y:32;width:panel.width;height:root.opened ? Math.max(0,panel.height-32):0}')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','WlrLayershell.namespace:     "quickshell:statusmenu"','''WlrLayershell.namespace: root.glassMaterial ? "quickshell:volumemenu":"quickshell:statusmenu"
                BackgroundEffect.blurRegion:Region{item:root.glassEnabled ? menuContainer:null}''')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','                    color: Theme.isLight ? \'#fcfcfd\':\'#29292e\'; border.width:1; border.color:Theme.isLight ? \'#1a000000\':\'#21ffffff\'', '''                    color:root.glassEnabled ? "#05000000":Theme.isLight ? "#fcfcfd":"#29292e";border.width:1;border.color:root.glassEnabled ? "#18ffffff":Theme.isLight ? "#1a000000":"#21ffffff"''')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','                    onClicked:    root.closeRequested()', '                    acceptedButtons:Qt.LeftButton | Qt.RightButton\n                    onClicked:    root.closeRequested()')
edit('shell.qml','    StatusSubMenuWindow {\n        opened: appRoot.volumeOpened','    StatusSubMenuWindow {\n        glassMaterial:true\n        opened: appRoot.volumeOpened')
edit('ui/topbar/statusarea/systemtray/SysTrayItem.qml','    function openContextMenu(x) {','    function openContextMenu(x) {\n        if(root.contextMenuOpen){root.contextMenuOpen=false;return}')
edit('ui/topbar/statusarea/volume/Volume.qml','            onClicked: root.toggleVolume(', '            acceptedButtons:Qt.LeftButton | Qt.RightButton\n            onClicked: root.toggleVolume(')
# A filled rectangle shadow is invisible under an opaque menu, but darkens the
# whole interior of transparent glass. Let the native glass supply its own edge.
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','RectangularShadow { anchors.fill:parent; z:-1;', 'RectangularShadow { visible:!root.glassEnabled; anchors.fill:parent; z:-1;')
# Coordinate every root panel opened from the top bar, including IPC/shortcuts.
edit('shell.qml','    id: appRoot','''    id: appRoot
    property var topBarMenuOwners:({})
    function syncTopBarPanel(name) {
        let owner=topBarMenuOwners[name]
        if(!owner){owner={closeRequested:()=>{appRoot[name]=false}};topBarMenuOwners[name]=owner}
        if(appRoot[name])StatusMenuState.activate(owner)
        else StatusMenuState.release(owner)
    }
    Connections {
        target:appRoot
        function onCcOpenedChanged(){appRoot.syncTopBarPanel("ccOpened")}
        function onNotifCenterOpenedChanged(){appRoot.syncTopBarPanel("notifCenterOpened")}
        function onAppleMenuOpenedChanged(){appRoot.syncTopBarPanel("appleMenuOpened")}
        function onSpotlightOpenedChanged(){appRoot.syncTopBarPanel("spotlightOpened")}
        function onAiOpenedChanged(){appRoot.syncTopBarPanel("aiOpened")}
    }''')
# App global menus have their own root rather than a shell flag. Submenus stay
# with their parent and must not close it when a cascading menu opens.
edit('ui/topbar/menubar/globalmenu/PopupMenu.qml','    id: root','''    id: root
    Connections {target:root;function onOpenedChanged(){if(root.opened && root.menuDepth===0)StatusMenuState.activate(root);else if(!root.opened)StatusMenuState.release(root)}}
    Component.onDestruction:StatusMenuState.release(root)''')
for name in ['ui/topbar/menubar/applemenu/AppleMenuWindow.qml']:
    edit(name,'mask: Region {item:root.opened ? panel.contentItem : null}','mask: Region {x:0;y:32;width:panel.width;height:root.opened ? Math.max(0,panel.height-32):0}')
for name,old,new in [
 ('ui/topbar/statusarea/controlcenter/ControlCenter.qml','mask: !root.opened ? emptyMask : ControlCatalog.galleryOpen ? editMask : null','mask: !root.opened ? emptyMask : ControlCatalog.galleryOpen ? editMask : menubarPassMask\n                Region{id:menubarPassMask;x:0;y:32;width:ccWindow.width;height:Math.max(0,ccWindow.height-32)}'),
 ('ui/topbar/statusarea/notifcenter/NotifCenter.qml','mask: !root.opened ? emptyMask : WidgetState.galleryZone === "notifCenter" ? galleryMask : null','mask: !root.opened ? emptyMask : WidgetState.galleryZone === "notifCenter" ? galleryMask : menubarPassMask\n                Region{id:menubarPassMask;x:0;y:32;width:ncWin.width;height:Math.max(0,ncWin.height-32)}'),
 ('ui/topbar/statusarea/ai/AiWindow.qml','mask: Region {item:root.opened ? win.contentItem : null}','mask: Region {x:0;y:32;width:win.width;height:root.opened ? Math.max(0,win.height-32):0}'),
 ('ui/topbar/statusarea/spotlight/SpotlightWindow.qml','mask: Region { item: root.opened && !win.closing ? win.contentItem : null }','mask: Region {x:0;y:32;width:win.width;height:root.opened && !win.closing ? Math.max(0,win.height-32):0}'),
]:edit(name,old,new)
