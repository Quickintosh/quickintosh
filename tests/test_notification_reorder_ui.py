"""Exercise the compiled notification grid with Qt pointer events in private Sway."""
import inspect,sys
import os
os.environ.update(GIO_USE_VFS="local", GIO_USE_VOLUME_MONITOR="unix", QT_NO_XDG_DESKTOP_PORTAL="1")
from pathlib import Path
import test_shell_locale_menus_ui as m
source=Path(sys.argv[sys.argv.index('--source')+1])
text=(source/'ui/topbar/statusarea/notifcenter/NotifCenter.qml').read_text()
a=text.rindex('Item {',0,text.index('id: _widgetFlow'))
flow=text[a:text.index('                            Item {\n                                Layout.fillWidth: true\n                                Layout.preferredHeight: 28',a)]
m.QML="""import QtQuick
import QtQuick.Layouts
import "ui/topbar/statusarea/notifcenter/NotificationGrid.js" as GridSlots
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.components
import qs.ui.widgets
ShellRoot {id:qa
 TestCase{id:tester;when:false}
 FloatingWindow{visible:true;title:"Widget layout";color:"#253846"
  Flickable{id:notificationScroll;property real cardWidth:320;width:330;height:430;anchors.centerIn:parent;contentWidth:330;contentHeight:col.implicitHeight
   ColumnLayout{id:col;x:10;y:10;width:320
   """+flow+"""
   }
  }
 }
 function resetItems(){WidgetState.notifCenter=[{id:"a",type:"stopwatch",size:"s"},{id:"b",type:"clock",size:"s",variant:"analog"}]}
 IpcHandler{target:"localeMenus"
  function gaps():void{
   WidgetState.notifCenter=[{id:"a",type:"stopwatch",size:"s",gridSlot:2},{id:"b",type:"clock",size:"s",gridSlot:7}]
   ShellConfig.options.controlCenter.items=[{uid:"music",type:"musicWidget",x:0,y:2},{uid:"bt",type:"btWidget",x:3,y:6}]
  }
  function packed():string{
   const c=ControlCatalog.packedLayout
   return JSON.stringify([slots.itemAt(0).y,slots.itemAt(1).x,slots.itemAt(1).y,c.music.yPos,c.bt.xPos,c.bt.yPos])
  }
  function seed():void{qa.resetItems()}
  function state():string{return JSON.stringify({x:slots.itemAt(0)?.x,count:slots.count,ready:slots.count===2,first:WidgetState.notifCenter[0]?.id})}
  function back():void{
   tester.mousePress(notificationScroll,240,70)
   for(let i=1;i<=15;i++)tester.mouseMove(notificationScroll,240-i*12,70,15)
   tester.mouseRelease(notificationScroll,60,70)
  }
  function music():void{WidgetState.notifCenter=[{id:"music",type:"musicsticker",variant:"card",size:"l"}]}
  function edit():void{WidgetState.openGallery("notifCenter")}
  function removeFirst():void{tester.mouseClick(notificationScroll,7,14)}
  function reopen():void{WidgetState.closeGallery();WidgetState.openGallery("notifCenter")}
  function move():void{
   tester.mousePress(notificationScroll,60,70)
   for(let i=1;i<=15;i++)tester.mouseMove(notificationScroll,60+i*12,70,15)
   tester.mouseRelease(notificationScroll,240,70)
  }
 }
}"""
s=inspect.getsource(m.main)
s=s[:s.index("    wait(lambda s:s['ready']);")]+"""    time.sleep(.4);ipc("seed")
    wait(lambda s:s['ready'])
    for expected in ['a','b','a']:
     if expected!='a' or report and report[-1]['first']=='b':ipc('move')
     state=wait(lambda s:s['first']==expected)
     time.sleep(.4)
     subprocess.run(['grim',str(a.output/f'widgets-{scale}-{expected}.png')],env=e,check=True)
     report.append(dict(scale=scale,**state))
    ipc('edit');time.sleep(.3)
    subprocess.run(['grim',str(a.output/f'minus-{scale}.png')],env=e,check=True)
    ipc('removeFirst');time.sleep(.4)
    assert json.loads(ipc('state'))['first']=='b'
    ipc('reopen');time.sleep(.4)
    assert json.loads(ipc('state'))['first']=='b'
    assert json.loads(ipc('state'))['x']==167
    ipc('back');time.sleep(.4)
    assert json.loads(ipc('state'))['x']==0
    ipc('move');time.sleep(.4)
    ipc('reopen');time.sleep(.3)
    assert json.loads(ipc('state'))['x']==167
    subprocess.run(['grim',str(a.output/f'right-{scale}.png')],env=e,check=True)
    ipc('gaps');time.sleep(.4)
    assert json.loads(ipc('packed'))==[0,167,167,0,3,2],ipc('packed')
    subprocess.run(['grim',str(a.output/f'packed-{scale}.png')],env=e,check=True)
    ipc('music');time.sleep(.5)
    ipc('removeFirst');time.sleep(.4)
    ipc('reopen');time.sleep(.3)
    assert json.loads(ipc('state'))['count']==0
"""+s[s.index('    os.killpg(proc.pid'):]
exec(s.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS notification reorder'),m.__dict__)
if __name__=='__main__':m.main()
