"""Actual compact island owner: short upward drag, mouse wheel and touchpad."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for name in ['environment','source','output','qt-input']:parser.add_argument('--'+name,type=Path,required=True)
 a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-');env['QML_IMPORT_PATH']=str(a.qt_input)+':'+env.get('QML_IMPORT_PATH','')
 with tempfile.TemporaryDirectory(prefix='qi-compact-notice-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  for name in ['rosa','rosa/overlays']:
   p=root/name;original=p.resolve();p.unlink();p.mkdir()
   for item in original.iterdir():(p/item.name).symlink_to(item)
  p=root/'rosa/overlays/Island.qml';s=p.read_text();p.unlink();p.write_text(s.replace('    id: root','    id: root\n    property var qaWindow:null',1).replace('        IslandWindow {','        IslandWindow {\n            Component.onCompleted:root.qaWindow=this',1))
  p=root/'rosa/overlays/IslandWindow.qml';s=p.read_text();p.unlink();s=s.replace('    id: win','    id: win\n    property var qaWheelEvents:[]',1);s=s.replace('onWheel: (ev) => {','onWheel: (ev) => {\n                    win.qaWheelEvents=win.qaWheelEvents.concat([{phase:ev.phase,pixel:ev.pixelDelta.y,angle:ev.angleDelta.y,kind:win.hub.kind,wide:win.wide}])',1);p.write_text(s)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.rosa.services
import qs.rosa.overlays
import QuickintoshTestInput 1.0
ShellRoot{
 Island{id:hub}
 TestCase{id:pointer;parent:hub.qaWindow ? hub.qaWindow.contentItem:null;when:false;name:'CompactNotificationPointer'}
 WheelInput{id:wheel}
 Component.onCompleted:{IslandConfig.setStyle('enabled',true);IslandConfig.setStyle('autoWide',false)}
 function find(item){if(!item)return null;if(item.objectName==='activity-compact')return item;for(const child of item.children || []){const hit=find(child);if(hit)return hit}return null}
 IpcHandler{target:'compactNoticeQA'
  function state():string{const win=hub.qaWindow,item=find(win?.contentItem),point=item ? item.mapToItem(null,item.width/2,item.height/2):Qt.point(0,0);return JSON.stringify({count:hub.notices.notifTotal,kind:hub.kind,flash:hub.flashKind,autoWide:IslandConfig.s('autoWide'),pinned:hub.pinned,forced:win?.forced,demoWide:hub.demos.demoWide,voicePeek:hub.voicePeek,big:win?.big,replying:win?.replying,wide:win?.wide,wheelUsed:win?.notificationWheelUsed,wheelEvents:win?.qaWheelEvents,visible:win?.visible,item:!!item,centerY:point.y,width:item?.width,height:item?.height})}
  function setup(count:int):void{IslandConfig.setStyle('autoWide',false);hub.pinned=false;hub.demos.demoWide=false;hub.voicePeek=false;hub.mediaBig=false;hub.dismiss();hub.notices.dropNotif();hub.hold('qa',true);for(let i=0;i<count;i++)hub.notices.pushNotif({summary:'Owned '+i,body:'Private gesture fixture',app:'Fixture',image:'',icon:'',critical:false});hub.flash('notif','',hub.notices.notifSummary,-1,true);hub.qaWindow.forced=false;hub.qaWindow.hushed=false;hub.qaWindow.dashboardRequested=false}
  function drag(dx:real,dy:real):void{const item=find(hub.qaWindow.contentItem),x=item.width/2,y=item.height/2;pointer.mousePress(item,x,y,Qt.LeftButton);for(let i=1;i<=6;i++)pointer.mouseMove(item,x+dx*i/6,y+dy*i/6,25);pointer.mouseRelease(item,x+dx,y+dy,Qt.LeftButton)}
  function smoothGesture():bool{const item=find(hub.qaWindow.contentItem);return wheel.sendGesture(item,item.width/2,item.height/2,24,4,160)}
  function scroll(delta:int,pad:bool):bool{const item=find(hub.qaWindow.contentItem);return wheel.send(item,item.width/2,item.height/2,delta,false,pad)}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);qs=env['QUICKINTOSH_TEST_QS']
  with (a.output/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
  try:
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','compactNoticeQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=6)
   def wait(check):
    last={}
    for _ in range(100):
     try:
      last=json.loads(ipc('state'))
      if check(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   wait(lambda s:s['item']);ipc('setup','2');state=wait(lambda s:s['count']==2 and s['kind']=='notif' and not s['wide'] and s['height']>=20 and s['centerY']>=12);time.sleep(.5);assert state['centerY']>=12,state
   records=[]
   for dx,dy,expected in [(0,-3,2),(30,0,2),(0,12,2),(0,-12,1)]:
    # A drag too short to dismiss counts as a click and opens the notice, so start each one afresh.
    ipc('setup','2');wait(lambda s:s['count']==2 and s['kind']=='notif' and not s['wide'] and not s['forced']);time.sleep(.5)
    ipc('drag',str(dx),str(dy));time.sleep(.3);state=wait(lambda s:s['count']==expected);records.append(state)
   time.sleep(.4);after=json.loads(ipc('state'))
   ipc('setup','1');wait(lambda s:s['count']==1 and not s['wide'] and not s['forced']);time.sleep(.5)
   ipc('drag','0','-12');state=wait(lambda s:s['count']==0 and s['flash']!='notif');records.append(state)
   ipc('setup','3');wait(lambda s:s['count']==3 and not s['wide']);time.sleep(.45)
   assert ipc('scroll','120','false').strip()=='true';state=wait(lambda s:s['count']==2);records.append(state)
   ipc('scroll','120','false');assert json.loads(ipc('state'))['count']==2
   time.sleep(.4);assert ipc('scroll','48','true').strip()=='true';state=wait(lambda s:s['count']==1);records.append(state)
   ipc('scroll','48','true');assert json.loads(ipc('state'))['count']==1
   time.sleep(.4);ipc('scroll','-48','true');assert json.loads(ipc('state'))['count']==1
   subprocess.run(['grim',str(a.output/'compact-notification.png')],env=env,check=True)
   ipc('scroll','48','true');state=wait(lambda s:s['count']==0 and s['flash']!='notif');records.append(state)
   ipc('setup','3');wait(lambda s:s['count']==3 and not s['wide']);time.sleep(1);assert ipc('smoothGesture').strip()=='true';state=wait(lambda s:s['count']==2);records.append(state)
   assert ipc('smoothGesture').strip()=='true';state=wait(lambda s:s['count']==1);records.append(state)
   log=(a.output/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration']:assert term not in log,log[-4000:]
   # Checked last so that the rest is still reported.
   assert not after['wide'] and not after['forced'],('The swipe that dismissed one notice also opened the next',after)
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print('PASS real compact owner: screen-feasible 12px upward drag, other directions ignored, actual Mouse/TouchPad QWheelEvents, 480ms smooth gesture gating, debounce and final notification removal')
  finally:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
