"""Record actual selector transitions on an already running PRIVATE compositor."""
from pathlib import Path
import json,os,subprocess,tempfile,time,statistics
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user')
assert not os.environ['WAYLAND_DISPLAY'].startswith('/')
source=Path(os.environ['QI_HEADLESS_SOURCE']);qs=os.environ['QI_TEST_QS'];out=Path(os.environ['QI_HEADLESS_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='qi-selector-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name!='shell.qml':(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.components
import qs.services
ShellRoot{
 id:qa
 property string phase:'closed'
 property var frames:[]
 property double started:0
 property double elapsed:0
 FloatingWindow{visible:true;implicitWidth:420;implicitHeight:300
  TahoeCombo{id:choice;x:80;y:100;width:250;model:['Automatically','Always','Never'];currentIndex:1}
 }
 Connections{target:choice.popup
  function onOpened(){qa.elapsed=Date.now()-qa.started;qa.phase='open'}
  function onClosed(){qa.elapsed=Date.now()-qa.started;qa.phase='closed'}
 }
 FrameAnimation{running:qa.phase==='opening' || qa.phase==='closing';onTriggered:qa.frames=qa.frames.concat([{time:Date.now()-qa.started,opacity:choice.popup.opacity,scale:choice.popup.scale}])}
 IpcHandler{target:'selectorMotion'
  function setReduced(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
  function setOpen(value:bool):void{qa.frames=[];qa.started=Date.now();qa.phase=value ? 'opening':'closing';if(value)choice.popup.open();else choice.popup.close()}
  function state():string{return JSON.stringify({phase:qa.phase,elapsed:qa.elapsed,visible:choice.popup.visible,opacity:choice.popup.opacity,scale:choice.popup.scale,frames:qa.frames})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None)
 with (out/'motion.log').open('w') as log:
  app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
  def call(*args):
   result=subprocess.run([qs,'-p',tmp,'ipc','call','selectorMotion',*args],env=env,capture_output=True,text=True,timeout=5)
   if result.returncode:raise RuntimeError(result.stderr)
   return result.stdout
  def wait(phase):
   until=time.monotonic()+5
   while time.monotonic()<until:
    state=json.loads(call('state'))
    if state['phase']==phase:return state
    time.sleep(.02)
   raise AssertionError(state)
  try:
   for _ in range(70):
    try:call('state');break
    except RuntimeError:
     assert app.poll() is None,(out/'motion.log').read_text();time.sleep(.1)
   results=[]
   for reduced in [False,True]:
    call('setReduced',str(reduced).lower())
    for index in range(5):
     for opened in [True,False]:
      call('setOpen',str(opened).lower());state=wait('open' if opened else 'closed')
      frames=state['frames'];values=[f['opacity'] for f in frames]
      assert all(0<=x<=1 for x in values),state
      assert all((b>=a-.001 if opened else b<=a+.001) for a,b in zip(values,values[1:])),state
      if not opened:assert not state['visible'],state
      gaps=[b['time']-a['time'] for a,b in zip(frames,frames[1:])]
      results.append({'reduced':reduced,'opening':opened,'elapsedMs':state['elapsed'],'frameCount':len(frames),'maximumFrameGapMs':max(gaps,default=0),'frames':frames})
   call('setReduced','false')
   for _ in range(10):
    call('setOpen','true');time.sleep(.04);call('setOpen','false');time.sleep(.04)
   state=wait('closed');assert not state['visible'],state
   (out/'selector-motion.json').write_text(json.dumps({'traces':results,'interruptedCycles':10,'final':state},indent=2))
   print('SELECTOR_MOTION_OK',len(results),'traces; 10 reversals')
  finally:
   app.terminate();app.wait(timeout=8)
