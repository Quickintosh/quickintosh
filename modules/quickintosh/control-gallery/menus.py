"""Apply shared menu metrics to the upstream shell after localization."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(name, *changes):
    path=root/'ui'/(name+'.qml')
    text=path.read_text()
    for old,new in changes:
        assert old in text,(name,old)
        text=text.replace(old,new)
    path.write_text(text)

edit('widgets/WidgetSettings',
 ("GlassBackdrop{element:'widget-editor';gateEnabled:false}", "GlassBackdrop{element:'widget-editor';gateEnabled:false;excludedPid:Quickshell.processId}"),
 ("BoxGlass{\n    id:card","Item{\n    id:card"),
 ("radius:24;color:Theme.isLight ? '#edeeeeF2':'#ed202024'",'GalleryMaterial{anchors.fill:parent;radius:18}'),
 ("Rectangle{anchors.fill:parent;radius:24;color:Theme.isLight ? '#d9f4f4f7':'#d9202024';border.width:1;border.color:Theme.isLight ? '#30000000':'#30ffffff'}",''),
 ("anchors.rightMargin:46;z:2","z:2"),
 ("TahoeButton{anchors{right:parent.right;top:parent.top}\nimplicitWidth:30;text:I18n.tr('×');Accessible.name:'Close';onClicked:win.finish(false)}",""),
 ("radius:11;color:Theme.isLight ? '#10000000':'#24000000'", """radius:11;color:'transparent'
      GalleryMaterial{anchors.fill:parent;radius:11;tintAlpha:0.055}"""),
 ("Theme.isLight ? '#ffffff':'#55555c'", "Qt.alpha(Theme.accent, Theme.isLight ? .22 : .32)"),
 ("radius:8;color:win.editorPage", "radius:8;antialiasing:true;border.width:1;border.color:win.editorPage===modelData.key ? Qt.alpha(Theme.accent,.48):'transparent';color:win.editorPage"))
edit('widgets/EditorGroup',("color:Theme.isLight ? '#f5ffffff':'#f52d2d32'", "color:MenuBarMetrics.glassEnabled ? (Theme.isLight ? '#48ffffff':'#20ffffff') : (Theme.isLight ? '#f5ffffff':'#f52d2d32')"))
edit('dock/Dock',
 ('mask: Region { item: _catcherArea }','''BackgroundEffect.blurRegion:Region{
                    Region{item:MenuBarMetrics.glassEnabled ? _ctxMenu:null;radius:12}
                    Region{item:MenuBarMetrics.glassEnabled && _ctxSubmenu.visible ? _ctxSubmenu:null;radius:12}
                }
                mask: Region { item: _catcherArea }'''),
 ('width:        204','width: MenuBarMetrics.menuWidth(_ctxCol,204,parent.width-8)'),
 ('width:        192','width: MenuBarMetrics.menuWidth(_subCol,192,parent.width-8)'),
 ('radius:       10\n                    color:        Theme.popup("#EE181818")\n                    border.color: "#33ffffff"', 'radius:12\n                    color:MenuBarMetrics.menuFill\n                    border.color:MenuBarMetrics.menuBorder'),
 ('id: menuItem\n','''id: menuItem
        implicitWidth: labelMetrics.advanceWidth + 48
        TextMetrics{id:labelMetrics;text:menuItem.label;font.pixelSize:13}
        GalleryPngIcon{
            anchors.right:parent.right;anchors.rightMargin:8;anchors.verticalCenter:parent.verticalCenter
            visible:menuItem.checked;size:14;iconName:"check"
            foreground:_mi.containsMouse ? "white":Theme.textPrimary
        }
'''),
 ('menuItem.hasSubmenu ? 24','menuItem.hasSubmenu || menuItem.checked ? 24'),
 ('(menuItem.checked ? "✓  " : "") + menuItem.label','menuItem.label'),
 ('"#3d5ea6ff"','MenuBarMetrics.menuHighlight'),
 ('menuItem.enabled ? (menuItem.destructive ? "#ff6b6b" : "#f2f2f2") : "#66ffffff"', 'menuItem.enabled ? (_mi.containsMouse ? "white":menuItem.destructive ? "#ff6b6b":Theme.textPrimary) : Theme.textSecondary'),
 ('Theme.pick(Theme.textSecondary, "#aaffffff")','_mi.containsMouse ? "white":Theme.textSecondary'))
edit('widgets/WidgetContextMenu',
 ('import qs.services','import qs.services\nimport qs.components'),
 ('width: 210','width: 260'),
 ('color: Theme.accent','color: MenuBarMetrics.menuHighlight'),
 ('''Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        visible: row.modelData.checked === true
                        text: I18n.tr("✓")
                        color: Theme.textPrimary
                        font.pixelSize: 12
                        font.family: "SF Pro Text"
                        renderType: Text.NativeRendering''','''GalleryPngIcon {
                        anchors.right:parent.right
                        anchors.rightMargin:row.hasChildren ? 26:8
                        anchors.verticalCenter:parent.verticalCenter
                        visible:row.modelData.checked === true
                        iconName:"check";size:14
                        foreground:area.containsMouse ? "white":Theme.textPrimary'''),
 ('row.modelData.checkable === true ? 26 : 10','10'),
 ('row.isDisabled ? Qt.rgba(1, 1, 1, 0.35) :','row.isDisabled ? Theme.textSecondary : area.containsMouse ? "white" :'))
edit('topbar/menubar/applemenu/AppleMenu',
 ('rowHeight: 30','rowHeight: MenuBarMetrics.menuRowHeight'),
 ('hoverColor: Qt.rgba(1, 1, 1, 0.9)','hoverColor: MenuBarMetrics.menuHighlight'),
 ('hoverTextColor: "#000000"','hoverTextColor: "#ffffff"'),('radius: 5','radius: 6'))
edit('topbar/menubar/globalmenu/PopupMenu',('radius: 8','radius: 12'),('radius: 5','radius: 6'),('separator ? 9 : 28','separator ? 9 : MenuBarMetrics.menuRowHeight'),('? Theme.accent : "transparent"','? MenuBarMetrics.menuHighlight : "transparent"'))
edit('topbar/statusarea/notifcenter/NotifContextMenu',('radius: 14','radius: 12'),('radius: 8','radius: 6'),('containsMouse ? Qt.rgba(1, 1, 1, 0.10)','containsMouse ? MenuBarMetrics.menuHighlight'))

tray='topbar/statusarea/systemtray/'
edit(tray+'SysTrayItem', ('root.mapToItem(null, x, 0).x','root.mapToItem(null, root.trayItemSize/2, 0).x'))
item=root/'ui'/tray/'SysTrayItem.qml'
s=item.read_text()
a=s.index('    StatusSubMenuWindow {')
b=s.index('    RowLayout {',a)
item.write_text(s[:a]+"""    Loader {
        active:root.contextMenuOpen && !!root.item.menu
        sourceComponent: TrayContextMenuPanel {
            menuHandle:root.item.menu
            anchorX:root.contextMenuX
            screen:root.hostWindow?.screen || root.QsWindow.window.screen
            onCloseRequested:root.contextMenuOpen=false
        }
    }

"""+s[b:])
(root/'ui'/tray/'TrayContextMenuPanel.qml').write_text(Path(__file__).with_name('TrayContextMenuPanel.qml').read_text())
