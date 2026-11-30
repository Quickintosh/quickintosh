"""Private compositor check: persistent stack, immediate media and preview focus."""
from pathlib import Path
import os,subprocess,tempfile,time,json,signal
from PIL import Image
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
source=Path(os.environ['QI_QUICKLOOK_SOURCE']);out=Path(os.environ['QI_QUICKLOOK_OUTPUT']);out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='qi-preview-test-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name!='shell.qml':(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 pic=root/'photo.png';Image.new('RGB',(1280,720),(45,130,180)).save(pic)
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.quicklook
import 'tahoedock'
ShellRoot{
 QuickLookIntegration{enabled:true}
 DockStack{id:stack;opened:true;title:'Downloads';folder:'/tmp';point:Qt.point(1300,1000);files:[]}
 IpcHandler{target:'qa'
 function preview(path:string):void{QuickLookState.show([path],0,'stack')}
 function close():void{QuickLookState.close()}
 function state():string{return JSON.stringify({opened:QuickLookState.opened,stack:stack.opened,previewing:stack.previewing,data:QuickLookState.data,focus:QuickLookState.focusPending,geometry:QuickLookState.geometry})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache');qs=env['QI_TEST_QS'];log=(out/'shell.log').open('w');p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
 def call(*a):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',*a],env=env,text=True,stderr=subprocess.DEVNULL,timeout=8)
 try:
  time.sleep(8);results=[]
  for _ in range(3):
   start=time.monotonic();call('preview',str(pic));time.sleep(.4);state=json.loads(call('state'));assert state['stack'] and state['opened'] and state['data']['kind']=='image',state
   deadline=time.monotonic()+8
   while True:
    active=json.loads(subprocess.check_output(['hyprctl','activewindow','-j'],env=env,text=True));state=json.loads(call('state'))
    if active.get('title','').startswith(('Quickintosh Quick Look','Quickintosh Quick Look')) and not state['focus']:break
    assert time.monotonic()<deadline,(active,state);time.sleep(.1)
   results.append({'focusAndMediaConfirmedMs':(time.monotonic()-start)*1000,'state':state})
   subprocess.run(['grim','-l','1',str(out/'stack-and-preview.png')],env=env,check=True)
   call('close');time.sleep(.2);state=json.loads(call('state'));assert state['stack'] and not state['opened'],state
  (out/'result.json').write_text(json.dumps(results,indent=2));print('STACK_PERSISTENCE_AND_FOCUS_OK',flush=True)
 finally:
  os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10);log.close()
 text=(out/'shell.log').read_text()
 assert not any(e in text for e in ['ReferenceError','TypeError','Failed to load configuration','Binding loop']),text[-3000:]
