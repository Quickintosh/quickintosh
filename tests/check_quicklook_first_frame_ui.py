"""Private media-ready presentation: cached/cold images, large JPEG, GIF and video."""
from pathlib import Path
import os,subprocess,tempfile,time,json,signal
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
 QuickLookWindow{id:preview;property int emptyFrames:0;property int mediaFrames:0;FrameAnimation{running:preview.visible;onTriggered:{if(!QuickLookState.opened)exitFrames=exitFrames.concat([{visible:preview.visible,progress:preview.motionProgress,stackPreview:stack.previewing,kind:preview.kind}]);if(preview.raster && !preview.readyToPresent)preview.emptyFrames++;else preview.mediaFrames++}}}
 Binding{target:QuickLookState;property:'active';value:true}
 Binding{target:QuickLookState;property:'enabled';value:true}
 DockStack{id:stack;opened:true;title:'Downloads';folder:'/tmp';point:Qt.point(1300,1000);files:[]}
 IpcHandler{target:'qa'
 function preview(path:string):void{QuickLookState.show([path],0,'stack')}
 function resetMotion():void{exitFrames=[];visibilityEvents=[]}
 function reduced(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
 function desktop(path:string):void{QuickLookState.show([path],0,'desktop')}
 function close():void{QuickLookState.close()}
 function state():string{return JSON.stringify({kind:preview.kind,progress:preview.motionProgress,presenting:QuickLookState.presenting,desktopReturn:QuickLookState.returnToDesktop,events:visibilityEvents,exits:exitFrames,opened:QuickLookState.opened,stack:stack.opened,previewing:stack.previewing,data:QuickLookState.data,focus:QuickLookState.focusPending,geometry:QuickLookState.geometry,visible:preview.visible,emptyFrames:preview.emptyFrames,mediaFrames:preview.mediaFrames,readyToPresent:preview.readyToPresent})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache');qs=env['QI_TEST_QS'];log=(out/'shell.log').open('w');p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
 def call(*a):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',*a],env=env,text=True,stderr=subprocess.DEVNULL,timeout=8)
 try:
  time.sleep(8);results=[]
  for fixture,expected in [(pic,'image'),(pic,'image'),(large,'image'),(gif,'image'),(clip,'video')]:
   start=time.monotonic();call('preview',str(fixture));time.sleep(.4);state=json.loads(call('state'));assert state['stack'] and state['opened'] and state['data']['kind']==expected,state
   deadline=time.monotonic()+8
   while True:
    active=json.loads(subprocess.check_output(['hyprctl','activewindow','-j'],env=env,text=True));state=json.loads(call('state'))
    if active.get('title','').startswith(('Lickintosh Quick Look','Quickintosh Quick Look')) and not state['focus']:break
    assert time.monotonic()<deadline,(active,state);time.sleep(.1)
   layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));levels=[(level,layer['namespace']) for monitor in layers.values() for level,group in monitor['levels'].items() for layer in group];assert ('2','lickintosh:dock-stack') in levels ,levels
   assert state['readyToPresent'] and state['emptyFrames']==0,state
   if fixture==pic:
    before=active;subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.window.move({x=75,y=35,relative=true}));hl.dispatch(hl.dsp.window.resize({x=60,y=40,relative=true}))'],env=env,check=True,capture_output=True);time.sleep(.2)
    moved=json.loads(subprocess.check_output(['hyprctl','activewindow','-j'],env=env,text=True));assert moved['at']!=before['at'] and moved['size']!=before['size'],(before,moved)
   results.append({'focusAndMediaConfirmedMs':(time.monotonic()-start)*1000,'state':state})
   subprocess.run(['grim','-l','1',str(out/'stack-and-preview.png')],env=env,check=True)
   call('resetMotion');call('close');during=json.loads(call('state'));assert during['visible'] and during['previewing'] and during['kind']==expected and during['events']==[],during;time.sleep(.4);state=json.loads(call('state'));assert state['stack'] and not state['opened'] and not state['visible'] and not state['presenting'],state
   assert state['events']==[{'visible':False,'progress':0}],state['events']
   frames=state['exits'];assert frames and all(f['visible'] and f['stackPreview'] and f['kind'] for f in frames),frames
   assert all(b['progress']<=a['progress']+.00001 for a,b in zip(frames,frames[1:])),frames
   # A reopen halfway through departure must retain the same mapped surface.
   if fixture==pic:
    call('preview',str(pic));time.sleep(.3);call('close');time.sleep(.06);call('preview',str(pic));time.sleep(.3);reopened=json.loads(call('state'));assert reopened['visible'] and reopened['progress']>.99,reopened;call('close');time.sleep(.4)
  call('reduced','true');call('preview',str(pic));time.sleep(.3);call('close');assert not json.loads(call('state'))['visible'],'Reduced motion did not close immediately'
  call('reduced','false');call('desktop',str(pic));time.sleep(.4);layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));assert any(layer['namespace']=='lickintosh:dock-stack' for monitor in layers.values() for layer in monitor['levels'].get('2',[])),'Downloads not above apps for desktop-origin preview';call('close');desktopExit=json.loads(call('state'));assert desktopExit['visible'] and not desktopExit['desktopReturn'],desktopExit;time.sleep(.5)
  (out/'result.json').write_text(json.dumps(results,indent=2));print('STACK_PERSISTENCE_AND_FOCUS_OK',flush=True)
 finally:
  os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10);log.close()
 text=(out/'shell.log').read_text()
 assert not any(e in text for e in ['ReferenceError','TypeError','Failed to load configuration','Binding loop']),text[-3000:]
