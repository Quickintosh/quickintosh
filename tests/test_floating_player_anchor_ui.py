"""Native player toggle and placement below the actual detached island navigation."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--offset-monitor',action='store_true');p.add_argument('--overlay-player',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-');e.pop('DISPLAY',None)
 with tempfile.TemporaryDirectory(prefix='qi-player-anchor-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  if a.overlay_player:
   d=root/'island-shelf';original=d.resolve();d.unlink();d.mkdir()
   for item in original.iterdir():(d/item.name).symlink_to(item)
   target=d/'FloatingMusic.qml';target.unlink();target.write_bytes(a.overlay_player.read_bytes())
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
  (root/'shell.qml').write_text('''import QtQuick
import QtQuick.Window
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.rosa.overlays
import qs.components.glass
import "island-shelf" as Shelf
ShellRoot{
 TestCase{id:pointer;when:false;name:'PlayerAnchorPointer'}
 PanelWindow{anchors{bottom:true;left:true;right:true}implicitHeight:52;exclusiveZone:52;color:'#101419';mask:Region{}}
 IslandDashboard{id:island;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Shelf.FloatingMusic{id:floating}
 Component.onCompleted:{IslandConfig.setStyle('shelfHeight',216);IslandConfig.setStyle('floatingPlayerSize','player');IslandConfig.setStyle('shelfAnimationMs',0);['media','calendar','weather','none'].forEach((key,i)=>IslandConfig.setStyle('shelfSlot'+(i+1),key));island.selectPage(0)}
 function find(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const found=find(child,name);if(found)return found}return null}
 function press(item){pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
 IpcHandler{target:'playerAnchorQA'
  function state():string{const scroll=find(floating.contentItem,'floating-player-scroll');return JSON.stringify({focus:String(floating.contentItem.Window.window?.activeFocusItem),active:floating.contentItem.Window.active,sourceActive:island.contentItem.Window.active,ready:ShelfState.ready,open:ShelfState.playerOpen,shown:floating.visible,held:floating.inventoryHeld,anchor:ShelfState.playerAnchor,surfaces:ShelfState.playerSurfaces,placement:floating.placement,native:floating.nativeClient,monitor:floating.targetMonitor,content:floating.content,requested:floating.requestedPlacement,geometryReady:island.geometryReady,scroll:scroll ? {width:scroll.width,height:scroll.height,contentHeight:scroll.contentHeight,y:scroll.contentY}:null})}
  function toggle():void{press(find(island.contentItem,'player-output-button'))}
  function closeButton():void{press(find(floating.contentItem,'floating-player-close'))}
  function mode(name:string):void{floating.content=name}
  function tall(value:bool):void{IslandConfig.setStyle('shelfHeight',value ? 600:216)}
  function edit(value:bool):void{ShelfState.editing=value}
  function wheel():void{const item=find(floating.contentItem,'floating-player-scroll');pointer.mouseWheel(item,item.width-6,item.height/2,0,-120,Qt.NoButton,Qt.NoModifier)}
 }
}''')
  qs=e['QUICKINTOSH_TEST_QS'];log=a.output/'qml.log';app=keyboard=None;records=[]
  originalMonitor=None
  try:
   if a.offset_monitor:
    originalMonitor=json.loads(subprocess.check_output(['hyprctl','monitors','-j'],env=e,text=True))[0]
    expression='hl.monitor({output='+json.dumps(originalMonitor['name'])+',mode="'+str(originalMonitor['width'])+'x'+str(originalMonitor['height'])+'@60",position="320x80",scale='+str(originalMonitor['scale'])+'})'
    subprocess.run(['hyprctl','eval',expression],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)
   with log.open('w') as f:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=f,stderr=f)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','playerAnchorQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def state():return json.loads(ipc('state'))
   def clients():return [c for c in json.loads(subprocess.check_output(['hyprctl','clients','-j'],env=e,text=True)) if c['title']=='Quickintosh Floating Player']
   def wait(predicate):
    end=time.monotonic()+24;last={}
    while time.monotonic()<end:
     assert app.poll() is None,log.read_text()[-6000:]
     try:
      last=state()
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   def positioned():
    s=state();c=clients();p=s.get('placement')
    if not s.get('shown') or len(c)!=1 or not p:return False
    return max(abs(c[0]['at'][0]-p['x']),abs(c[0]['at'][1]-p['y']),abs(c[0]['size'][0]-p['width']),abs(c[0]['size'][1]-p['height']))<=1
   def record(label):
    wait(lambda s:positioned());s=state();c=clients()[0];p=s['placement'];assert c['at'][1]>=p['islandBottom']+p['gap']-.5,(s,c)
    assert c['at'][0]>=p['usable']['left'] and c['at'][0]+c['size'][0]<=p['usable']['right']+1,(s,c)
    assert c['at'][1]+c['size'][1]<=p['usable']['bottom']+1,(s,c)
    records.append(dict(case=label,state=s,client=c));subprocess.run(['grim',str(a.output/(label+'.png'))],env=e,check=True,timeout=12);return s
   wait(lambda s:s['ready'] and s['geometryReady'] and bool(s['surfaces']));ipc('toggle');record('opened-below-navigation')
   ipc('toggle');wait(lambda s:not s['open'] and not s['shown'] and not s['held']);assert not clients()
   for _ in range(3):ipc('toggle');wait(lambda s:s['shown']);ipc('toggle');wait(lambda s:not s['shown'])
   ipc('toggle');record('reopened');ipc('closeButton');wait(lambda s:not s['shown']);ipc('toggle');record('after-close-button')
   ipc('tall','true');wait(lambda s:s['geometryReady'] and s['placement']['height']<554);s=record('limited-height');assert s['scroll']['contentHeight']>s['scroll']['height'],s
   ipc('wheel');wait(lambda s:s['scroll']['y']>0)
   ipc('mode','queue');record('queue-limited-height');ipc('mode','lyrics');record('lyrics-limited-height')
   ipc('mode','player');ipc('tall','false');wait(lambda s:s['geometryReady']);record('normal-height-restored')
   # Editing the source island cannot activate its laptop control.
   ipc('edit','true');wait(lambda s:s['geometryReady']);ipc('toggle');time.sleep(.2);assert state()['shown'];ipc('edit','false')
   wtype='/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype';keyboard=subprocess.Popen([wtype,'-k','Shift_L','-s','60000'],env=e)
   c=clients()[0];subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.focus({window='+json.dumps('address:'+c['address'])+'}))'],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5);time.sleep(.2)
   subprocess.run([wtype,'-k','Escape','-s','200'],env=e,check=True,timeout=5);wait(lambda s:not s['shown']);ipc('toggle');record('after-escape')
   c=clients()[0];subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.window.close({window='+json.dumps('address:'+c['address'])+'}))'],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5);wait(lambda s:not s['shown']);ipc('toggle');record('after-native-close')
   ipc('toggle');wait(lambda s:not s['shown'] and not s['held']);assert not clients()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in log.read_text(),log.read_text()[-6000:]
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print('PASS actual native player toggle/repeated open/close/X/Escape/native close, one window, navigation gap/reserved-area bounds, tall island queue/lyrics scroll, editor input blocked')
  finally:
   for proc in [keyboard,app]:
    if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
   if originalMonitor:
    expression='hl.monitor({output='+json.dumps(originalMonitor['name'])+',mode="'+str(originalMonitor['width'])+'x'+str(originalMonitor['height'])+'@60",position="'+str(originalMonitor['x'])+'x'+str(originalMonitor['y'])+'",scale='+str(originalMonitor['scale'])+'})'
    subprocess.run(['hyprctl','eval',expression],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)

if __name__=='__main__':main()
