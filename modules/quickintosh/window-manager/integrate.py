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
p=root/'components/WindowControls.qml';s=p.read_text();anchor='    function minimize() {';assert anchor in s
s=s.replace(anchor,anchor+'''\n        if(WindowManager.mode==='macos' && nativeClient){Quickshell.execDetached([Quickshell.env('QUICKINTOSH_CLI') || 'quickintosh','ipc','call','windowManager','minimize',nativeClient.address]);return}
''',1)
s=s.replace('    function toggleMaximize() {','''    function toggleMaximize() {
        if(WindowManager.mode==='macos' && nativeClient){
            dispatcher.script='if hl._quickintoshWM then hl._quickintoshWM.zoom('+JSON.stringify(nativeClient.address)+',false) end'
            dispatcher.running=true;return
        }
''',1);p.write_text(s)
p=root/'tahoedock/TahoeDockSurface.qml';s=p.read_text()
s=s.replace(' function activate(entry,modifiers,tile){',''' function activate(entry,modifiers,tile){
  const minimized=(entry.instances || []).find(w=>String(w.wsName || '').startsWith('special:hidden_') && !String(w.address).startsWith('finder-minimized:'))
  if(minimized){WindowManager.request(minimized.address,true);return}
''',1)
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
s=s.replace('                if (t.ws < 0) {','''                if (WindowManager.cache[t.addr] || (WindowManager.mode==='macos' && t.ws < 0)) {WindowManager.request(t.addr,true);return}
                if (t.ws < 0) {''',1);p.write_text(s)
