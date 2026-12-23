"""Validate actual IslandBody wiring and before/after notification heights."""
from pathlib import Path
import os,subprocess,tempfile,json,time,signal
out=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);out.mkdir(parents=True,exist_ok=True)
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user'), 'Private compositor required'
qs=os.environ['QUICKINTOSH_TEST_QS']
reports={}
for phase,source in [('before',Path(os.environ['QUICKINTOSH_TEST_BEFORE'])),('after',Path(os.environ['QUICKINTOSH_TEST_SOURCE']))]:
 with tempfile.TemporaryDirectory(prefix='qi-notification-host-') as folder:
  root=Path(folder)
  for p in source.iterdir():
   if p.name!='shell.qml':(root/p.name).symlink_to(p.resolve(),target_is_directory=p.is_dir())
  fixtureQml='''import QtQuick
import Quickshell
import Quickshell.Io
import qs.rosa.overlays
ShellRoot{PanelWindow{id:win;implicitWidth:400;implicitHeight:420;color:'transparent'
 property string photo:''
 property var frames:[]
 FrameAnimation{running:reveal.running;onTriggered:win.frames.push({width:body.width,want:body.want})}
 NumberAnimation{id:reveal;target:host;property:'width';from:118;to:320;duration:280}
 Rectangle{id:host;x:20;y:20;width:320;height:Math.max(88,body.want+24);color:'black';radius:16
  IslandBody{id:body;x:12;y:12;width:@BODY_WIDTH@;height:parent.height-24;kind:'notif';wide:true;notifSummary:'Alex Morgan';notifApp:'WhatsApp';notifBody:'oi';notifImage:win.photo}
 }
 IpcHandler{target:'hostReview';function fixture(image:string,text:string):void{win.photo=image;body.notifBody=text}function animate():void{win.frames=[];reveal.restart()}function state():string{return JSON.stringify({height:host.height,want:body.want,width:body.width,running:reveal.running,frames:win.frames})}function save(path:string):void{host.grabToImage(image=>image.saveToFile(path))}}
}}
'''
  (root/'shell.qml').write_text(fixtureQml.replace('@BODY_WIDTH@','296' if phase=='after' else 'Math.max(1,host.width-24)'))
  env=dict(os.environ);env.update(HOME=folder,XDG_CONFIG_HOME=folder+'/config',XDG_STATE_HOME=folder+'/state',XDG_CACHE_HOME=folder+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
  for k in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(k,None)
  log=(out/(phase+'.log')).open('w');app=subprocess.Popen([qs,'-p',folder],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(method,*args):
   r=subprocess.run([qs,'-p',folder,'ipc','call','hostReview',method,*args],env=env,capture_output=True,text=True,timeout=6)
   if r.returncode:raise RuntimeError(r.stderr)
   return r.stdout
  try:
   for _ in range(70):
    if app.poll() is not None:raise RuntimeError((out/(phase+'.log')).read_text())
    try:
     if json.loads(call('state'))['want']>0:break
    except RuntimeError:pass
    time.sleep(.1)
   rows={}
   fixtures=out.parent/'fixtures'
   for key,image,body in [('whatsapp-avatar',(fixtures/'avatar.png').as_uri(),'oi'),('broken-image',(fixtures/'missing.png').as_uri(),'Message without a loaded image.'),('no-image','','Message without a loaded image.'),('long-text','','This longer notification must grow to accommodate the message rather than reserving space in the wrong places or clipping the text after a fixed short height.')]:
    call('fixture',image,body);time.sleep(.25);rows[key]=json.loads(call('state'));assert rows[key]['want']>0;call('save',str(out/(phase+'-'+key+'.png')));time.sleep(.1)
   if phase=='after':
    installed=(source/'rosa/overlays/IslandWindow.qml').read_text();assert '(["media","notif"].includes(win.wideKind) || win.hub.controllerEvent ? wideSpan.target:parent.width)-24' in installed
    call('fixture','','A short message.');time.sleep(.2);call('animate');time.sleep(.5);motion=json.loads(call('state'));assert len(motion['frames'])>=3 and all(frame['width']==296 and frame['want']==64 for frame in motion['frames']),motion
    rows['expansion-layout-stable']=motion
   reports[phase]=rows
  finally:
   if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait()
   log.close()
assert reports['after']['whatsapp-avatar']['height']==88,reports
assert reports['after']['broken-image']['height']==reports['after']['no-image']['height'],reports
(out/'results.json').write_text(json.dumps(reports,indent=2));print('PASS actual IslandBody pipeline with appName and adaptive height',reports,flush=True)
