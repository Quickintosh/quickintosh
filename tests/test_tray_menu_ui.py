"""Exercise compiled tray layout with private application menu data in Sway."""
import os
os.environ.update(GIO_USE_VFS="local", GIO_USE_VOLUME_MONITOR="unix", QT_NO_XDG_DESKTOP_PORTAL="1")
import inspect,sys
from pathlib import Path
import test_shell_locale_menus_ui as m
source=Path(sys.argv[sys.argv.index('--source')+1])
tray=source/'ui/topbar/statusarea/systemtray'
panel=(tray/'TrayContextMenuPanel.qml').read_text()
a=panel.index('            QsMenuOpener')
b=panel.index('            MouseArea',a)
panel=panel[:a]+panel[b:]
panel=panel.replace('model:opener.children','model:panel.owner ? panel.owner.entry.items : root.menuHandle')
panel=panel.replace('required property var menuHandle','property var menuHandle:[qa.action("Connect"),{isSeparator:true,hasChildren:false,enabled:false},qa.action("Hide"),qa.action("Options",[qa.action("Active")])]').replace('required property real anchorX','property real anchorX:qa.widthHint')
m.QML=panel[:panel.index('PanelWindow {')]+'''import QtTest
import Quickshell.Io
import qs.ui.topbar.statusarea.systemtray
ShellRoot {
 id:qa
 property int widthHint:770
 property int calls:0
 function action(text,items){return {isSeparator:false,text:text,enabled:true,checkState:text==="Active"?2:0,hasChildren:!!items,items:items,triggered:()=>qa.calls++}}
 TestCase{id:pointer;when:false}
 Component { SysTrayItem {} }
 '''+panel[panel.index('PanelWindow {'):].rstrip()[:-1]+'''
 onCloseRequested:visible=false
 IpcHandler{
  target:"localeMenus"
  function state():string{return JSON.stringify({ready:panels.itemAt(0)?.height===99,w:panels.itemAt(0)?.width,n:panels.count,calls:qa.calls,shown:root.visible,h:panels.itemAt(0)?.height,limit:root.height-MenuBarMetrics.panelTop-8})}
  function longList():void{root.visible=true;root.select(0,null);root.menuHandle=Array.from({length:50},(_,i)=>qa.action("Very long menu label that extends beyond the maximum width "+i))}
  function theme(mode:string):void{ShellConfig.options.appearance.mode=mode}
  function click(sub:bool):void{pointer.mouseClick(panels.itemAt(sub?1:0),30,sub?18:80)}
 }
 }
}'''
s=inspect.getsource(m.main)
s=s[:s.index("    wait(lambda s:s['ready']);")]+"""    state=wait(lambda s:s['ready'])
    assert state['w']==180,state
    ipc('click','false');wait(lambda s:s['n']==2)
    for mode in ('dark','light'):
     ipc('theme',mode);time.sleep(.4)
     subprocess.run(['grim',str(a.output/f'tray-{scale}-{mode}.png')],env=e,check=True)
    ipc('click','true');wait(lambda s:s['calls']==1 and not s['shown'])
    ipc('longList');wait(lambda s:s['w']==320 and s['h']==s['limit'])
"""+s[s.index('    os.killpg(proc.pid'):]
exec(s.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS tray menus'),m.__dict__)
if __name__=='__main__':m.main()
