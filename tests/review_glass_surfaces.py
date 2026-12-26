"""Capture production glass materials on a private OpenGL compositor at four DPIs.
Usage: QUICKINTOSH_REVIEW_BUNDLE=/nix/store/... QUICKINTOSH_REVIEW_SWAY=/.../sway
       QUICKINTOSH_REVIEW_OUTPUT=/tmp/... python3 tests/review_glass_surfaces.py
"""
from pathlib import Path
import json,os,re,signal,subprocess,tempfile,time
bundle=Path(os.environ['QUICKINTOSH_REVIEW_BUNDLE']);launcher=(bundle/'runtime/bin/quickintosh').read_text()
source=Path(re.findall(r'exec [^\n]*?/bin/qs -p ([^ ]+)',launcher)[-1]);qs=re.findall(r'exec ([^ ]+/bin/qs) -p',launcher)[-1]
sway=os.environ['QUICKINTOSH_REVIEW_SWAY'];out=Path(os.environ['QUICKINTOSH_REVIEW_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
lock=(source/'ui/lockscreen/LockSurface.qml').read_text();i=lock.index('            id: clockRow');clock=lock[lock.rfind('        Row {',0,i):lock.index('        LockNotifications {',i)]
wallpaper=next((source/'assets/wallpapers').glob('*.jpg')).as_uri()
report=[]
for case in [(s,b) for s in ['1','1.25','1.5','2'] for b in ['image','dark','light']]:
 scale,background_mode=case
 with tempfile.TemporaryDirectory(prefix='qi-glass-review-') as td:
  root=Path(td);runtime=root/'runtime';runtime.mkdir(mode=0o700);app=root/'app';app.mkdir()
  for p in source.iterdir():
   if p.name!='shell.qml':(app/p.name).symlink_to(p,target_is_directory=p.is_dir())
  target=out/('glass-'+scale+'-'+background_mode+'.png')
  qml='''import QtQuick
import QtQuick.Window
import QtQuick.Effects
import Quickshell
import qs.services
import qs.components
import qs.components.glass
import qs.ui.widgets.types as Widgets
import qs.tahoedock as Dock
import qs.ui.lockscreen.mac as LockMac
ShellRoot{FloatingWindow{id:win;visible:true;implicitWidth:1920;implicitHeight:1080;color:'black'
Item{id:root;anchors.fill:parent
 property string timeText:'13:37'
 property real lockRasterScale:2*Math.max(1,win.screen?.devicePixelRatio || 1)
 property bool reduceMotion:true
 Item{id:content;anchors.fill:parent}
 Item{id:background;anchors.fill:parent
  Image{anchors.fill:parent;source:@WALLPAPER@;fillMode:Image.PreserveAspectCrop;visible:@MODE@==='image'}
  Rectangle{anchors.fill:parent;color:@MODE@==='dark' ? '#151515':'#eeeeee';visible:@MODE@!=='image'}
 }
 Item{id:dateLabel;y:root.height*.04;width:root.width;height:20}
 Item{id:macPlayer;property real squash:0}
 LiquidGlassBackdrop{id:lockBackdrop;frozenSource:background;captureWindows:false;showDesktopItems:false;showDesktopWidgets:false;screenSize:Qt.size(root.width,root.height);tint:'transparent';blurRadius:1}
 Component.onCompleted:{Theme.applyToCompositor=false;GlassRegistry.register(win,lockBackdrop)}
 @CLOCK@
 Item{id:widgetPanel;x:root.width*.1;y:root.height*.4;width:root.width*.33;height:root.height*.3
  LiquidGlass{anchors.fill:parent;backdrop:lockBackdrop;cornerRadius:20;supersample:2}
  Widgets.PersonalClock{id:widgetClock;anchors.fill:parent;widgetData:({clockEffect:'glass',clockDate:false,clockAnimate:false})}
 }
 Item{id:password;x:root.width*.57;y:root.height*.42;width:root.width*.23;height:36;scale:1.05
  CFClippingRect{anchors.fill:parent;radius:height/2;rasterScale:2;antialiasing:true
   LockMac.Glass{id:passwordGlass;anchors.fill:parent;src:lockBackdrop.blurSource;frame:background;cornerR:18;thickness:18;tint:.50;protectTextContrast:true}
   Text{anchors.centerIn:parent;text:'Password';color:'white';font.pixelSize:13}
  }
 }
 Item{x:root.width*.53;y:root.height*.55;width:root.width*.35;height:root.height*.25
  LiquidGlass{anchors.fill:parent;backdrop:lockBackdrop;cornerRadius:22;supersample:2}
  Widgets.CreativeText{id:creative;anchors.fill:parent;value:'Glass text';options:({textEffect:'glass',textSize:42,textRotation:7})}
 }
 TahoeGlass{id:panel;x:root.width*.56;y:root.height*.8;width:root.width*.23;height:64;backdrop:lockBackdrop;cornerRadius:24}
 SplitGlass{id:searchGlass;x:root.width*.1;y:root.height*.8;width:root.width*.35;height:70;backdrop:lockBackdrop;bar:Qt.rect(0,10,Math.min(260,width-60),34);barRadius:17;rightEdge:Math.min(260,width-60);bubbleCenterY:27;bubbleRadius:22;progress:.8}
 LiquidGlass{x:root.width-42;y:root.height*.12;width:120;height:80;backdrop:lockBackdrop;cornerRadius:20;supersample:2}
 Dock.DockTooltip{x:root.width*.65;y:root.height*.88;text:'Downloads';position:'bottom'}
 Timer{interval:1500;running:true;onTriggered:{password.x+=9;password.scale=.93}}
 Timer{interval:4000;running:true;onTriggered:{
  if(!panel.active || panel.screenExtent.width<=0 || !searchGlass.glassOn)throw new Error('Panel or search glass did not become ready')
  if(!creative.glassReady)throw new Error('Creative text glass did not become ready')
  if(!widgetClock.glassReady)throw new Error('Widget glass did not become ready')
  const point=passwordGlass.mapToItem(background,0,0)
  if(Math.abs(passwordGlass.fp.x-point.x)>.01 || Math.abs(passwordGlass.fp.y-point.y)>.01)throw new Error('Password backdrop coordinates stale')
  root.grabToImage(result=>{if(!result.saveToFile(@OUTPUT@))throw new Error('Screenshot failed');console.log('REVIEW_SAVED')})
 }}
}}}
'''.replace('@MODE@',json.dumps(background_mode)).replace('@WALLPAPER@',json.dumps(wallpaper)).replace('@CLOCK@',clock).replace('@OUTPUT@',json.dumps(str(target)))
  (app/'shell.qml').write_text(qml);(root/'sway.conf').write_text('output * mode 1920x1080\n')
  env=dict(os.environ,HOME=td,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=td+'/.config',XDG_DATA_HOME=td+'/.local/share',XDG_STATE_HOME=td+'/.state',XDG_CACHE_HOME=td+'/.cache',WLR_BACKENDS='headless',WLR_RENDERER='pixman',WLR_LIBINPUT_NO_DEVICES='1',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QSG_RHI_BACKEND='opengl',LIBGL_ALWAYS_SOFTWARE='1',QSG_INFO='1',QT_SCALE_FACTOR=scale)
  for k in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','SWAYSOCK','QT_QUICK_BACKEND']:env.pop(k,None)
  for key in ['QML_IMPORT_PATH','QT_PLUGIN_PATH','FONTCONFIG_FILE']:
   match=re.search(r'^export '+key+r'="?([^\n"]+)',launcher,re.M)
   if match:env[key]=re.sub(r'\$\{[^}]+\}','',match[1])
  logfile=out/('render-'+scale+'-'+background_mode+'.log');log=logfile.open('w');sw=subprocess.Popen([sway,'-c',td+'/sway.conf'],env=env,stdout=log,stderr=log);proc=None
  try:
   for _ in range(80):
    sockets=[p for p in runtime.glob('wayland-*') if p.is_socket()]
    if sockets:break
    if sw.poll() is not None:raise RuntimeError(logfile.read_text())
    time.sleep(.1)
   env['WAYLAND_DISPLAY']=sockets[0].name;proc=subprocess.Popen([qs,'-p',str(app)],env=env,stdout=log,stderr=log,start_new_session=True)
   for _ in range(250):
    text=logfile.read_text()
    if 'REVIEW_SAVED' in text:break
    if proc.poll() is not None:raise RuntimeError(text[-6000:])
    time.sleep(.1)
   assert 'REVIEW_SAVED' in text,text[-6000:]
   for issue in ['ReferenceError:','TypeError:','Binding loop','Shader baking failed','Failed to build graphics pipeline','Failed to link shader','Cannot assign']:assert issue not in text,text[-6000:]
   assert 'OpenGL RENDERER' in text or 'OpenGL VENDOR' in text,'No OpenGL renderer'
   report.append({'scale':scale,'capture':str(target),'widgetGlassReady':True,'passwordTransformVerified':True,'background':background_mode})
   print('PASS glass materials OpenGL, scale',scale,'background',background_mode,flush=True)
  finally:
   if proc and proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=5)
   sw.terminate();sw.wait(timeout=5);log.close()
(out/'report.json').write_text(json.dumps(report,indent=2))
