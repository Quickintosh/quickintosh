"""Wire checked actions into the final assembled menus, preserving item IDs."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent;python=sys.argv[2]
def edit(name,old,new,count=1):
 p=root/name;s=p.read_text();assert s.count(old)==count,(name,old[:80],s.count(old));p.chmod(p.stat().st_mode|0o200);p.write_text(s.replace(old,new))
def save(name,s):
 p=root/name;p.chmod(p.stat().st_mode|0o200);p.write_text(s)
shutil.copyfile(here/'backend.py',root/'services/menu-actions.py')
(root/'services/MenuActions.qml').write_text((here/'MenuActions.qml').read_text().replace('@PYTHON@',python))
p=root/'services/qmldir';save('services/qmldir',p.read_text()+'\nsingleton MenuActions MenuActions.qml\n')
base='ui/topbar/menubar/globalmenu/'
service=base+'GlobalMenuService.qml'
edit(service,'    function classify(id) {','''    function classify(id) {
        if (id === "org.quickintosh.Installer" ||
            (id === "io.github.kolunmi.Bazaar" && root.windowSnapshot.initialTitle === "App Store"))
            return "quickintoshWindow"''')
edit(service,'        default: return Fallback.menus','''        case "quickintoshWindow":
            return Fallback.menus.concat([{label:I18n.tr("Window"),items:[
                {label:I18n.tr("Zoom"),windowAction:"maximize"}
            ]}])
        default: return Fallback.menus''')
n=base+'PopupMenu.qml';s=(root/n).read_text();a=s.index('    function trigger(modelData) {');b=s.index('    function openSub(',a)
s=s[:a]+'''    property var actionTarget:({})
    Connections{target:root;function onOpenedChanged(){if(root.opened && root.menuDepth===0)root.actionTarget=Object.assign({},GlobalMenuService.windowSnapshot)}}
    function trigger(modelData) {
        if(modelData.disabled || modelData.separator)return
        const target=Object.assign({},root.actionTarget)
        const desktop=GlobalMenuService.desktopMode
        root.subIndex=-1
        root.closeRequested()
        Qt.callLater(function(){
            if(modelData.nativeAction!==undefined){NativeAppMenus.invoke(modelData.nativeOwner,modelData.nativeAction,Number(target.pid || 0));return}
            if(modelData.helpAction){
                const url=modelData.helpAction==='finder' ? 'https://github.com/Quickintosh/quickintosh/tree/main/modules/quickintosh/finder':'https://github.com/Quickintosh/quickintosh'
                MenuActions.command(['xdg-open',url]);return
            }
            if(modelData.windowAction){MenuActions.windowAction(target,modelData.windowAction);return}
            if(modelData.finderAction){FinderMenus.execute(modelData.finderAction);return}
            if(modelData.command){MenuActions.command(modelData.command);return}
            if(desktop && modelData.desktopAction){FinderMenus.execute(modelData.desktopAction);return}
            const steps=modelData.chord || (modelData.key ? [{mods:modelData.mods || '',key:modelData.key}]:[])
            if(steps.length)MenuActions.shortcut(target,steps,modelData.terminalAction)
            else MenuActions.report('Unsupported menu action')
        })
    }

'''+s[b:]
anchor='            item.opened = Qt.binding(function() { return root.subIndex !== -1 })';assert anchor in s
s=s.replace(anchor,anchor+'\n            item.actionTarget = Qt.binding(function(){return root.actionTarget})',1)
save(n,s)
# About and view preferences must open their named interface, not an unrelated page.
n=base+'data/FinderMenus.qml'
edit(n,"command('About Quickintosh',['xdg-open','https://github.com/Quickintosh/quickintosh.github.io'])","{label:I18n.tr('About Quickintosh'),finderAction:'about'}")
edit(n,"{label:I18n.tr('Show View Options…'),finderAction:'settings'}","{label:I18n.tr('Show View Options…'),finderAction:'view-options'}")
edit(n,"command('Quickintosh Help',['xdg-open','https://github.com/Quickintosh/quickintosh.github.io#readme']),\n   command('Files Help',['xdg-open','help:gnome-help/files'])","{label:I18n.tr('Quickintosh Help'),helpAction:'quickintosh'},\n   {label:I18n.tr('Finder Help'),helpAction:'finder'}")
edit(n,"else if(action==='settings')SettingsLauncher.open('DockPage')","else if(action==='about')MenuActions.command(['quickintosh','ipc','call','rice','about'])\n  else if(action==='settings')SettingsLauncher.open('desktop')\n  else if(action==='view-options'){if(root.desktop)SettingsLauncher.open('desktop');else MenuActions.command(['gapplication','action','org.gnome.Nautilus','preferences'])}")
edit('shell.qml','        function settings(): void { SettingsLauncher.open("") }','        function settings(): void { SettingsLauncher.open("") }\n        function about(): void { appRoot.aboutOpened=true }')
# Selected application headers use the same checked launcher.
n='ui/topbar/menubar/activewindows/ActiveWindow.qml'
s=(root/n).read_text().replace('Quickshell.execDetached(entry.command)','MenuActions.command(entry.command)');save(n,s)
# Native actions retain the owner captured before the menu stole keyboard focus.
n='services/NativeAppMenus.qml'
edit(n,"function invoke(owner,id){send({action:'invoke',owner:owner,id:id})}","function invoke(owner,id,targetPid){send({action:'invoke',owner:owner,id:id,targetPid:targetPid || root.focusedPid,token:++root.actionSerial})}")

edit('services/NativeAppMenus.qml',' property var menus:[]',' property var menus:[]\n property int actionSerial:0')
edit('services/NativeAppMenus.qml',"if(result.pid===root.focusedPid)root.menus=result.menus", "if(result.actionResult!==undefined){if(!result.ok)MenuActions.report(result.error || 'Action failed')}else if(result.pid===root.focusedPid)root.menus=result.menus")

# Menu width follows translated labels and shortcuts, within the screen budget.
n=base+'PopupMenu.qml'
edit(n,'    property var actionTarget:({})','''    property int keyboardIndex:-1
    property var keyboardViewport:null
    property var keyboardRepeater:null
    FontMetrics{id:labelMetrics;font.family:"SF Pro Text";font.pixelSize:13}
    FontMetrics{id:shortcutMetrics;font.family:"SF Pro Text";font.pixelSize:12}
    function measuredWidth(){
        let width=300
        for(const item of root.items){
            if(item.separator)continue
            const shortcut=item.nativeShortcut || (item.chord ? ShortcutSymbols.formatChord(item.chord):ShortcutSymbols.format(item.mods || '',item.key || ''))
            width=Math.max(width,Math.ceil(labelMetrics.advanceWidth(String(item.label || ''))+shortcutMetrics.advanceWidth(String(shortcut || ''))+78))
        }
        return width
    }
    function nextEnabled(direction){
        for(let offset=1;offset<=root.items.length;offset++){
            const start=root.keyboardIndex<0 ? (direction>0 ? -1:0):root.keyboardIndex
            const i=(start+direction*offset+root.items.length)%root.items.length
            const item=root.items[i]
            if(item && !item.disabled && !item.separator){root.keyboardIndex=i;return}
        }
    }
    property var actionTarget:({})''')
edit(n,'                    width: 300','                    width: Math.min(root.measuredWidth(),Math.max(80,screen.width-20))')
edit(n,'                WlrLayershell.keyboardFocus: WlrKeyboardFocus.None','                WlrLayershell.keyboardFocus: root.opened ? WlrKeyboardFocus.Exclusive:WlrKeyboardFocus.None')
edit(n,'                MouseArea {\n                    anchors.fill: parent','''                FocusScope{
                    id:menuKeyboard;anchors.fill:parent;focus:true
                    Component.onCompleted:Qt.callLater(()=>menuKeyboard.forceActiveFocus())
                    Connections{target:root;function onOpenedChanged(){if(root.opened)Qt.callLater(()=>menuKeyboard.forceActiveFocus())}}
                    Connections{target:panel;function onVisibleChanged(){if(panel.visible){root.keyboardIndex=-1;menuKeyboard.forceActiveFocus()}}}
                    Keys.onPressed:event=>{
                        if(event.key===Qt.Key_Escape || (event.key===Qt.Key_Left && root.menuDepth>0))root.closeRequested()
                        else if(event.key===Qt.Key_Down)root.nextEnabled(1)
                        else if(event.key===Qt.Key_Up)root.nextEnabled(-1)
                        else if([Qt.Key_Return,Qt.Key_Enter,Qt.Key_Space,Qt.Key_Right].includes(event.key)){
                            const item=root.items[root.keyboardIndex]
                            if(!item || item.disabled || item.separator){event.accepted=true;return}
                            if(item.submenu || item.nativeSubmenu){const row=menuItems.itemAt(root.keyboardIndex);const p=row.mapToItem(null,row.width,0);root.openSub(root.keyboardIndex,p.x,p.y)}
                            else if(event.key!==Qt.Key_Right)root.trigger(item)
                        }else{event.accepted=false;return}
                        event.accepted=true
                    }
                }
                MouseArea {
                    anchors.fill: parent''')
edit(n,'                        Repeater {\n                            model: root.items','                        Repeater {\n                            id:menuItems\n                            model: root.items')
s=(root/n).read_text();s=s.replace('(rowMouse.containsMouse && !menuRow.isDisabled)','((rowMouse.containsMouse || root.keyboardIndex===menuRow.index) && !menuRow.isDisabled)')
s=s.replace('                                    onEntered: {\n                                        if (menuRow.hasSubmenu)', '                                    onEntered: {\n                                        root.keyboardIndex=-1\n                                        if (menuRow.hasSubmenu)',1)
s=s.replace('                                        text: menuRow.modelData.label ? menuRow.modelData.label : ""','                                        objectName:"menubar-action-label"\n                                        text: menuRow.modelData.label ? menuRow.modelData.label : ""\n                                        font.family:"SF Pro Text"')
save(n,s)
# Header overflow must use the real left-hand allocation, not the screen width.
n=base+'GlobalMenuBar.qml'
edit(n,'    property int reservedRight: 260','    property int reservedRight: 260\n    property real availableWidth:Math.max(0,Window.width-root.reservedLeft-root.reservedRight)\n    onAvailableWidthChanged:root.recomputeOverflow()')
edit(n,'var avail = Window.width - root.reservedLeft - root.reservedRight','var avail = root.availableWidth')
n='ui/topbar/menubar/MenuBar.qml'
edit(n,'    Item {\n        Layout.preferredHeight:', '    Item {\n        id:appleSlot\n        objectName:"menubar-apple-slot"\n        Layout.preferredHeight:')
edit(n,'    ActiveWindow {\n        Layout.alignment:', '    ActiveWindow {\n        id:activeAppLabel\n        Layout.alignment:')
edit(n,'    GlobalMenuBar {\n        Layout.alignment:', '    GlobalMenuBar {\n        availableWidth:Math.max(0,menuBarRoot.availableWidth-(appleSlot.visible ? appleSlot.Layout.preferredWidth:0)-activeAppLabel.implicitWidth-2*MenuBarMetrics.controlGap)\n        Layout.maximumWidth:availableWidth\n        Layout.alignment:')

# Apple menu launchers report failures using the same result path.
n='ui/topbar/menubar/applemenu/AppleMenu.qml'
edit(n,'Quickshell.execDetached(["xdg-open", root.packagesUrl])','MenuActions.command(["xdg-open", root.packagesUrl])')
edit(n,'label: I18n.tr("App Store")','label: I18n.tr("Apps")')
edit(n,'            dimmed: root.packagesUrl === ""\n','')
edit(n,'                if (root.packagesUrl === "") return\n                MenuActions.command(["xdg-open", root.packagesUrl])','                LauncherState.openApplications()')
edit(n,'onActivated: _kill.running = true','onActivated:{root.closeRequested();MenuActions.command(["hyprctl","kill"])}')
edit(n,'onActivated: _suspend.running = true','onActivated:{root.closeRequested();MenuActions.command(["systemctl","suspend"])}')
# Prevent fixed English widths from clipping translated labels and shortcuts.
edit(n,'readonly property int menuWidth: 260','''FontMetrics{id:appleLabelMetrics;font.family:"SF Pro Text";font.pixelSize:13}
    readonly property int menuWidth:{
        let width=260
        for(const key of ['About Quickintosh','System Settings…','Apps','Installateur Quickintosh…','Recent Items','Force Quit…','Sleep','Restart…','Shut Down…','Log Out…','Lock Screen'])
            width=Math.max(width,Math.ceil(appleLabelMetrics.advanceWidth(I18n.tr(key))+102))
        return width
    }''')
# Recent items still show native filenames, not translations of user data.

# Translated menus stay inside the usable screen. Long lists remain scrollable
# at 200% rather than silently clipping their last actions.
n=base+'PopupMenu.qml'
edit(n,'                    x: root.xPos','                    x:Math.max(10,Math.min(root.xPos,screen.width-width-10))')
edit(n,'                    y: root.yPos','                    y:Math.max(MenuBarMetrics.panelTop,Math.min(root.yPos,screen.height-height-10))')
edit(n,'                    height: itemsColumn.implicitHeight + 12','                    height:Math.min(itemsColumn.implicitHeight+12,Math.max(80,screen.height-MenuBarMetrics.panelTop-10))')
edit(n,'                    ColumnLayout {\n                        z:1','''                    Flickable{
                        id:menuScroll;anchors.fill:parent;anchors.margins:1;z:1
                        Component.onCompleted:{root.keyboardViewport=menuScroll;root.keyboardRepeater=menuItems}
                        contentWidth:width;contentHeight:itemsColumn.implicitHeight+12
                        clip:true;boundsBehavior:Flickable.StopAtBounds
                    ColumnLayout {
                        z:1''')
edit(n,'                        width: menuContainer.width','                        width: menuScroll.width')
edit(n,'                    }\n                }\n\n                \n            }','                    }\n                    }\n                }\n\n                \n            }')
# Keyboard selection reveals the same row that pointer/scroll users can reach.
edit(n,'if(item && !item.disabled && !item.separator){root.keyboardIndex=i;return}','''if(item && !item.disabled && !item.separator){
                root.keyboardIndex=i
                const row=root.keyboardRepeater ? root.keyboardRepeater.itemAt(i):null
                const viewport=root.keyboardViewport
                if(row && viewport){if(row.y<viewport.contentY)viewport.contentY=row.y;else if(row.y+row.height>viewport.contentY+viewport.height)viewport.contentY=Math.min(viewport.contentHeight-viewport.height,row.y+row.height-viewport.height)}
                return
            }''')

# User directories are platform locations, not translated folder-name guesses.
n=base+'data/FinderMenus.qml'
for label,folder,key in [('Documents','Documents','DOCUMENTS'),('Downloads','Downloads','DOWNLOAD'),('Pictures','Pictures','PICTURES'),('Music','Music','MUSIC'),('Videos','Videos','VIDEOS')]:
 edit(n,"path('"+label+"',Quickshell.env('HOME')+'/"+folder+"')","{label:I18n.tr('"+label+"'),userDirectory:'"+key+"'}")
edit(n,"onAccepted:Quickshell.execDetached(['rice-file-manager',String(selectedFolder)])","onAccepted:MenuActions.command(['rice-file-manager',String(selectedFolder)])")
n=base+'PopupMenu.qml'
edit(n,'            if(modelData.command){MenuActions.command(modelData.command);return}','            if(modelData.userDirectory){MenuActions.location(modelData.userDirectory);return}\n            if(modelData.command){MenuActions.command(modelData.command);return}')
edit('services/MenuActions.qml',' function command(argv){return request({kind:\'command\',argv:argv})}'," function command(argv){return request({kind:'command',argv:argv})}\n function location(name){return request({kind:'location',directory:name})}")
# A keyboard-capable layer temporarily clears Hyprland's active client. Retain
# the captured app through that empty focus event, then query again on close.
# A different real client is never ignored, and the action worker still checks
# that the original address/PID exists before it can dispatch anything.
n=base+'GlobalMenuService.qml'
edit(n,'    function refreshFocus(){', '''    function acceptWindowSnapshot(next){
        if(!next.address && MenuCoordinator.owner && root.windowSnapshot.address)return
        if(JSON.stringify(next)!==JSON.stringify(root.windowSnapshot))root.windowSnapshot=next
    }
    Connections{target:MenuCoordinator;function onOwnerChanged(){if(!MenuCoordinator.owner)focusRefresh.restart()}}
    function refreshFocus(){''')
edit(n,'if(JSON.stringify(next)!==JSON.stringify(root.windowSnapshot))root.windowSnapshot=next;if(root.reclaimAppFocus', 'root.acceptWindowSnapshot(next);if(root.reclaimAppFocus')
# Owned Settings navigation exposes real availability to its menu instead of
# presenting Back/Forward as active while their handlers cannot navigate.
n=base+'data/SettingsMenus.qml';s=(root/n).read_text()
s=s.replace('import Quickshell\n','import Quickshell\nimport Quickshell.Io\n')
s=s.replace('QtObject {','Item {\n id:root\n property bool canBack:false\n property bool canForward:false\n function refresh(){if(!stateQuery.running)stateQuery.running=true}\n Process{id:stateQuery;command:[Quickshell.env(\'QUICKINTOSH_QS\') || \'qs\',\'-p\',Quickshell.shellPath(\'settings.qml\'),\'ipc\',\'call\',\'settingsWindow\',\'state\'];stdout:StdioCollector{onStreamFinished:{try{const state=JSON.parse(text);root.canBack=state.position>0;root.canForward=state.position<state.history.length-1}catch(_){root.canBack=false;root.canForward=false}}}}')
s=s.replace("item('Back','back'),item('Forward','forward')","Object.assign(item('Back','back'),{disabled:!root.canBack}),Object.assign(item('Forward','forward'),{disabled:!root.canForward})")
save(n,s)
n=base+'GlobalMenuBar.qml'
edit(n,'    function openMenu(index, x, items) {','    function openMenu(index, x, items) {\n        if(GlobalMenuService.category===\'settings\')SettingsMenus.refresh()')
edit(n,'import qs.ui.topbar.menubar.globalmenu\n','import qs.ui.topbar.menubar.globalmenu\nimport qs.ui.topbar.menubar.globalmenu.data\n')
edit(n,'if (root.openIndex >= 0 && NativeAppMenus.menus.length)', 'if (root.openIndex >= 0)')

# The containing topbar sizes this row to its implicit width. Its menu budget
# must come from the independently allocated slot, never back from that row's
# actual width (which collapses as overflow hides its own menu labels).
n='ui/topbar/menubar/MenuBar.qml'
edit(n,'    property bool appleActive: false','    property bool appleActive: false\n    property real availableWidth:800')
n='ui/topbar/TopBar.qml'
edit(n,'                id: menuBarContent','                id: menuBarContent\n                availableWidth:menuBarItem.Layout.maximumWidth')
n=base+'GlobalMenuBar.qml'
edit(n,'    id: root','    id: root\n    objectName:"global-menubar"')
edit(n,'        id: repeaterMain','        id: repeaterMain\n        onCountChanged:Qt.callLater(root.recomputeOverflow)')
edit(n,'            id: menuLabel','            id: menuLabel\n            objectName:"global-menu-title"\n            onImplicitWidthChanged:Qt.callLater(root.recomputeOverflow)')
edit(n,'        id: overflowBtn','        id: overflowBtn\n        objectName:"global-menu-overflow"')

# Reserve the overflow button's width before choosing visible menu labels.
n=base+'GlobalMenuBar.qml'
edit(n,'        root.overflowStart = cut','        if(cut<repeaterMain.count){\n            used=0\n            const budget=Math.max(0,avail-overflowBtn.implicitWidth-root.spacing)\n            cut=repeaterMain.count\n            for(let i=0;i<repeaterMain.count;i++){\n                const item=repeaterMain.itemAt(i)\n                if(!item)continue\n                used+=item.implicitWidth+root.spacing\n                if(used>budget){cut=i;break}\n            }\n        }\n        root.overflowStart = cut')

# Terminal menu labels remain stable while dispatch uses each app's own actions.
n=base+'data/Terminal.qml';s=(root/n).read_text()
for label,action in [('Copier','copy'),('Coller','paste'),('Rechercher','search'),('Zoom avant','zoom-in'),('Zoom arrière','zoom-out'),('Réinitialiser zoom','zoom-reset'),('Plein écran','fullscreen')]:
 anchor='label: I18n.tr("'+label+'"),'
 assert s.count(anchor)==1,(label,s.count(anchor))
 s=s.replace(anchor,anchor+' terminalAction:"'+action+'",',1)
save(n,s)

# Use real desktop undo/clipboard handlers, and maximize without fullscreen.
n=base+'data/FinderMenus.qml';s=(root/n).read_text()
s=s.replace("item('Undo','CTRL','Z','',desktop),item('Redo','CTRL SHIFT','Z','',desktop)","item('Undo','CTRL','Z','undo'),item('Redo','CTRL SHIFT','Z','redo')")
s=s.replace("   item('Zoom','','F11','',desktop),", "   {label:I18n.tr('Zoom'),windowAction:'maximize',disabled:desktop},")
s=s.replace("  else if(action==='paste')QuickLookState.fileAction('paste',[],'',DesktopFiles.dir)","  else if(action==='undo' || action==='redo')DesktopFiles.undoFiles(action==='redo')\n  else if(action==='paste')DesktopFiles.pasteSelection()")
a=s.index("  else if(action==='copy' || action==='cut'){");b=s.index("  else if(action==='go-folder')",a)
s=s[:a]+"  else if(action==='copy' || action==='cut')DesktopFiles.fileCommand(action,selection)\n"+s[b:]
save(n,s)
