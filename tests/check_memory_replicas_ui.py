"""Run only in a private compositor. Compare pixels and exercise replica leases."""
from pathlib import Path
import json, os, signal, subprocess, tempfile, time
from PIL import Image, ImageChops

assert os.environ.get('QI_PRIVATE_MEMORY_TEST') == '1', 'Private compositor required'
qs=os.environ['QI_TEST_QS'];baseline=Path(os.environ['QI_MEMORY_BASE']);candidate=Path(os.environ['QI_MEMORY_CANDIDATE']);out=Path(os.environ['QI_MEMORY_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
qml='''import QtQuick
import Quickshell
import Quickshell.Io
import qs.components.glass
import qs.services
ShellRoot{
 id:root
 PanelWindow{
  id:window;implicitWidth:640;implicitHeight:360;color:'#17263a'
  DesktopSnapshot{id:replica;anchors.fill:parent;shown:true;widgetsShown:false}
  LiquidGlassBackdrop{id:backdrop;screenSize:Qt.size(640,360);ready:true;captureWindows:true;showDesktopItems:false;showDesktopWidgets:false}
 }
 IpcHandler{
  target:'memoryTest'
  function fixture():void{
   let rows=[];for(let i=0;i<153;i++)rows.push({path:'/fixture/'+i,name:'Memory item '+i,isDir:true,x:8+(i%8)*85,y:8+Math.floor(i/8)*90,w:80,h:85});DesktopFiles.layout=rows
  }
  function shown(value:bool):void{replica.shown=value;backdrop.ready=value}
  function state():string{
   function count(node){let result=String(node).startsWith('QQuickImage(') ? 1:0;for(const child of node.children || [])result+=count(child);return result}
   return JSON.stringify({images:count(replica),retained:replica.snapshotRetained===undefined ? null:replica.snapshotRetained,capture:backdrop.captureRetained===undefined ? null:backdrop.captureRetained})
  }
  function save(path:string):void{replica.grabToImage(image=>image.saveToFile(path))}
 }
}
'''
report={}
for phase,source in [('baseline',baseline),('candidate',candidate)]:
 with tempfile.TemporaryDirectory(prefix='qi-memory-view-') as tmp:
  target=Path(tmp)
  for child in source.iterdir():
   if child.name!='shell.qml':(target/child.name).symlink_to(child,target_is_directory=child.is_dir())
  (target/'shell.qml').write_text(qml)
  env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
  env.pop('DISPLAY',None)
  log=(out/(phase+'.log')).open('w');app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(method,*args):
   assert app.poll() is None,(out/(phase+'.log')).read_text()
   p=subprocess.run([qs,'-p',tmp,'ipc','call','memoryTest',method,*args],env=env,capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError(p.stdout+p.stderr)
   return p.stdout
  def capture(name):
   path=out/(phase+'-'+name+'.png');call('save',str(path))
   for _ in range(100):
    if path.exists():
     try:
      with Image.open(path) as image:image.load()
      return path
     except OSError:pass
    time.sleep(.05)
   raise RuntimeError('No capture '+str(path))
  try:
   for _ in range(100):
    try:call('state');break
    except RuntimeError:time.sleep(.1)
   call('fixture');time.sleep(1)
   initial=json.loads(call('state'));capture('initial')
   call('shown','false');time.sleep(3)
   hidden=json.loads(call('state'))
   for n in range(6):
    start=time.monotonic();call('shown','true');call('fixture');time.sleep(0)
    capture('reopen-'+str(n));call('shown','false');time.sleep(.1)
   call('shown','true');call('fixture');time.sleep(.3);capture('settled')
   report[phase]={'initial':initial,'hidden':hidden,'settled':json.loads(call('state'))}
   if phase=='candidate':
    assert hidden['images']==initial['images'],hidden
    assert hidden['retained'] is True,hidden
    assert report[phase]['settled']['images']>0
  finally:
   if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=8)
   log.close()
for name in ['initial','settled']+['reopen-'+str(i) for i in range(6)]:
 a=Image.open(out/('baseline-'+name+'.png')).convert('RGBA');b=Image.open(out/('candidate-'+name+'.png')).convert('RGBA')
 # Include RGB even when both pixels have zero alpha.
 assert a.size==b.size
 delta=ImageChops.difference(a.convert('RGB'),b.convert('RGB'));bounds=delta.getbbox()
 assert bounds is None and ImageChops.difference(a.getchannel('A'),b.getchannel('A')).getbbox() is None,(name,bounds)
report['pixelEquivalentCaptures']=8
(out/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
