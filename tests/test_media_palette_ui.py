"""Real MPRIS track changes drive island/player palettes on a private display."""
from pathlib import Path
import argparse,json,os,signal,struct,subprocess,tempfile,time,zlib,math
from PIL import Image

def color_fixture(path,rgb):
 # Solid calibration samples, not shipped UI icons or artwork.
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',32,32,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes(rgb)*32)*32))+chunk(b'IEND',b''))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True);e.pop('DISPLAY',None);qs=e['QUICKINTOSH_TEST_QS']
 with tempfile.TemporaryDirectory(prefix='qi-review-palettes-') as tmp:
  root=Path(tmp)
  for entry in a.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  color_fixture(root/'red.png',(230,36,30));color_fixture(root/'blue.png',(25,75,230))
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QA_MEDIA_ART=(root/'red.png').as_uri(),QA_MEDIA_ART_SECOND=(root/'blue.png').as_uri(),QA_MEDIA_ART_MISSING=(root/'missing.png').as_uri())
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
  service=None;app=None;records=[]
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import QtTest
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
import 'island-shelf'
ShellRoot {
 TestCase{id:pointer;when:false;name:'PalettePointer'}
 FloatingMusic{id:player}
 IslandDashboard{id:dashboard;output:Quickshell.screens[0];visible:false;expanded:visible;entered:visible}
 function find(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 function describe(item){return item ? {found:item.found,source:item.source,color:[item.color.r,item.color.g,item.color.b],surface:[item.surfaceColor.r,item.surfaceColor.g,item.surfaceColor.b,item.surfaceColor.a],opacity:item.opacity}:null}
 IpcHandler{target:'paletteQA'
  function mode(name:string):void{player.content=name==='audio' ? 'outputs':'queue';IslandConfig.setStyle('floatingPlayerSize','player');IslandConfig.setStyle('shelfMaterial','dynamic');ShelfState.playerOpen=name==='floating' || name==='audio';dashboard.visible=name==='island';dashboard.detailWidget='queue';dashboard.selectPage(13)}
  function audioSelect(input:bool):void{const button=find(player.contentItem,input ? 'audio-input-mode':'audio-output-mode');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function audioState():var{const item=find(player.contentItem,'audio-output-mode');if(!item)return null;const point=item.mapToItem(player.contentItem,0,0);return {visible:item.visible,x:point.x,y:point.y,width:item.width,height:item.height,radius:item.radius,aa:item.antialiasing,selected:item.selected,windowWidth:player.width,windowHeight:player.height}}
  function state():string{return JSON.stringify({audio:audioState(),title:MprisState.trackTitle,art:MprisState.artUrl,floating:describe(find(player.contentItem,'floating-art-tint')),island:describe(find(dashboard.contentItem,'queue-art-tint'))})}
 }
}''')
  log=a.output/'qml.log'
  try:
   python='python3'
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),tmp+'/actions.jsonl'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   with log.open('w') as f:app=subprocess.Popen([qs,'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f,start_new_session=True)
   def ipc(*values):return subprocess.check_output([qs,'-p',tmp,'ipc','call','paletteQA',*values],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(test):
    last={};end=time.monotonic()+18
    while time.monotonic()<end:
     assert app.poll() is None,log.read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if test(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+log.read_text()[-4000:])
   wait(lambda s:s['title'])
   for mode in ['floating','island']:
    ipc('mode',mode);time.sleep(.8)
    for suffix,kind in [('test','red'),('second','blue'),('missing','missing'),('empty','empty')]:
     track='/org/mpris/MediaPlayer2/track/'+suffix
     subprocess.run(['gdbus','call','--session','--dest','org.mpris.MediaPlayer2.quickintoshQA','--object-path','/org/mpris/MediaPlayer2','--method','org.mpris.MediaPlayer2.TrackList.GoTo',track],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)
     def changed(s):
      t=s.get(mode)
      if not t or t['opacity']!=0:return False
      if kind=='red':return t['found'] and t['color'][0]>t['color'][2]+.3
      if kind=='blue':return t['found'] and t['color'][2]>t['color'][0]+.3
      # Without a picture of its own the player shows the bundled one, which has no hue to borrow.
      own=[(root/'missing.png').as_uri()] if kind=='missing' else []
      return not t['found'] and (s['art'] in own or s['art'].endswith('/assets/control-gallery/music.png'))
     state=wait(changed);time.sleep(.9);state=json.loads(ipc('state'));assert changed(state),state
     tint=state[mode];assert max(tint['surface'][:3])<=.33,tint
     # Worst-case white underlay remains dark enough for ordinary white text.
     composed=[c*tint['surface'][3]+1-tint['surface'][3] for c in tint['surface'][:3]]
     linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in composed];contrast=1.05/(.2126*linear[0]+.7152*linear[1]+.0722*linear[2]+.05);assert contrast>=4.5,(contrast,tint)
     subprocess.run(['grim',str(a.output/(mode+'-'+kind+'.png'))],env=e,check=True,timeout=15);records.append({'mode':mode,'case':kind,'state':state,'whiteTextContrast':contrast})
   ipc('mode','audio');state=wait(lambda s:s.get('audio',{}).get('visible'));time.sleep(.9);ipc('audioSelect','false');time.sleep(.2)
   state=json.loads(ipc('state'));audio=state['audio'];assert audio['aa'] and audio['radius']==min(audio['width'],audio['height'])/2,audio
   assert audio['x']>=1 and audio['y']>=28 and audio['x']+audio['width']<audio['windowWidth']-1 and audio['y']+audio['height']<audio['windowHeight']-28,audio
   shot=a.output/'audio-output-circle.png';subprocess.run(['grim',str(shot)],env=e,check=True,timeout=15)
   clients=json.loads(subprocess.check_output(['hyprctl','clients','-j'],env=e,text=True));client=next(c for c in clients if c.get('title')=='Quickintosh Floating Player');x=round(client['at'][0]+audio['x']);y=round(client['at'][1]+audio['y']);w=round(audio['width']);h=round(audio['height']);crop=Image.open(shot).convert('RGB').crop((x,y,x+w,y+h));crop.save(a.output/'audio-circle-pixels.png')
   target=crop.getpixel((2,h//2));assert max(abs(target[i]-[89,55,12][i]) for i in range(3))<20,target
   for row in range(3,h-3):
    points=[col for col in range(w) if max(abs(crop.getpixel((col,row))[i]-target[i]) for i in range(3))<=3];assert points,(row,target)
    expected=w/2-math.sqrt((w/2)**2-(row+.5-h/2)**2)
    assert abs(min(points)-expected)<=2 and abs(max(points)-(w-1-expected))<=2,(row,points,expected)
   ipc('audioSelect','true');time.sleep(.2);assert not json.loads(ipc('state'))['audio']['selected'];subprocess.run(['grim',str(a.output/'audio-input-circle.png')],env=e,check=True,timeout=15)
   (a.output/'audio-geometry.json').write_text(json.dumps({'button':audio,'color':target},indent=2)+'\n')
   (a.output/'palettes.json').write_text(json.dumps(records,indent=2)+'\n')
   assert not any(x in log.read_text() for x in ['TypeError:','ReferenceError:','Binding loop','Failed to load configuration','Failed to link shader','Failed to build graphics pipeline']),log.read_text()[-4000:]
   print('PASS real MPRIS red/blue/missing/empty palettes on floating and island queue, invisible sampler, dark text-safe gradient')
  finally:
   for process in [app,service,bus]:
    if process and process.poll() is None:process.terminate();process.wait(timeout=5)
if __name__=='__main__':main()
