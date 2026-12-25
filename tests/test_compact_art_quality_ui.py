"""Measure actual rotating artwork decode density and circle stability across Qt scales."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time,signal,math
from PIL import Image,ImageChops


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--after',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);base=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(base['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 for scale in ['1','1.5','2']:
  output=a.output/scale;output.mkdir(exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='qi-review-compact-art-') as tmp:
   root=Path(tmp)
   for item in a.source.iterdir():
    if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
   for relative in ['rosa','rosa/overlays']:
    folder=root/relative;original=folder.resolve();folder.unlink();folder.mkdir()
    for item in original.iterdir():(folder/item.name).symlink_to(item,target_is_directory=item.is_dir())
   pill=root/'rosa/overlays/IslandPill.qml';text=pill.read_text();pill.unlink();pill.write_text(text.replace('    id: pill','    id: pill\n    property alias qaRecord:record\n    property alias qaArt:miniCoverArt',1))
   picture=root/'pattern.png';im=Image.new('RGB',(512,512));im.putdata([(round(110+90*math.sin(x/11)),round(120+85*math.sin(y/15)),round(120+90*math.cos((x+y)/9))) for y in range(512) for x in range(512)]);im.save(picture)
   (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services as Native
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 FloatingWindow{visible:true;title:'Private compact artwork';color:'#12212a';implicitWidth:500;implicitHeight:180
  IslandPill{id:pill;anchors.centerIn:parent;width:240;height:30;miniMedia:true;kind:'media'}
 }
 IpcHandler{target:'compactArtQA'
  function state():string{return JSON.stringify({ready:Native.MprisState.hasPlayer,playing:Media.playing,visible:pill.artItem.visible,width:pill.artItem.width,height:pill.artItem.height,mask:pill.qaRecord.objectName,sourceWidth:pill.qaArt.sourceSize.width,sourceHeight:pill.qaArt.sourceSize.height,status:pill.qaArt.status,recordRotation:pill.qaRecord.rotation,imageRotation:pill.qaArt.rotation})}
  function pose(angle:int,path:string):void{Native.SettingsPreferences.accessibility.reduceMotion=true;if(pill.qaRecord.objectName==='compact-record-mask'){pill.qaRecord.rotation=0;pill.qaArt.rotation=angle}else pill.qaRecord.rotation=angle;Qt.callLater(()=>pill.artItem.grabToImage(result=>result.saveToFile(path)))}
  function animate():void{Native.SettingsPreferences.accessibility.reduceMotion=false}
  function reduced(value:bool):void{Native.SettingsPreferences.accessibility.reduceMotion=value}
  function toggle():void{Native.MprisState.togglePlaying()}
  function frame(path:string):void{pill.artItem.grabToImage(result=>result.saveToFile(path))}
 }
}''')
   e=dict(base);e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_SCALE_FACTOR=scale,QA_MEDIA_ART=picture.as_uri());e.pop('DISPLAY',None)
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();assert e['DBUS_SESSION_BUS_ADDRESS'].startswith('unix:path='+tmp)
   service=subprocess.Popen(['python3',str(Path(__file__).parent/'fixtures/mpris_player.py'),tmp+'/actions'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()
   logfile=output/'qml.log'
   with logfile.open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log,start_new_session=True)
   try:
    def ipc(*values):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','compactArtQA',*values],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
    end=time.monotonic()+25;state={}
    while time.monotonic()<end:
     assert app.poll() is None,logfile.read_text()[-4000:]
     try:
      state=json.loads(ipc('state'))
      if state['ready'] and state['status']==1 and state['visible']:break
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    else:raise AssertionError(state)
    time.sleep(.5);states=[];pictures=[]
    def picture(path):
     # Written after the next frame, however long that takes.
     end=time.monotonic()+5
     while not path.exists() and time.monotonic()<end:time.sleep(.02)
     time.sleep(.1);return Image.open(path)
    for angle in [0,30,45,90,135]:
     path=output/('angle-'+str(angle)+'.png');ipc('pose',str(angle),str(path));image=picture(path);states.append(dict(angle=angle,**json.loads(ipc('state'))));pictures.append(image.convert('RGBA'))
    # Alpha should stay circular while the actual photo pixels rotate.
    alpha=pictures[0].getchannel('A');variation=[sum(ImageChops.difference(alpha,im.getchannel('A')).get_flattened_data())/(alpha.width*alpha.height*255) for im in pictures[1:]]
    ipc('animate');time.sleep(.2)
    motion=[]
    for index in range(12):ipc('frame',str(output/('moving-'+str(index).zfill(2)+'.png')));motion.append(json.loads(ipc('state')));time.sleep(1/60)
    first=picture(output/'moving-00.png').convert('RGB');last=picture(output/'moving-11.png').convert('RGB');motionDifference=sum(ImageChops.difference(first,last).convert('L').get_flattened_data())
    if a.after:
     assert motionDifference>1000,motionDifference
     for mode in ['pause','reduce']:
      ipc('toggle') if mode=='pause' else ipc('reduced','true');time.sleep(.2)
      frames=[]
      for index in range(2):
       path=output/(mode+'-'+str(index)+'.png');ipc('frame',str(path));time.sleep(.2);frames.append(picture(path).convert('RGBA'))
      assert not ImageChops.difference(*frames).getbbox(),mode
      if mode=='pause':ipc('toggle');time.sleep(.15)
    data=dict(motionDifference=motionDifference,scale=scale,states=states,maskAlphaVariation=variation,frameSize=pictures[0].size,motion=motion);(output/'geometry.json').write_text(json.dumps(data,indent=2)+'\n')
    if a.after:
     assert state['mask']=='compact-record-mask',state
     assert state['sourceWidth']>=math.ceil(state['width']*float(scale)*4),state
     assert max(variation)<.01,data
     assert all(abs(row['recordRotation'])<.001 for row in motion),motion
     # RotationAnimator updates the render node, not the QML rotation value.
     # Pixel differences above prove the image actually changes while the mask stays fixed.
    for term in ['ReferenceError','TypeError','Binding loop','Failed to load configuration','Failed to link shader','Failed to build graphics pipeline']:assert term not in logfile.read_text(),logfile.read_text()[-4000:]
    print('PASS compact artwork capture scale',scale,'decode',state['sourceWidth'],'mask variation',max(variation),flush=True)
   finally:
    if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=5)
    for process in [service,bus]:
     if process.poll() is None:process.terminate();process.wait(timeout=5)
    service.stdout.close();bus.stdout.close()
if __name__=='__main__':main()
