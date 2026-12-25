"""Native drag UI smoke, hover-only behavior and Transform placement."""
from pathlib import Path
import os,tempfile,json,subprocess,time,signal,unittest
KEYS=['QUICKINTOSH_TEST_SOURCE','QUICKINTOSH_TEST_QS','QUICKINTOSH_TEST_PRIVATE_RUNTIME','QUICKINTOSH_TEST_PRIVATE_WAYLAND','QUICKINTOSH_TEST_PRIVATE_HYPRLAND']
@unittest.skipUnless(all(os.getenv(k) for k in KEYS),'Private compositor required')
class DragSurfaces(unittest.TestCase):
 def test_drag_hover_and_transform_placement(self):
  with tempfile.TemporaryDirectory(prefix='qi-drag-surfaces-') as tmp:
   self.assertTrue(Path(os.environ[KEYS[2]]).resolve().is_relative_to('/tmp'))
   root=Path(tmp)
   for entry in Path(os.environ[KEYS[0]]).iterdir():
    if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
   (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.components
import qs.rosa.services
import qs.island_shelf
ShellRoot{
 ScreenEdges{}
 DragBasket{id:basket}
 TransformWindow{id:transformWindow}
 Dock{id:dockRoot}
 IpcHandler{target:'dragQA';function basket(open:bool):void{ShelfState.basketOpen=open}function state():string{return JSON.stringify({basket:basket.visible,transform:ShelfState.transformOpen,drag:transformWindow.qaDragGeometry})}function transform():void{ShelfState.transformOpen=true}}
 Component.onCompleted:{ShellConfig.options.edges.roundedCorners=true;ShelfState.basketPosition=Qt.point(600,400);ShelfState.basketOpen=true}
}'''.replace('import qs.island_shelf',"import 'island-shelf'\nimport qs.ui.dock"))
   shelf=root/'island-shelf';original=shelf.resolve();shelf.unlink();shelf.mkdir()
   for entry in original.iterdir():(shelf/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
   item=shelf/'TransformWindow.qml';text=item.read_text();item.unlink()
   text=text.replace(" id:root;", " id:root;property bool qaPressed:false;property bool qaStarted:false;readonly property var qaDragGeometry:({pressed:qaPressed,started:qaStarted,area:({x:qaDrag.x,y:qaDrag.y,width:qaDrag.width,height:qaDrag.height,parentWidth:qaDrag.parent.width,parentHeight:qaDrag.parent.height,point:qaDrag.mapToItem(root.contentItem,qaDrag.width/2,qaDrag.height/2),labelPoint:qaDrag.mapToItem(root.contentItem,30,10)})});",1)
   text=text.replace('MouseArea{z:1;anchors.fill:parent;preventStealing:true;', 'MouseArea{id:qaDrag;z:1;anchors.fill:parent;preventStealing:true;',1)
   text=text.replace('onPressed:{sizeSoon.stop();root.startSystemMove()}', 'onPressed:{root.qaPressed=true;sizeSoon.stop();root.qaStarted=root.startSystemMove()}',1)
   item.write_text(text)
   # Instrument the actual surface without replacing its handlers or geometry.
   dock=root/'tahoedock';original=dock.resolve();dock.unlink();dock.mkdir()
   for entry in original.iterdir():(dock/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
   p=dock/'TahoeDockSurface.qml';s=p.read_text();p.unlink();s=s.replace("target:'dock'", "target:'dock'\n  function dragReview():void{root.trackDrag(plate,{x:plate.width/2,y:plate.height/2})}\n  function dragFinish():void{root.finishDragLens()}\n  function lens():string{return JSON.stringify({strength:root.lensStrength,zooms:root.lensLayout.zooms,drag:root.dragLensActive})}",1);p.write_text(s)
   env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state',XDG_RUNTIME_DIR=os.environ[KEYS[2]],WAYLAND_DISPLAY=os.environ[KEYS[3]],HYPRLAND_INSTANCE_SIGNATURE=os.environ[KEYS[4]])
   env.update(XDG_DATA_HOME=tmp+'/.local/share',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None);qs=os.environ[KEYS[1]]
   out=Path(os.environ.get('QUICKINTOSH_REVIEW_DIR',tmp+'/artifacts'));out.mkdir(parents=True,exist_ok=True)
   with (out/'drag.log').open('w') as log:p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
   def ipc(target,*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call',target,*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=env,text=True,timeout=5)
   try:
    deadline=time.monotonic()+25
    while True:
     self.assertIsNone(p.poll(),(out/'drag.log').read_text())
     try:
      if json.loads(ipc('dragQA','state'))['basket']:break
     except (subprocess.CalledProcessError,subprocess.TimeoutExpired):pass
     self.assertLess(time.monotonic(),deadline);time.sleep(.15)
    def basket_layer():
     # A hidden basket keeps its window, but below: as an overlay it stops the compositor from drawing a
     # fullscreen application alone.
     return next(((level,layer['address']) for m in json.loads(ctl('-j','layers')).values() for level,layers in m['levels'].items() for layer in layers if layer['namespace']=='quickintosh-drag-basket'),(None,None))
    def reaches(level):
     deadline=time.monotonic()+5
     while basket_layer()[0]!=level:self.assertLess(time.monotonic(),deadline,basket_layer());time.sleep(.05)
     return basket_layer()[1]
    shown=reaches('3');ipc('dragQA','basket','false');self.assertEqual(reaches('1'),shown);ipc('dragQA','basket','true');self.assertEqual(reaches('3'),shown)
    time.sleep(.5);ipc('dock','dragReview');time.sleep(.3);lens=json.loads(ipc('dock','lens'));self.assertTrue(lens['drag']);self.assertGreater(lens['strength'],.9);self.assertGreater(max(lens['zooms']),1)
    subprocess.run(['grim','-l','1',str(out/'drag-basket-dock.png')],env=env,check=True,timeout=15)
    self.assertFalse(json.loads(ipc('dragQA','state'))['transform'])
    ipc('dock','dragFinish');ipc('dragQA','transform')
    def distance():
     # Of the lower right corner from its place, 8 pixels inside the screen's.
     w=next((w for w in json.loads(ctl('-j','clients')) if w['title']=='Quickintosh Transform'),None)
     if not w:return None,[float('inf')]*2
     m=next(m for m in json.loads(ctl('-j','monitors')) if m['id']==w['monitor'])
     return w,[abs(w['at'][i]+w['size'][i]-(m['xy'[i]]+m[('width','height')[i]]/m['scale']-8)) for i in (0,1)]
    deadline=time.monotonic()+8;w,off=distance()
    while max(off)>2 and time.monotonic()<deadline:time.sleep(.1);w,off=distance()
    self.assertLessEqual(max(off),2);time.sleep(.5);windows=json.loads(ctl('-j','clients'))
    self.assertFalse(any('kdeconnect' in w['class'].lower() for w in windows))
    subprocess.run(['grim','-l','1',str(out/'transform-position.png')],env=env,check=True,timeout=15)
    if os.environ.get('QUICKINTOSH_TEST_PRIVATE_POINTER'):
     native=subprocess.Popen([os.environ['QUICKINTOSH_TEST_PRIVATE_POINTER']],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
     def point(command):native.stdin.write(command+'\n');native.stdin.flush();self.assertEqual(native.stdout.readline().strip(),'ok')
     try:
      title=json.loads(ipc('dragQA','state'))['drag']['area']['point']
      point('at '+str(w['at'][0]+title['x'])+' '+str(w['at'][1]+title['y']));time.sleep(.25);point('down');time.sleep(.15)
      start_pointer=json.loads(ctl('-j','cursorpos'))
      point('move -30 -20');time.sleep(.15);point('move -90 -70');time.sleep(.25);point('up');time.sleep(.3)
      moved=next(item for item in json.loads(ctl('-j','clients')) if item['title']=='Quickintosh Transform')
      (out/'native-move-state.json').write_text(json.dumps({'before':w,'after':moved,'pointerStart':start_pointer,'pointerAfter':json.loads(ctl('-j','cursorpos')),'ui':json.loads(ipc('dragQA','state')),'active':json.loads(ctl('-j','activewindow')),'layers':json.loads(ctl('-j','layers'))},indent=2))
      self.assertLess(moved['at'][0],w['at'][0]-50);self.assertLess(moved['at'][1],w['at'][1]-40)
      subprocess.run(['grim','-l','1',str(out/'transform-native-move.png')],env=env,check=True,timeout=15)
      label=json.loads(ipc('dragQA','state'))['drag']['area']['labelPoint']
      point('at '+str(moved['at'][0]+label['x'])+' '+str(moved['at'][1]+label['y']));time.sleep(.2);point('down');time.sleep(.1);point('move 60 45');time.sleep(.25);point('up');time.sleep(.3)
      label_moved=next(item for item in json.loads(ctl('-j','clients')) if item['title']=='Quickintosh Transform')
      self.assertGreater(label_moved['at'][0],moved['at'][0]+40);self.assertGreater(label_moved['at'][1],moved['at'][1]+30)
      print('TRANSFORM_REAL_POINTER_NATIVE_MOVE_OVER_LABEL_AND_BLANK_TITLE_OK')
     finally:
      if native.poll() is None:point('up');native.stdin.write('quit\n');native.stdin.flush();native.wait(timeout=5)
      native.stdin.close();native.stdout.close()
    print('DRAG_LENS_AND_TRANSFORM_BOTTOM_RIGHT_OK')
   finally:
    if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
   text=(out/'drag.log').read_text()
   for error in ['Failed to load configuration','ReferenceError','TypeError','Binding loop']:self.assertNotIn(error,text)
if __name__=='__main__':unittest.main()
