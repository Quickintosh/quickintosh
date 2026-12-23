"""Private-render regressions for text, attachment, reply and Discord avatar cards."""
from pathlib import Path
import os,json,subprocess,time,signal,tempfile
qs=os.environ['QUICKINTOSH_TEST_QS']
source=Path(os.environ['QUICKINTOSH_TEST_SOURCE']);out=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);out.mkdir(parents=True,exist_ok=True)
image=Path(os.environ['QUICKINTOSH_TEST_IMAGE']).resolve().as_uri()
runtime=Path(os.environ['XDG_RUNTIME_DIR']).resolve()
assert not runtime.is_relative_to('/run/user'), 'Private compositor required'
with tempfile.TemporaryDirectory(prefix='qi-notification-layout-') as folder:
 root=Path(folder)
 for item in source.iterdir():
  if item.name!='shell.qml':(root/item.name).symlink_to(item.resolve(),target_is_directory=item.is_dir())
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import "island-shelf"
ShellRoot {
 PanelWindow { id:win;implicitWidth:400;implicitHeight:300;color:'transparent'
  property var fixture:({kind:'notif',title:'faded',subtitle:'oi',initials:'f',time:'now'})
  ActivityData{id:data;kind:'notif';notification:({title:'faded',body:'oi',icon:'discord',image:win.imagePath})}
  property string imagePath:''
  ActivitySurface{id:surface;x:20;y:20;width:320;height:implicitHeight;presentation:'expanded';activity:win.fixture}
  IpcHandler {target:'review'
   function set(value:string):void{win.fixture=JSON.parse(value)}
   function image(value:string):void{win.imagePath=value;win.fixture=data.value}
   function state():string{return JSON.stringify({height:surface.height,rich:surface.richNotification,avatar:surface.activity.avatar || '',image:surface.activity.image || '',corner:surface.children[0].radius})}
   function save(path:string):void{surface.grabToImage(image=>image.saveToFile(path))}
  }
 }
}''')
 env=dict(os.environ);env.update(HOME=folder,XDG_CONFIG_HOME=folder+'/config',XDG_CACHE_HOME=folder+'/cache',XDG_STATE_HOME=folder+'/state',XDG_RUNTIME_DIR=str(runtime),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
 for k in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(k,None)
 log=(out/'layout.log').open('w');app=subprocess.Popen([qs,'-p',folder],env=env,stdout=log,stderr=log,start_new_session=True)
 def call(method,*args):
  r=subprocess.run([qs,'-p',folder,'ipc','call','review',method,*args],env=env,capture_output=True,text=True,timeout=5)
  if r.returncode:raise RuntimeError(r.stdout+r.stderr)
  return r.stdout
 try:
  for _ in range(60):
   if app.poll() is not None:raise RuntimeError((out/'layout.log').read_text())
   try:call('state');break
   except RuntimeError:time.sleep(.1)
  states={}
  for name,event in [('text',dict(kind='notif',title='faded',subtitle='oi',initials='f',time='now')),('attachment',dict(kind='notif',title='faded',subtitle='oi',initials='f',time='now',image=image)),('reply',dict(kind='notif',title='faded',subtitle='A longer message that needs two lines for adaptive text layout',initials='f',time='now',canReply=True))]:
   call('set',json.dumps(event));time.sleep(.3);states[name]=json.loads(call('state'));assert states[name]['corner']==min(32,states[name]['height']/2),states[name]
   if name=='reply':assert states[name]['height']>64
   if name=='attachment':assert states[name]['height']>64
   call('save',str(out/(name+'.png')))
  call('image',image);time.sleep(.4);states['discord-avatar']=json.loads(call('state'));assert states['discord-avatar']['avatar'] and not states['discord-avatar']['rich'];assert states['discord-avatar']['height']==64;call('save',str(out/'discord-avatar.png'));time.sleep(.2)
  (out/'states.json').write_text(json.dumps(states,indent=2));print(json.dumps(states))
 finally:
  os.killpg(app.pid,signal.SIGTERM);app.wait();log.close()
