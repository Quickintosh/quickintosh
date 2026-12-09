"""Home previews stay inert while editor controls and live media remain functional."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--overlay-home',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-');e.pop('DISPLAY',None)
 with tempfile.TemporaryDirectory(prefix='qi-review-editor-input-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  if a.overlay_home:
   d=root/'island-shelf';original=d.resolve();d.unlink();d.mkdir()
   for item in original.iterdir():(d/item.name).symlink_to(item)
   for name in ['ShelfHome.qml','ShelfCalendar.qml']:
    target=d/name;target.unlink();target.write_bytes((a.overlay_home.parent/name).read_bytes())
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QA_MEDIA_ART='')
  e.update(DBUS_SESSION_BUS_ADDRESS='unix:path='+tmp+'/bus',QT_QPA_PLATFORMTHEME='')
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,env=e);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
  app=service=None;qs=e['QUICKINTOSH_TEST_QS'];python='/nix/store/5rziv4y1hvkimk8d1x20k7afh9p5z1qd-python3-3.14.7-env/bin/python3'
  (root/'shell.qml').write_text('''import QtQuick
import QtQuick.Window
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import "island-shelf" as Shelf
ShellRoot{
 TestCase{id:pointer;when:false;name:'EditorInputPointer'}
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:1140;implicitHeight:330;color:'#102c35';WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive
  Shelf.HomeEditor{id:editor;anchors.fill:parent;anchors.margins:20}
 }
 Component.onCompleted:{['media','calendar','weather','none'].forEach((key,i)=>IslandConfig.setStyle('shelfSlot'+(i+1),key));WeatherState.available=true;WeatherState.tempC=20;WeatherState.weatherCode=0}
 function find(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const found=find(child,name);if(found)return found}return null}
 function preview(index){return find(find(editor,'home-slot-'+index),'home-widget-content')}
 function tree(item){let all=[item];for(const child of item.children || [])all=all.concat(tree(child));return all}
 function named(name){return find(editor,name)}
 IpcHandler{target:'editorInputQA'
  function state():string{const home=named('shelf-home'),picture=find(editor.Window.window.contentItem,'home-drag-picture');return JSON.stringify({ready:ShelfState.ready,editing:ShelfState.editing,title:MprisState.trackTitle,playing:MprisState.isPlaying,player:MprisState.activePlayer?.dbusName,slots:home.slots,dragging:home.lifted,snapshot:!!home.dragSnapshot,held:home.dragHeld,interactions:ShelfState.interactionCount,menus:ShelfState.menuCount,landing:home.landing,picture:{scale:picture.scale,visible:picture.visible,opacity:picture.opacity,x:picture.x,y:picture.y,width:picture.width},previews:[0,1,2].map(i=>{const p=preview(i);return {enabled:p.enabled,disabled:!p.enabled,active:tree(p).filter(x=>x.activeFocus).length,hover:tree(p).filter(x=>x.containsMouse===true || x.hovered===true).length,hoverNames:tree(p).filter(x=>x.containsMouse===true || x.hovered===true).map(x=>String(x))}})})}
  function reduce():void{SettingsPreferences.accessibility.reduceMotion=true}
  function edit(on:bool):void{ShelfState.editing=on}
  function click(name:string):void{const item=named(name);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function hover(name:string):void{const item=named(name);pointer.mouseMove(item,item.width/2,item.height/2)}
  function focusPlay():void{named('player-toggle-playing').forceActiveFocus()}
  function popup():void{const media=preview(0).item;pointer.mouseClick(media,media.width/2,media.height/3,Qt.RightButton)}
  function wheel():void{const p=preview(0);pointer.mouseWheel(p,p.width/2,p.height/2,0,-120,Qt.NoButton,Qt.NoModifier)}
  function abortDrag():void{ShelfState.editing=false;pointer.mouseRelease(win.contentItem,1,1,Qt.LeftButton)}
  function startDrag(from:int,to:int):void{const handle=named('reorder-'+from),target=named('home-slot-'+to),p=target.mapToItem(handle,target.width/2,20);pointer.mousePress(handle,handle.width/2,handle.height/2,Qt.LeftButton);pointer.mouseMove(handle,handle.width/2+20,handle.height/2,70);pointer.mouseMove(handle,p.x,p.y,100)}
  function release(from:int,to:int):void{const handle=named('reorder-'+from),target=named('home-slot-'+to),p=target.mapToItem(handle,target.width/2,20);pointer.mouseRelease(handle,p.x,p.y,Qt.LeftButton)}
  function capture(path:string):void{editor.grabToImage(result=>result.saveToFile(path))}
 }
}''')
  log=a.output/'qml.log';records=[]
  try:
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),tmp+'/actions.jsonl'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   with log.open('w') as f:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=f,stderr=f)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','editorInputQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,log.read_text()[-5000:]
     try:
      last=json.loads(ipc('state'));(a.output/'last-state.json').write_text(json.dumps(last,indent=2))
      if predicate(last):return last
     except (KeyError,ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   def capture(name):
    subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   initial=wait(lambda s:s['ready'] and s['title']=='Levitating');ipc('click','player-toggle-playing');wait(lambda s:not s['playing']);ipc('click','player-toggle-playing');wait(lambda s:s['playing'])
   ipc('popup');wait(lambda s:s['menus']>0);ipc('focusPlay');ipc('edit','true');state=wait(lambda s:s['editing'] and not s['menus'] and all(x['disabled'] and not x['active'] for x in s['previews']));records.append(dict(case='inert',state=state));capture('inert')
   actions=Path(tmp+'/actions.jsonl').read_text()
   for key in ['player-toggle-playing','player-next-track','player-previous-track','player-output-button','player-queue-button']:
    ipc('hover',key);ipc('click',key)
   ipc('wheel')
   time.sleep(.2);state=json.loads(ipc('state'));assert state['playing'] and not any(x['hover'] or x['active'] for x in state['previews']),state
   assert Path(tmp+'/actions.jsonl').read_text()==actions,'Preview dispatched a media action'
   ipc('startDrag','0','2');state=wait(lambda s:s['dragging'] and s['snapshot'] and s['picture']['opacity']>.9);records.append(dict(case='dragging',state=state));time.sleep(.15);capture('dragging')
   ipc('release','0','2');landing=json.loads(ipc('state'));assert landing['landing'] and landing['snapshot'] and not landing['held'],landing;capture('landing');state=wait(lambda s:s['slots'][2]=='media' and not s['held']);records.append(dict(case='dropped',state=state));time.sleep(.25);assert not json.loads(ipc('state'))['snapshot'];capture('dropped')
   ipc('click','home-cancel');state=wait(lambda s:not s['editing'] and s['slots'][0]=='media');assert all(x['enabled'] for x in state['previews']),state
   ipc('click','player-toggle-playing');wait(lambda s:not s['playing']);ipc('click','player-toggle-playing');wait(lambda s:s['playing'])
   ipc('reduce');ipc('edit','true');wait(lambda s:s['editing']);ipc('startDrag','0','1');reduced=wait(lambda s:s['dragging'] and s['snapshot']);assert reduced['picture']['scale']==1,reduced;ipc('abortDrag');state=wait(lambda s:not s['editing'] and not s['held'] and not s['snapshot']);assert state['slots']==initial['slots'] and state['interactions']==0,state
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in log.read_text(),log.read_text()[-6000:]
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print('PASS actual compiled media actions blocked in edit/live playing preserved, hover/focus cleared, single drag snapshot/destination/drop/cancel/interaction restored')
  finally:
   for proc in [app,service,bus]:
    if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)

if __name__=='__main__':main()
