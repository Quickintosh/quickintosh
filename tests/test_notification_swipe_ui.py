"""Exercise the real IslandBody notification gesture and its done/reply signals."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['environment','source','output']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-notification-swipe-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.rosa.overlays
ShellRoot{
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:460;implicitHeight:420;color:'#17252e'
  property int dismissals:0
  property bool editing:false
  property string sent:''
  QtObject{id:live;property bool hasInlineReply:true;property var actions:[];function sendInlineReply(text){win.sent=text}}
  IslandBody{id:body;x:40;y:140;width:340;height:want;kind:'notif';wide:true;notifSummary:'Gesture fixture';notifBody:'Owned test message';notifLive:live;onNotifDone:win.dismissals++;onNotifReply:on=>win.editing=on}
  TestCase{id:pointer;when:false;name:'NotificationSwipePointer'}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 IpcHandler{target:'notificationSwipeQA'
  function state():string{const card=find(body,'activity-notification'),field=find(body,'activity-reply-input');return JSON.stringify({loaded:!!card,height:body.height,dismissals:win.dismissals,editing:win.editing,replying:card?.replying,text:field?.text,sent:win.sent})}
  function swipe(dx:real,dy:real):void{const card=find(body,'activity-notification');const x=card.width*.55,y=20;pointer.mousePress(card,x,y,Qt.LeftButton);for(let i=1;i<=6;i++)pointer.mouseMove(card,x+dx*i/6,y+dy*i/6,25);pointer.mouseRelease(card,x+dx,y+dy,Qt.LeftButton)}
  function edit():void{const b=find(body,'activity-reply-open');pointer.mouseClick(b,b.width/2,b.height/2,Qt.LeftButton)}
  function input(text:string):void{const field=find(body,'activity-reply-input');field.text=text}
  function send():void{const b=find(body,'activity-reply-send');pointer.mouseClick(b,b.width/2,b.height/2,Qt.LeftButton)}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);qs=env['QUICKINTOSH_TEST_QS']
  with (a.output/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
  try:
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','notificationSwipeQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(check):
    last={}
    for _ in range(80):
     try:
      last=json.loads(ipc('state'))
      if check(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   wait(lambda s:s['loaded'] and s['height']>0);records=[]
   for dx,dy,expected in [(0,-14,0),(90,0,0),(0,90,0),(0,-90,1),(0,-90,2)]:
    ipc('swipe',str(dx),str(dy));time.sleep(.1);state=json.loads(ipc('state'));assert state['dismissals']==expected,state;records.append(state)
   ipc('edit');wait(lambda s:s['editing'] and s['replying']);ipc('input','Keep this draft');ipc('swipe','0','-90');state=json.loads(ipc('state'));assert state['dismissals']==2 and state['text']=='Keep this draft' and state['replying'],state
   subprocess.run(['grim',str(a.output/'reply-protected.png')],env=env,check=True);ipc('send');wait(lambda s:s['sent']=='Keep this draft' and s['dismissals']==3 and not s['editing'])
   log=(a.output/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration']:assert term not in log,log[-4000:]
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print('PASS actual IslandBody swipe: short/horizontal/down ignored, two upward gestures emit done once each, reply draft protected and existing send/done flow retained')
  finally:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
