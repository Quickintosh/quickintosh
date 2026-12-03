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
