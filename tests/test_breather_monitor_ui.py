"""Compiled break UI/backend with synthetic time and a private Wayland socket."""
from pathlib import Path
import argparse,json,os,signal,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);args=p.parse_args()
 env=json.loads(args.environment.read_text());assert Path(env['XDG_RUNTIME_DIR']).is_relative_to('/tmp');qs=env['QUICKINTOSH_TEST_QS']
 with tempfile.TemporaryDirectory(prefix='qi-break-review-') as tmp:
  root=Path(tmp)
  for entry in args.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  directory=root/'island-shelf';original=directory.resolve();directory.unlink();directory.mkdir()
  for entry in original.iterdir():(directory/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  backend=directory/'backend.py';backend_text=backend.read_text();backend.unlink();backend.write_text(backend_text)
  worker=directory/'breather.py';text=worker.read_text();worker.unlink()
  # Advance only an explicit test clock, never sleep minutes or read user state.
  worker.write_text(text+'''\n_original_handle=Breather.handle
_clock=1800000000
def _review_handle(self,event,preferences,now=None):
 global _clock
 _clock+=event.get('qaAdvance',0)
 return _original_handle(self,event,preferences,_clock)
Breather.handle=_review_handle
''')
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import "island-shelf"
ShellRoot{
 Component.onCompleted:ShelfState.desktop=true
 id:root
 property string requestedDetail:''
 TestCase{id:pointer;when:false;name:'PrivateBreakPointer'}
 PanelWindow{implicitWidth:620;implicitHeight:420;color:'#18202024';BreatherShelf{id:breather;anchors.fill:parent;anchors.margins:22}}
 ActivityData{id:activity;kind:'breather';context:ShelfState.primaryActivity || ({})}
 Connections{target:ShelfState;function onDetailRequested(key){root.requestedDetail=key}}
 IpcHandler{target:'breakQA'
  function state():string{return JSON.stringify({ready:ShelfState.ready,report:ShelfState.breakState,activities:ShelfState.activities,detail:root.requestedDetail,icon:activity.value.icon,resolvedIcon:ActivityIconPolicy.resolve(activity.value,'compact').icon,action:activity.value.action,prefs:ShelfState.utilityPreferences})}
  function enable():void{ShelfState.send({action:'utilityPreferences',values:{breaksEnabled:true,eyesMinutes:5,stretchMinutes:5,waterMinutes:5}})}
  function advance(seconds:int):void{ShelfState.send({action:'breather',qaAdvance:seconds,capturing:ShelfState.breakCapture,locked:IslandBus.locked})}
  function capture(on:bool):void{MediaCaptureState.detected=on ? [{kind:'mic',app:'Private fixture'}]:[]}
  function operation(name:string):void{ShelfState.updateBreaks(name,ShelfState.breakState.pending)}
  function done():void{function named(item){if(item.objectName==='break-done')return item;for(const child of item.children || []){const found=named(child);if(found)return found}return null}const button=named(breather);pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function open():void{activity.action('open')}
 }
}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None)
  logfile=root/'render.log'
  with logfile.open('w') as log:process=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def ipc(*values):return subprocess.check_output([qs,'-p',tmp,'ipc','call','breakQA',*values],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
  def wait(predicate):
   deadline=time.monotonic()+20;last={}
   while time.monotonic()<deadline:
    if process.poll() is not None:raise AssertionError(logfile.read_text()[-4000:])
    try:
     last=json.loads(ipc('state'))
     if predicate(last):return last
    except (ValueError,subprocess.SubprocessError):pass
    time.sleep(.1)
   raise AssertionError(str(last)+'\n'+logfile.read_text()[-4000:])
  try:
   wait(lambda s:s.get('ready'));ipc('enable');wait(lambda s:s.get('prefs',{}).get('breaksEnabled') and not s.get('report',{}).get('blocked',True))
   for _ in range(21):ipc('advance','15')
   state=wait(lambda s:s.get('report',{}).get('pending')=='eyes' and any(a['id']=='break-reminder' for a in s.get('activities',[])))
   assert state['icon']=='coffee' and state['resolvedIcon']=='coffee' and state['action']=='open',state
   ipc('done');time.sleep(.15);assert json.loads(ipc('state'))['report']['counts']['eyes']==0
   ipc('advance','20');wait(lambda s:s.get('report',{}).get('eyeSeconds')==0)
   ipc('done');wait(lambda s:s.get('report',{}).get('counts',{}).get('eyes')==1)
   ipc('capture','true');wait(lambda s:s.get('report',{}).get('blocked') and not s.get('report',{}).get('pending'))
   ipc('capture','false')
   for _ in range(7):ipc('advance','15')
   assert json.loads(ipc('state'))['report']['blocked']
   ipc('advance','15');wait(lambda s:not s.get('report',{}).get('blocked',True))
   ipc('operation','pause');wait(lambda s:s.get('report',{}).get('pausedUntil',0)>0 and s.get('report',{}).get('blocked'))
   ipc('operation','resume');wait(lambda s:s.get('report',{}).get('pausedUntil')==0 and not s.get('report',{}).get('blocked',True))
   ipc('open');wait(lambda s:s.get('detail')=='breather')
   saved=json.loads((root/'.local/state/quickintosh/island-shelf/breaks.json').read_text());assert sum(day['eyes'] for day in saved['history'].values())==1
   assert not any(term in logfile.read_text() for term in ['TypeError:','ReferenceError:','Binding loop detected','Failed to load configuration','Unable to assign [undefined]']),logfile.read_text()[-5000:]
   print('PASS compiled Breather: real worker, countdown/Done click, call defer, pause/resume, persisted daily count, PNG policy and detail action')
  finally:
   if process.poll() is None:os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
if __name__=='__main__':main()
