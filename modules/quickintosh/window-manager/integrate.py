"""Build the reversible Dock genie and connect native window controls."""
from pathlib import Path
import shutil,subprocess,sys
root=Path(sys.argv[1]);here=Path(__file__).parent;qsb=sys.argv[2]
for name in ('WindowManager.qml','WindowGenie.qml'):
 shutil.copyfile(here/name,root/'services'/name)
for name in ('genie.vert','genie.frag'):
 subprocess.run([qsb,'--glsl','100 es,120,150','--hlsl','50','--msl','12','-o',str(root/'services'/(name+'.qsb')),str(here/name)],check=True)
p=root/'services/qmldir';p.write_text(p.read_text()+'\nsingleton WindowManager WindowManager.qml\nWindowGenie WindowGenie.qml\n')
p=root/'shell.qml';s=p.read_text().replace('    id: appRoot','    id: appRoot\n    property var windowManager:WindowManager',1);p.write_text(s)
p=root/'components/WindowControls.qml';s=p.read_text()
s=s.replace('    function toggleMaximize() {','''    function toggleMaximize() {
        if(WindowManager.mode==='macos' && nativeClient){
            dispatcher.script='if hl._quickintoshWM then hl._quickintoshWM.zoom('+JSON.stringify(nativeClient.address)+',false) end'
            dispatcher.running=true;return
        }
''',1);p.write_text(s)
p=root/'tahoedock/TahoeDockSurface.qml';s=p.read_text()
s=s.replace('readonly property bool shown:','readonly property bool shown:(WindowManager.current && (WindowManager.targets[WindowManager.current.address]?.monitor===dock.screen?.name)) || ',1)
anchor='       id:tile;entry:slot.modelData;';assert anchor in s
s=s.replace(anchor,'''       Component.onCompleted:targetDelay.restart()
       onWidthChanged:targetDelay.restart()
       onHeightChanged:targetDelay.restart()
       Timer{id:targetDelay;interval:90;onTriggered:{
        const p=tile.mapToItem(dock.contentItem,tile.width/2,tile.height/2)
        const rect={x:root.origin.x+p.x-root.actualSize/2,y:root.origin.y+p.y-root.actualSize/2,width:root.actualSize,height:root.actualSize}
        if(root.options.position==='bottom')rect.y=Math.min(rect.y,root.origin.y+dock.height-root.actualSize-8)
        if(root.options.position==='left')rect.x=Math.max(rect.x,root.origin.x+8)
        if(root.options.position==='right')rect.x=Math.min(rect.x,root.origin.x+dock.width-root.actualSize-8)
        for(const w of slot.modelData.instances || [])WindowManager.registerTarget(w.address,rect,dock.screen?.name,root.options.position)
       }}
       Connections{target:root;function onEntriesChanged(){targetDelay.restart()}function onActualSizeChanged(){targetDelay.restart()}}
       Connections{target:dock;function onShownChanged(){targetDelay.restart()}}
'''+anchor,1);p.write_text(s)
p=root/'ui/switcher/WindowSwitcher.qml';s=p.read_text()
s=s.replace('    property var pending: null','''    property var pending: null
    property bool restoreOnCommit: false
    property string logicalApp: ""''')
s=s.replace('        var seen = {}','''        // Keep MRU order within each group, but prefer visible windows.
        function rank(handle) {
            return WindowManager.rank(root.hyprFor(handle)?.lastIpcObject?.workspace?.name)
        }
        order.sort((a,b)=>rank(a) && rank(b) ? rank(b)-rank(a) : Number(!!rank(a))-Number(!!rank(b)))
        var seen = {}''')
s=s.replace('                handle: t,','                minimized: rank(t)>0, handle: t,')
s=s.replace('            root.index = 0','            root.index = Math.max(0,list.findIndex(a=>a.cls===root.logicalApp))',1)
s=s.replace('function commit() {','function commit(restore=false) {\n        root.restoreOnCommit=restore',1)
s=s.replace('                if (t.ws < 0) {','''                if (t.minimized) {
                    root.logicalApp=t.cls
                    if(root.restoreOnCommit || !WindowManager.macKeys) WindowManager.request(t.addr,true)
                    return
                }
                root.logicalApp=""
                if (t.ws < 0) {''',1)
s=s.replace('if hl._quickintoshMacState then hl._quickintoshMacState.restore(', 'if hl._quickintoshMacState then (hl._quickintoshMacState.unhide or hl._quickintoshMacState.restore)(')
s=s.replace('function onActiveToplevelChanged() { root.track()', 'function onActiveToplevelChanged() { root.logicalApp="";root.track()')
s=s.replace('event.key === Qt.Key_Return || event.key === Qt.Key_Enter) root.commit()', 'event.key === Qt.Key_Return || event.key === Qt.Key_Enter) root.commit(!!(event.modifiers & Qt.AltModifier))')
s=s.replace('                        root.commit()\n                        event.accepted', '''                        if(event.key===Qt.Key_Alt && (event.modifiers & Qt.MetaModifier)) return
                        root.commit(event.key===Qt.Key_Meta && !!(event.modifiers & Qt.AltModifier))
                        event.accepted''')
p.write_text(s)
p=root/'ui/dock/Dock.qml'
s=p.read_text().replace('wsName:       c.workspace', 'focusOrder: c.focusHistoryID ?? 999999, wsName:       c.workspace')
anchor='    id: dockRoot'
assert anchor in s
s=s.replace(anchor,anchor+'''
    // A click immediately after the animation must see the new workspace.
    Connections { target: WindowManager; function onWindowStateChanged() { refreshMinimized.restart() } }
    Timer {
        id: refreshMinimized
        interval: 40
        onTriggered: {
            if (_hyprClients.running) restart()
            else _hyprClients.running = true
        }
    }''',1)
s=s.replace('wsName:  c.wsName,','focusOrder:c.focusOrder, wsName:  c.wsName,')
s=s.replace('ws: c.ws, wsName: c.wsName', 'ws: c.ws, focusOrder:c.focusOrder, wsName: c.wsName')
p.write_text(s)
