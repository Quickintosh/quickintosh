"""Real profile crops: alpha coverage, fractional DPI, fallback and source changes."""
from pathlib import Path
import argparse,json,math,os,subprocess,tempfile,time
from PIL import Image


def coverage(size):
 # Numeric reference for pixel coverage of an ideal circle; no interface artwork.
 radius=size/2;result=[];samples=16
 for y in range(size):
  for x in range(size):
   distance=math.hypot(x+.5-radius,y+.5-radius)
   if distance<radius-1:result.append(255);continue
   if distance>radius+1:result.append(0);continue
   inside=sum((x+(sx+.5)/samples-radius)**2+(y+(sy+.5)/samples-radius)**2<=radius**2 for sy in range(samples) for sx in range(samples))
   result.append(round(255*inside/(samples*samples)))
 return result


def metrics(path):
 with Image.open(path) as image:
  image=image.convert('RGBA');assert image.width==image.height
  channel=image.getchannel('A');alpha=list(channel.get_flattened_data() if hasattr(channel,'get_flattened_data') else channel.getdata());expected=coverage(image.width)
  return dict(size=image.width,softPixels=sum(0<a<255 for a in alpha),alphaMAE=sum(abs(a-b) for a,b in zip(alpha,expected))/len(alpha),areaError=abs(sum(alpha)-sum(expected))/sum(expected),cornersClear=all(image.getpixel(p)[3]==0 for p in [(0,0),(image.width-1,0),(0,image.height-1),(image.width-1,image.height-1)]))


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['source','environment','output']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--phase',choices=['before','after'],default='after');p.add_argument('--photo',type=Path)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);report=[]
 with tempfile.TemporaryDirectory(prefix='qi-i-profile-aa-') as temporary:
  root=Path(temporary);runtime=root/'runtime';runtime.mkdir(mode=0o700);(root/'sway.conf').write_text('output * mode 1400x900\n')
  white=root/'coverage.png';Image.new('RGBA',(512,512),'white').save(white)
  portrait=a.photo if a.photo and a.photo.is_file() else white
  (root/'.face').symlink_to(portrait)
  lock=(a.source/'ui/lockscreen/LockSurface.qml').read_text();start=lock.rfind('            Item {',0,lock.index('                id: avatarWrap'));level=0;stop=start
  for stop in range(start,len(lock)):
   if lock[stop]=='{':level+=1
   elif lock[stop]=='}':
    level-=1
    if level==0:break
  lockAvatar=lock[start:stop+1]
  e=dict(os.environ,**json.loads(a.environment.read_text()))
  e.update(HOME=temporary,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=temporary+'/config',XDG_CACHE_HOME=temporary+'/cache',XDG_STATE_HOME=temporary+'/state',XDG_DATA_HOME=temporary+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORMTHEME='',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_LIBINPUT_NO_DEVICES='1')
  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK']:e.pop(key,None)
  with (a.output/'compositor.log').open('w') as log:sw=subprocess.Popen(['/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/sway','-c',str(root/'sway.conf')],env=e,stdout=log,stderr=log)
  try:
   for _ in range(100):
    sockets=[s for s in runtime.glob('wayland-*') if s.is_socket()]
    if sockets:break
    assert sw.poll() is None;time.sleep(.1)
   assert sockets;e['WAYLAND_DISPLAY']=sockets[0].name
   for scale in [1,1.25,1.5,1.75,2]:
    app=root/('app-'+str(scale));app.mkdir()
    for item in a.source.iterdir():
     if item.name!='shell.qml':(app/item.name).symlink_to(item)
    (app/'ReviewSettings.qml').write_bytes((a.source/'settings.qml').read_bytes())
    directory=app/'qmldir';original=directory.read_text();directory.unlink();directory.write_text(original+'\nReviewSettings ReviewSettings.qml\n')
    folder=a.output/str(scale);folder.mkdir(exist_ok=True)
    qml='''import QtQuick
import Quickshell
import Quickshell.Io
import qs.components
import qs.services
import qs.settingsapp
import qs.rosa.overlays as Voice
import qs.ui.topbar.notch.dashboard as Dashboard
import "island-shelf" as Shelf
ShellRoot {
 property var settingsObject:null
 Component{id:settingsComponent;ReviewSettings{}}
 PanelWindow { id:win;anchors{top:true;left:true}implicitWidth:1000;implicitHeight:520;color:'#27282b'
  Row { id:gallery;x:20.25;y:20.25;spacing:24
   Repeater {id:portraits;model:[36,38,40,72,88]
    ProfileAvatar {required property int modelData;width:modelData;height:modelData;source:@WHITE@}
   }
   Voice.VoiceAvatar{id:voice;width:40;height:40;image:@WHITE@}
   CFClippingRect{id:clipped;width:40;height:40;radius:20;rasterScale:2;Image{anchors.fill:parent;source:@WHITE@;smooth:true;mipmap:true}}
  }
  Dashboard.ProfilePhotoModule{id:dashboard;x:280;y:140;width:100;height:100}
  Shelf.ActivityNotification{id:notification;x:16;y:260;width:360;activity:({kind:'notif',title:'Mensagem de teste',subtitle:'Prévia local',avatar:@PHOTO@,appName:'Fixture'})}
  Shelf.ActivitySurface{id:compact;x:16;y:350;activity:({kind:'notif',title:'Mensagem',avatar:@PHOTO@,appName:'Fixture'})}
  Item{id:root;x:450;y:160;width:110;height:120;property real layoutScale:1;property bool reduceMotion:true;property QtObject context:QtObject{property url avatarUrl:@PHOTO@}
   @LOCK_AVATAR@
  }
  Rectangle {x:16;y:140;width:230;height:66;radius:9;color:'#344147'
   ProfileAvatar{id:photo;x:10;y:14;width:38;height:38;source:@PHOTO@}
   Text{x:60;y:17;text:'Conta local';color:'white';font.pixelSize:14}
  }
 }
 function ready(item){if(item.source!==undefined && item.status!==undefined && item.status!==Image.Ready)return false;for(const child of item.children || [])if(!ready(child))return false;return true}
 IpcHandler{target:'portraitQA'
  function state():string{return JSON.stringify({ready:ready(gallery),dpr:win.screen.devicePixelRatio,photoReady:ready(photo),photoStatus:photo.status ?? -1})}
  function capture(path:string):void{const factor=@SCALE@;for(let i=0;i<portraits.count;i++){const item=portraits.itemAt(i);item.grabToImage(r=>r.saveToFile(path+'/profile-'+item.width+'.png'),Qt.size(Math.round(item.width*factor),Math.round(item.height*factor)))}voice.grabToImage(r=>r.saveToFile(path+'/voice.png'),Qt.size(Math.round(40*factor),Math.round(40*factor)));clipped.grabToImage(r=>r.saveToFile(path+'/clip.png'),Qt.size(Math.round(40*factor),Math.round(40*factor)))}
  function missing():void{photo.source='file:///nonexistent-profile.png'}
  function restore():void{photo.source=@PHOTO@}
  function photoCapture(path:string):void{photo.grabToImage(r=>r.saveToFile(path))}
  function settings():void{SettingsPreferences.profile.avatar=@PHOTO@;SettingsPreferences.profile.displayName='Perfil de teste';settingsObject=settingsComponent.createObject(null);win.visible=false}
  function settingsState():string{return JSON.stringify({visible:settingsObject?.visible,route:settingsObject?.route})}
 }
}'''.replace('@WHITE@',json.dumps(white.as_uri())).replace('@PHOTO@',json.dumps(portrait.as_uri())).replace('@SCALE@',str(scale)).replace('@LOCK_AVATAR@',lockAvatar)
    if a.phase=='after':qml=qml.replace("CFClippingRect{id:clipped;width:40;height:40;radius:20;rasterScale:2;Image{anchors.fill:parent;source:"+json.dumps(white.as_uri())+";smooth:true;mipmap:true}}","CircularPortrait{id:clipped;width:40;height:40;source:"+json.dumps(white.as_uri())+"}")
    (app/'shell.qml').write_text(qml);e['QT_SCALE_FACTOR']=str(scale);qs=e['QUICKINTOSH_TEST_QS'];proc=None;logpath=folder/'qml.log'
    try:
     with logpath.open('w') as log:proc=subprocess.Popen([qs,'-p',str(app)],env=e,stdout=log,stderr=log)
     def ipc(*args):return subprocess.check_output([qs,'-p',str(app),'ipc','call','portraitQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
     end=time.monotonic()+15
     while time.monotonic()<end:
      assert proc.poll() is None,logpath.read_text()[-4000:]
      try:
       if json.loads(ipc('state'))['ready']:break
      except (ValueError,subprocess.SubprocessError):pass
      time.sleep(.1)
     else:raise AssertionError(logpath.read_text()[-4000:])
     ipc('capture',str(folder));subprocess.run(['grim',str(folder/'appearance.png')],env=e,check=True)
     for _ in range(60):
      if len(list(folder.glob('profile-*.png')))==5 and (folder/'voice.png').exists():break
      time.sleep(.1)
     rows={name:metrics(folder/(name+'.png')) for name in ['profile-36','profile-38','profile-40','profile-72','profile-88','voice','clip']}
     if a.phase=='after':
      for name,m in rows.items():
       assert m['cornersClear'],(scale,name,m)
       assert m['softPixels']>=m['size'],(scale,name,'hard edge',m)
       assert m['areaError']<.025,(scale,name,'circle shrunk or clipped',m)
       assert m['alphaMAE']<5,(scale,name,'coverage differs from a circle',m)
     ipc('missing');time.sleep(.15)
     missing=folder/'missing.png';ipc('photoCapture',str(missing));time.sleep(.15)
     with Image.open(missing) as missingImage:assert not missingImage.getchannel('A').getbbox(),'A missing photo must stay transparent'
     ipc('restore')
     for _ in range(60):
      if json.loads(ipc('state'))['photoReady']:break
      time.sleep(.05)
     else:raise AssertionError('Profile photo did not recover after source change')
     text=logpath.read_text()
     for term in ['ReferenceError:','TypeError:','Binding loop','Cannot assign','Failed to load configuration']:assert term not in text,text[-4000:]
     if scale==1:
      ipc('settings')
      for _ in range(80):
       if json.loads(ipc('settingsState')).get('visible'):break
       time.sleep(.05)
      else:raise AssertionError('Real Settings window failed to load')
      time.sleep(.5);subprocess.run(['grim',str(folder/'settings.png')],env=e,check=True)
      text=logpath.read_text()
      for term in ['ReferenceError:','TypeError:','Binding loop','Cannot assign','Failed to load configuration']:assert term not in text,text[-4000:]
     report.append(dict(scale=scale,items=rows))
    finally:
     if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
  finally:
   if sw.poll() is None:sw.terminate();sw.wait(timeout=5)
 (a.output/'result.json').write_text(json.dumps(report,indent=2));print('PASS',a.phase,'five avatar sizes, five DPI scales, profile/voice/clip masks and missing-image recovery')

if __name__=='__main__':main()
