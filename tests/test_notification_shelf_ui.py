"""Actual native notification reply/action signals, scrolling and clearing in private Qt/DBus."""
from pathlib import Path
import json,os,subprocess,tempfile,time
import argparse

def main():
 from gi.repository import Gio,GLib
 parser=argparse.ArgumentParser(description='Native notification actions and shelf scrollbar on an isolated session bus')
 for key in ['environment','source','output']:parser.add_argument('--'+key,type=Path,required=True)
 parser.add_argument('--overlay',type=Path)
 a=parser.parse_args();source=a.source;e=dict(os.environ,**json.loads(a.environment.read_text()));out=a.output;out.mkdir(parents=True,exist_ok=True);assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-notice-shelf-') as tmp:
  root=Path(tmp)
  for item in source.iterdir():
   if item.name not in ['shell.qml','island-shelf']:(root/item.name).symlink_to(item)
  (root/'island-shelf').mkdir()
  for item in (source/'island-shelf').iterdir():(root/'island-shelf'/item.name).symlink_to(item)
  if a.overlay:
   p=root/'island-shelf/NotificationShelf.qml';p.unlink();p.write_text(a.overlay.read_text())
  (root/'shell.qml').write_text('''import QtQuick
 import QtTest
 import Quickshell
 import Quickshell.Io
 import Quickshell.Wayland
 import Quickshell.Services.Notifications
 import qs.ui.topbar.statusarea.notifcenter
 import "island-shelf" as Shelf
 ShellRoot{
  NotificationServer{inlineReplySupported:true;bodyMarkupSupported:true;actionsSupported:true;imageSupported:true;onNotification:notification=>NotifService.receive(notification)}
  TestCase{id:pointer;parent:win.contentItem;when:false;name:'NotificationShelfPointer'}
  PanelWindow{id:win;WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive;anchors{top:true;left:true}implicitWidth:580;implicitHeight:440;color:'#17252e'
   Shelf.NotificationShelf{id:shelf;anchors.fill:parent;anchors.margins:20;notices:{const groups=NotifService.appGroupsList.concat(NotifService.systemGroupsList);return groups.reduce((all,g)=>all.concat(g.items),[])}}
  }
  function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
  function button(item,label){if(item.accessibleLabel===label || item.text===label)return item;for(const child of item.children || []){const hit=button(child,label);if(hit)return hit}return null}
  IpcHandler{target:'notificationShelfQA'
   function state():string{const list=find(shelf,'shelf-notification-list'),card=find(list,'shelf-notification-card'),bar=find(list,'shelf-scrollbar'),thumb=find(bar,'shelf-scroll-thumb');return JSON.stringify({count:list.count,y:list.contentY,height:list.height,contentHeight:list.contentHeight,listWidth:list.width,cardWidth:card?.width,barX:bar.x,barWidth:bar.width,thumbWidth:thumb.width,thumbOpacity:thumb.opacity,dnd:NotifService.dndEnabled,plain:shelf.plain('Line one<br />Line two'),empty:list.count===0})}
   function hover(on:bool):void{const bar=find(shelf,'shelf-scrollbar');pointer.mouseMove(on?bar:shelf,on?5:1,on?20:1)}
   function scroll():void{const bar=find(shelf,'shelf-scrollbar');pointer.mousePress(bar,5,15,Qt.LeftButton);pointer.mouseMove(bar,5,bar.height-15,200);pointer.mouseRelease(bar,5,bar.height-15,Qt.LeftButton)}
   function reset():void{find(shelf,'shelf-notification-list').contentY=0}
   function reply(text:string):void{const card=find(shelf,'shelf-notification-card'),field=find(card,'notification-reply');pointer.mouseClick(field,field.width/2,field.height/2,Qt.LeftButton);for(const ch of text)pointer.keyClick(ch);pointer.keyClick(Qt.Key_Return)}
   function action(label:string):void{const card=find(shelf,'shelf-notification-card'),b=button(card,label);pointer.mouseClick(b,b.width/2,b.height/2,Qt.LeftButton)}
   function dnd():void{const b=button(shelf,'Do Not Disturb');pointer.mouseClick(b,b.width/2,b.height/2,Qt.LeftButton)}
   function clear():void{NotifService.dismissAll()}
  }}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache');e.pop('DISPLAY',None)
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();qs=e['QUICKINTOSH_TEST_QS'];app=None
  try:
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=log,stderr=log)
   conn=Gio.DBusConnection.new_for_address_sync(e['DBUS_SESSION_BUS_ADDRESS'],Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','notificationShelfQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(check):
    last={}
    for _ in range(100):
     try:
      last=json.loads(ipc('state'))
      if check(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   wait(lambda s:s['count']==0)
   def notify(index):
    params=GLib.Variant('(susssasa{sv}i)',('Fixture Notifications',0,'','Notice '+str(index),'Line one<br />Line two',['inline-reply','Reply','open','Open'],{'resident':GLib.Variant('b',True),'x-kde-reply-placeholder-text':GLib.Variant('s','Reply')},0))
    return conn.call_sync('org.freedesktop.Notifications','/org/freedesktop/Notifications','org.freedesktop.Notifications','Notify',params,GLib.VariantType.new('(u)'),Gio.DBusCallFlags.NONE,5000,None).unpack()[0]
   signals=[]
   conn.signal_subscribe(None,'org.freedesktop.Notifications',None,'/org/freedesktop/Notifications',None,Gio.DBusSignalFlags.NONE,lambda c,s,p,i,n,params:signals.append((n,params.unpack())))
   ids=[notify(i) for i in range(12)];state=wait(lambda s:s['count']==12);assert state['plain']=='Line one\nLine two',state
   assert state['cardWidth']<=state['barX']-6 and state['contentHeight']>state['height'],state
   ipc('hover','false');wait(lambda s:s['thumbWidth']==4);ipc('hover','true');state=wait(lambda s:s['thumbWidth']==8 and s['thumbOpacity']>0);subprocess.run(['grim',str(out/'populated-hover.png')],env=e,check=True)
   ipc('scroll');state=wait(lambda s:s['y']>100);ipc('reset');wait(lambda s:s['y']==0);ipc('action','Open');time.sleep(.1);ipc('reply','Private test reply');time.sleep(.1);before=json.loads(ipc('state'))['count'];ipc('action','Dismiss');wait(lambda s:s['count']==before-1)
   end=time.monotonic()+3
   while time.monotonic()<end:
    while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
    if any(n=='NotificationReplied' for n,p in signals) and any(n=='ActionInvoked' for n,p in signals):break
    time.sleep(.01)
   assert any(n=='NotificationReplied' and p[1]=='Private test reply' for n,p in signals),signals
   assert any(n=='ActionInvoked' and p[1]=='open' for n,p in signals),signals
   ipc('dnd');wait(lambda s:s['dnd']);ipc('dnd');wait(lambda s:not s['dnd']);ipc('clear');ipc('hover','true');state=wait(lambda s:s['count']==0 and s['thumbOpacity']==0);time.sleep(.3);subprocess.run(['grim',str(out/'empty-hover.png')],env=e,check=True)
   log=(out/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration']:assert term not in log,log[-5000:]
   (out/'result.json').write_text(json.dumps(dict(state=state,signals=signals),indent=2));print('PASS native private notifications: 12 real bus notices, line breaks, 6px scrollbar clearance, 4→8px hover, thumb drag, real reply/action signals, dismiss, DND and empty hover')
  finally:
   for p in [app,bus]:
    if p and p.poll() is None:p.terminate();p.wait(timeout=5)

if __name__=='__main__':main()
