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
        if(root.options.position==='bottom')rect.y=Math.min(rect.y,root.origin.y+dock.height-root.actualSize-root.metrics.edge)
        if(root.options.position==='left')rect.x=Math.max(rect.x,root.origin.x+root.metrics.edge)
        if(root.options.position==='right')rect.x=Math.min(rect.x,root.origin.x+dock.width-root.actualSize-root.metrics.edge)
        for(const w of slot.modelData.instances || [])WindowManager.registerTarget(w.address,rect,dock.screen?.name,root.options.position)
       }}
       Connections{target:root;function onEntriesChanged(){targetDelay.restart()}function onMetricsChanged(){targetDelay.restart()}}
       Connections{target:dock;function onShownChanged(){targetDelay.restart()}}
'''+anchor,1);p.write_text(s)
p=root/'ui/switcher/WindowSwitcher.qml';s=p.read_text()
# The whole switching policy lives in one file; the panel below it stays as polished.
a=s.index('    property bool opened: false');b=s.index('    Loader {\n        active: root.opened',a)
s=s[:a]+(here/'WindowSwitching.qml.inc').read_text()+s[b:]
def change(before,after):
 global s
 assert before in s,before
 s=s.replace(before,after,1)
change('active: root.opened','active: root.shown')
change('implicitWidth: Math.min(maxWidth,count * cell + 48)','implicitWidth: Math.min(maxWidth,Math.max(root.titled ? 420:0,count * cell + 48))')
change('text:root.apps[root.index]?.name || ""','text:root.apps[root.index]?.caption || ""')
change('if (event.key === Qt.Key_Alt || event.key === Qt.Key_Meta) {','if (event.key === Qt.Key_Alt || event.key === Qt.Key_Meta) {\n                        if(event.key===Qt.Key_Alt && (event.modifiers & Qt.MetaModifier)) return')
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
# hyprctl lists windows by stacking, so raising one swapped the running icons
# under the pointer. An app keeps the place it first got while it is running.
for before,after in (('    property var groupedClients: []','    property var groupedClients: []\n    property var groupOrder: []'),
 ('        var result = []\n        for (var j = 0; j < order.length; j++)','        order = stableOrder(dockRoot.groupOrder, order)\n        dockRoot.groupOrder = order\n        var result = []\n        for (var j = 0; j < order.length; j++)'),
 ('    function _rebuildGroupedClients() {',(here/'DockOrder.qml.inc').read_text()+'\n    function _rebuildGroupedClients() {')):
 assert s.count(before)==1,before
 s=s.replace(before,after)
p.write_text(s)
