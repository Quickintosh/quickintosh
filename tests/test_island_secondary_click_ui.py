"""Actual compact island owner: secondary click across call/main/satellite and drift."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time,select


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--probe',action='store_true')
 p.add_argument('--window-overlay',type=Path)
 p.add_argument('--native-pointer',type=Path)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-secondary-click-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  for relative in ['rosa','rosa/overlays','rosa/services']:
   directory=root/relative;original=directory.resolve();directory.unlink();directory.mkdir()
   for item in original.iterdir():(directory/item.name).symlink_to(item)
  def edit(relative,change):
   p=root/relative;s=p.read_text();p.unlink();p.write_text(change(s))
  edit('rosa/overlays/Island.qml',lambda s:s.replace('    id: root','    id: root\n    property var qaWindow:null',1).replace('        IslandWindow {','        IslandWindow {\n            Component.onCompleted:root.qaWindow=this',1))
  edit('rosa/services/VoiceCalls.qml',lambda s:s.replace('running: root.enabled && root.restartReady','running:false'))
  edit('rosa/overlays/IslandWindow.qml',lambda s:(a.window_overlay.read_text() if a.window_overlay else s).replace('    id: win', '''    id: win
    property var qaDashboard:null
    property var qaRequests:[]
    function qaArea(){for(const child of stage.children)if(child.objectName==='island-secondary-click')return ({enabled:child.enabled,visible:child.visible,width:child.width,height:child.height,pressed:child.pressed});return null}
    function qaPoint(part){const item=part==='head' ? task:surface;return item.mapToItem(win.contentItem,part==='avatar' ? 12:part==='phone' ? item.width-12:item.width/2,item.height/2)}
    readonly property var qaState:({notices:hub.notices.notifTotal,secondary:qaArea(),requests:qaRequests,kind:hub.kind,left:hub.leftKind,requested:dashboardRequested,cover:dashboardCover,wide:wide,opened:opened,visible:visible,presented:presentationWanted,morph:morph.value,hover: pointerIn,head:task.visible && task.opacity>.5,stageWidth:stage.width,surfaceWidth:surface.width,surfaceHeight:surface.height})
''',1).replace('    onDashboardRequestedChanged:{','    onDashboardRequestedChanged:{win.qaRequests=win.qaRequests.concat([dashboardRequested]);',1).replace('        IslandDashboard {','        IslandDashboard {\n            Component.onCompleted:win.qaDashboard=this',1))
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.rosa.overlays
import qs.rosa.services
import qs.services as Native
ShellRoot{
 Island{id:hub;demos.demoKind:'clock'}
 TestCase{id:pointer;parent:hub.qaWindow ? hub.qaWindow.contentItem:null;when:false;name:'SecondaryClick'}
 Component.onCompleted:{IslandConfig.setStyle('autoWide',false);IslandConfig.setStyle('interactionPreset','custom');IslandConfig.setStyle('shelfOpenOnHover',false);IslandConfig.setStyle('dashboardEnabled',true);IslandConfig.setStyle('voiceJoin',false);IslandConfig.setStyle('hideFull',false)}
 IpcHandler{target:'secondaryClickQA'
  function state():string{return JSON.stringify(hub.qaWindow?.qaState || {})}
  function prepare(kind:string):void{
   hub.qaWindow.dashboardRequested=false;hub.qaWindow.collapseActivity();hub.voicePeek=false;hub.demos.demoWide=false;hub.demos.demoKind='clock';VoiceCalls.enabled=false
   if(kind==='voice' || kind==='side'){
    IslandConfig.setStyle('voiceLayout',kind==='side' ? 'minimized':'focus');IslandConfig.setStyle('voiceStable',true)
    VoiceCalls.enabled=true;VoiceCalls.clients={stable:{active:true,state:'active',client:'stable',channel:'Private call fixture',channelId:'qa',session:'qa',participants:[{id:'qa',name:'Fixture',avatar:'',speaking:true,self:false}],controls:false}}
    hub.demos.demoKind=''
   }else if(kind==='media' || kind==='timer')hub.demos.demoKind=kind
  }
  function nativePoint(part:string):string{const win=hub.qaWindow;if(part==='dashboard'){const panel=win.qaDashboard;return JSON.stringify({x:(win.screen.width-panel.width)/2+panel.width/2,y:panel.margins.top+20})}const q=win.qaPoint(part);return JSON.stringify({x:q.x,y:q.y+(win.atTop ? 0:win.screen.height-win.height)})}
  function notice():void{IslandConfig.setStyle('autoWide',false);hub.pinned=false;hub.demos.demoWide=false;hub.voicePeek=false;hub.mediaBig=false;hub.qaWindow.dashboardRequested=false;hub.qaWindow.collapseActivity();VoiceCalls.enabled=false;hub.demos.demoKind='';hub.notices.dropNotif();hub.hold('secondary-qa',true);hub.notices.pushNotif({summary:'Private scroll fixture',body:'Secondary pointer regression',app:'Fixture',image:'',icon:'',critical:false});hub.flash('notif','',hub.notices.notifSummary,-1,true);hub.pinned=false;hub.demos.demoWide=false;hub.voicePeek=false;hub.qaWindow.forced=false;hub.qaWindow.hushed=false}
  function close():void{hub.qaWindow.dashboardRequested=false;hub.qaWindow.collapseActivity()}
  function right(part:string,dx:real,dy:real):void{const item=hub.qaWindow.contentItem,q=hub.qaWindow.qaPoint(part);pointer.mousePress(item,q.x,q.y,Qt.RightButton);pointer.mouseMove(item,q.x+dx,q.y+dy,40);pointer.mouseRelease(item,q.x+dx,q.y+dy,Qt.RightButton)}
  function press(part:string):void{const q=hub.qaWindow.qaPoint(part);pointer.mousePress(hub.qaWindow.contentItem,q.x,q.y,Qt.RightButton)}
  function release(part:string):void{const q=hub.qaWindow.qaPoint(part);pointer.mouseRelease(hub.qaWindow.contentItem,q.x,q.y,Qt.RightButton)}
  function drift():void{const item=hub.qaWindow.contentItem,q=hub.qaWindow.qaPoint('center');pointer.mousePress(item,q.x,q.y,Qt.LeftButton);pointer.mouseMove(item,q.x+18,q.y,10,Qt.LeftButton);pointer.mouseRelease(item,q.x+18,q.y,Qt.LeftButton)}
  function staleCover():void{hub.qaWindow.dashboardCover=true}
  function left():void{const q=hub.qaWindow.qaPoint('center');pointer.mouseClick(hub.qaWindow.contentItem,q.x,q.y,Qt.LeftButton)}
  function closeByRight():void{const panel=hub.qaWindow.qaDashboard;pointer.mouseClick(panel.contentItem,panel.width/2,20,Qt.RightButton)}
  function hoverMode(value:bool):void{IslandConfig.setStyle('interactionPreset',value ? 'droppy':'custom')}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);qs=env['QUICKINTOSH_TEST_QS'];app=None;records=[]
  try:
   with (a.output/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','secondaryClickQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate,timeout=12):
    end=time.monotonic()+timeout;state={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-5000:]
     try:
      state=json.loads(ipc('state'))
      if predicate(state):return state
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.04)
    raise AssertionError(state)
   wait(lambda s:s.get('visible') and s.get('presented'),30)
   for kind,part,dx,dy in [('voice','center',0,0),('voice','avatar',0,0),('voice','phone',0,0),('voice','center',16,0),('voice','center',-16,0),('clock','center',16,0),('media','center',16,0),('timer','center',16,0),('side','head',0,0)]:
    ipc('prepare',kind);wait(lambda s:not s['cover'] and not s['wide'] and s['morph']<.02 and (s['head'] if part=='head' else True));time.sleep(.2)
    ipc('right',part,str(dx),str(dy));time.sleep(.25);state=json.loads(ipc('state'));records.append(dict(kind=kind,part=part,dx=dx,opened=state['requested'],state=state))
    if not a.probe:assert state['requested'],records[-1]
    ipc('close');wait(lambda s:not s['cover'])
   if not a.probe:
    ipc('prepare','voice');wait(lambda s:not s['cover'] and not s['wide']);ipc('press','center');wait(lambda s:s['requested']);ipc('release','center');time.sleep(.2);assert json.loads(ipc('state'))['requested'],'Release toggled the same gesture twice'
    ipc('closeByRight');wait(lambda s:not s['requested'] and not s['cover'])
    ipc('left');wait(lambda s:s['wide']);ipc('close');wait(lambda s:not s['wide'] and not s['cover'])
    ipc('drift');wait(lambda s:s['wide'] and s['opened']);ipc('close');wait(lambda s:not s['wide'])
    ipc('staleCover');wait(lambda s:not s['cover'])
    for i in range(6):
     ipc('right','center','12','0');wait(lambda s:s['requested']);ipc('closeByRight');wait(lambda s:not s['cover'])
    ipc('hoverMode','true');ipc('right','center','0','0');wait(lambda s:s['requested']);ipc('closeByRight');wait(lambda s:not s['cover']);time.sleep(.8);assert not json.loads(ipc('state'))['requested'],'The closed dashboard reopened after switching interaction preset'
    if a.native_pointer:
     native=subprocess.Popen([str(a.native_pointer)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
     def send(command):
      native.stdin.write(command+'\n');native.stdin.flush();ready=select.select([native.stdout],[],[],5)[0];assert ready,('Native pointer did not acknowledge',command);assert native.stdout.readline().strip()=='ok'
     try:
      for kind,part,dx in [('voice','center',0),('voice','avatar',0),('voice','phone',0),('voice','center',16),('side','head',0)]:
       ipc('prepare',kind);wait(lambda s:not s['cover'] and not s['wide'] and s['morph']<.02 and (s['head'] if part=='head' else True));time.sleep(.2)
       point=json.loads(ipc('nativePoint',part));send(f"at {point['x']} {point['y']}");send('rightdown');wait(lambda s:s['requested']);send(f'move {dx} 0');send('rightup');time.sleep(.15)
       state=json.loads(ipc('state'));assert state['requested'],('Native release toggled twice',state)
       records.append(dict(kind=kind,part=part,dx=dx,native=True,opened=True,state=state))
       point=json.loads(ipc('nativePoint','dashboard'));send(f"at {point['x']} {point['y']}");send('rightdown');send('rightup');wait(lambda s:not s['requested'] and not s['cover'])
      ipc('notice');wait(lambda s:s['kind']=='notif' and s['notices']==1 and not s['wide']);time.sleep(.2)
      point=json.loads(ipc('nativePoint','center'));send(f"at {point['x']} {point['y']}");send('wheel 0 -20');wait(lambda s:s['notices']==0)
     finally:
      native.stdin.write('quit\n');native.stdin.flush();native.wait(timeout=5)
    subprocess.run(['grim',str(a.output/'compact-voice-final.png')],env=env,check=True,timeout=10)
   log=(a.output/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in log,log[-5000:]
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print(json.dumps(dict(probe=a.probe,passed=sum(r['opened'] for r in records),total=len(records))))
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
