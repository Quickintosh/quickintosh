"""Private media-ready presentation: cached/cold images, large JPEG, GIF and video."""
from pathlib import Path
import os,subprocess,tempfile,time,json,signal,socket
from PIL import Image
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ.get('DBUS_SESSION_BUS_ADDRESS')=='unix:path=/nonexistent'
source=Path(os.environ['QI_QUICKLOOK_SOURCE']);out=Path(os.environ['QI_QUICKLOOK_OUTPUT']);out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='qi-preview-test-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name!='shell.qml':(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 pic=root/'photo.png';Image.new('RGB',(1280,720),(45,130,180)).save(pic)
 gif=root/'animated.gif';Image.new('RGB',(500,300),(20,180,90)).save(gif,save_all=True,append_images=[Image.new('RGB',(500,300),(80,40,200))],duration=100,loop=0)
 large=root/'large.jpg';Image.new('RGB',(5000,3500),(45,130,180)).save(large)
 clip=root/'clip.mp4';subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=blue:s=640x360:r=30','-t','1','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(clip)],check=True)
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.quicklook
import 'tahoedock'
ShellRoot{
 FloatingWindow{visible:true;title:'Quick Look ordering fixture';color:'#722020';implicitWidth:1800;implicitHeight:1000}
 property var exitFrames:[]
 property var visibilityEvents:[]
 Connections{target:preview;function onVisibleChanged(){visibilityEvents=visibilityEvents.concat([{visible:preview.visible,progress:preview.motionProgress}])}}
 QuickLookModal{}
 QuickLookWindow{id:preview;property double emptySince:0;property int emptyMs:0;property int mediaFrames:0;FrameAnimation{running:preview.visible;onTriggered:{if(!QuickLookState.opened)exitFrames=exitFrames.concat([{visible:preview.visible,progress:preview.motionProgress,stackPreview:stack.previewing,kind:preview.kind}]);const empty=QuickLookState.opened && preview.raster && !preview.readyToPresent && !preview.placeholder;if(!empty){preview.emptySince=0;preview.mediaFrames++}else if(!preview.emptySince)preview.emptySince=Date.now();else preview.emptyMs=Math.max(preview.emptyMs,Date.now()-preview.emptySince)}}}
 Binding{target:QuickLookState;property:'active';value:true}
 Binding{target:QuickLookState;property:'enabled';value:true}
 DockStack{id:stack;opened:true;title:'Downloads';folder:'/tmp';point:Qt.point(1300,1000);files:[]}
 IpcHandler{target:'qa'
 function preview(path:string):void{preview.emptySince=0;preview.emptyMs=0;preview.mediaFrames=0;QuickLookState.show([path],0,'stack')}
 function resetMotion():void{exitFrames=[];visibilityEvents=[]}
 function reduced(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
 function desktop(path:string):void{QuickLookState.show([path],0,'desktop')}
 function close():void{QuickLookState.close()}
 function state():string{return JSON.stringify({kind:preview.kind,progress:preview.motionProgress,presenting:QuickLookState.presenting,desktopReturn:QuickLookState.returnToDesktop,events:visibilityEvents,exits:exitFrames,opened:QuickLookState.opened,stack:stack.opened,previewing:stack.previewing,data:QuickLookState.data,focus:QuickLookState.focusPending,geometry:QuickLookState.geometry,visible:preview.visible,emptyMs:preview.emptyMs,mediaFrames:preview.mediaFrames,readyToPresent:preview.readyToPresent})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache');qs=env['QI_TEST_QS'];log=(out/'shell.log').open('w');profile=None;profileLog=None;command=[qs,'-p',tmp]
 if env.get('QI_RECENT_PROFILE'):
  sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();command+=['--debug',str(port)]
 p=subprocess.Popen(command,env=env,stdout=log,stderr=log,start_new_session=True)
 if env.get('QI_RECENT_PROFILE'):
  profileLog=(out/'qmlprofiler.log').open('w')
  profile=subprocess.Popen(['qmlprofiler','--attach','127.0.0.1','--port',str(port),'--include','javascript,binding,handlingsignal,animations,memory','--record','on','--interactive','--output',str(out/'recent.qtd')],env=env,stdin=subprocess.PIPE,stdout=profileLog,stderr=subprocess.STDOUT,start_new_session=True)
 def call(*a):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',*a],env=env,text=True,stderr=subprocess.DEVNULL,timeout=8)
 try:
  time.sleep(8);results=[]
  for fixture,expected in [(pic,'image'),(pic,'image'),(large,'image'),(gif,'image'),(clip,'video')]:
   start=time.monotonic();call('preview',str(fixture));time.sleep(.4);state=json.loads(call('state'));assert state['stack'] and state['opened'] and state['data']['kind']==expected,state
   deadline=time.monotonic()+8
   while True:
    active=json.loads(subprocess.check_output(['hyprctl','activewindow','-j'],env=env,text=True));state=json.loads(call('state'))
    if active.get('title','').startswith(('Quickintosh Quick Look','Quickintosh Quick Look')) and not state['focus']:break
    assert time.monotonic()<deadline,(active,state);time.sleep(.1)
   layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));levels=[(level,layer['namespace']) for monitor in layers.values() for level,group in monitor['levels'].items() for layer in group];assert ('2','quickintosh:dock-stack') in levels ,levels
   # The window opens at once. Without the picture for longer than a moment, it shows the icon of the file.
   assert state['readyToPresent'] and state['emptyMs']<250,state
   if fixture==pic and not results:
    pointerBinary=os.environ['QI_PRIVATE_POINTER']
    def drag(x,y,dx,dy):
     pointer=subprocess.Popen([pointerBinary],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
     def send(line):
      pointer.stdin.write(line+'\n');pointer.stdin.flush();assert pointer.stdout.readline().strip()=='ok'
     try:
      cursor=json.loads(subprocess.check_output(['hyprctl','cursorpos','-j'],env=env,text=True))
      send(f"at {x} {y}");time.sleep(.12)
      landed=json.loads(subprocess.check_output(['hyprctl','cursorpos','-j'],env=env,text=True));print('POINTER',x,y,cursor,landed,flush=True)
      assert abs(landed['x']-x)<4 and abs(landed['y']-y)<4,(cursor,landed,x,y)
      send('down');time.sleep(.12);send(f'at {x+dx} {y+dy}');time.sleep(.2);send('up');time.sleep(.2)
     finally:
      pointer.stdin.write('quit\n');pointer.stdin.flush();pointer.wait(timeout=3)
    before=active;drag(before['at'][0]+220,before['at'][1]+48,50,30)
    moved=json.loads(subprocess.check_output(['hyprctl','activewindow','-j'],env=env,text=True));assert moved['address']==before['address'] and moved['at']!=before['at'],(before,moved)
    time.sleep(.2);drag(moved['at'][0]+moved['size'][0]-3,moved['at'][1]+moved['size'][1]/2,60,0)
    resized=json.loads(subprocess.check_output(['hyprctl','activewindow','-j'],env=env,text=True));assert resized['size'][0]>moved['size'][0],(moved,resized)
   results.append({'focusAndMediaConfirmedMs':(time.monotonic()-start)*1000,'state':state})
   subprocess.run(['grim','-l','1',str(out/'stack-and-preview.png')],env=env,check=True)
   call('resetMotion');call('close');time.sleep(.05);during=json.loads(call('state'));assert not during['visible'],during
   time.sleep(.45);state=json.loads(call('state'));assert state['stack'] and not state['opened'] and not state['visible'] and not state['presenting'],state
   assert len(state['events'])==1 and state['events'][0]['visible'] is False,state['events']
   stats=json.loads(subprocess.check_output(['hyprctl','quickintosh:quicklook-order'],env=env,text=True));assert stats['draws']>0 and stats['snapshots']>0,stats
   # Reopening during a native exit must present a ready, focused client.
   if fixture==pic:
    call('preview',str(pic));time.sleep(.3);call('close');time.sleep(.06);call('preview',str(pic));time.sleep(.3);reopened=json.loads(call('state'));assert reopened['visible'] and reopened['progress']>.99,reopened;call('close');time.sleep(.4)
  call('reduced','true');call('preview',str(pic));time.sleep(.3);call('close');assert not json.loads(call('state'))['visible'],'Reduced motion did not close immediately'
  call('reduced','false');call('desktop',str(pic));time.sleep(.4);layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));assert any(layer['namespace']=='quickintosh:dock-stack' for monitor in layers.values() for layer in monitor['levels'].get('2',[])),'Downloads not above apps for desktop-origin preview';call('close');desktopExit=json.loads(call('state'));assert not desktopExit['visible'],desktopExit;time.sleep(.5)
  (out/'native-order.json').write_text(json.dumps(stats,indent=2));(out/'result.json').write_text(json.dumps(results,indent=2));print('STACK_PERSISTENCE_AND_FOCUS_OK',flush=True)
 finally:
  if profile:
   profile.stdin.write(b'f\n');profile.stdin.flush();time.sleep(3)
   profile.stdin.write(b'q\n');profile.stdin.flush()
   try:profile.wait(timeout=15)
   except subprocess.TimeoutExpired:profile.terminate();profile.wait(timeout=5)
   profileLog.close()
  os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10);log.close()
 text=(out/'shell.log').read_text()
 assert not any(e in text for e in ['ReferenceError','TypeError','Failed to load configuration','Binding loop']),text[-3000:]
