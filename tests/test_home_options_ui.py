"""Capture the real Home options glyph with no circle in any interaction state."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--overlay-editor',type=Path);a=p.parse_args()
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-home-options-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  if a.overlay_editor:
   shelf=root/'island-shelf';original=shelf.resolve();shelf.unlink();shelf.mkdir()
   for item in original.iterdir():(shelf/item.name).symlink_to(item,target_is_directory=item.is_dir())
   item=shelf/'HomeEditor.qml';item.unlink();item.write_bytes(a.overlay_editor.read_bytes())
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 TestCase{id:pointer;when:false;name:'OptionsPointer'}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 function named(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 IpcHandler{target:'optionsQA'
  function state():string{const button=named(panel.contentItem,'home-options'),editor=named(panel.contentItem,'shelf-home-editor');if(!button)return '{}';const pos=button.mapToItem(panel.contentItem,0,0);return JSON.stringify({alpha:button.color.a,border:button.border.width,x:pos.x,y:pos.y,width:button.width,height:button.height,menu:editor.contextMenu.visible,focus:button.activeFocus})}
  function interaction(mode:string):void{const button=named(panel.contentItem,'home-options');if(mode==='hover')pointer.mouseMove(button,button.width/2,button.height/2);else if(mode==='press')pointer.mousePress(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='release')pointer.mouseRelease(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='focus')button.forceActiveFocus(Qt.TabFocusReason)}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  with (a.output/'qml.log').open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','optionsQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   end=time.monotonic()+20
   while True:
    assert app.poll() is None,(a.output/'qml.log').read_text()
    try:
     state=json.loads(ipc('state'))
     if state:break
    except (ValueError,subprocess.SubprocessError):pass
    assert time.monotonic()<end;time.sleep(.1)
   time.sleep(.8);states={}
   for mode in ['idle','hover','press','release','focus']:
    if mode!='idle':ipc('interaction',mode)
    time.sleep(.2);state=json.loads(ipc('state'));states[mode]=state
    assert state['alpha']==0 and state['border']==0,(mode,state)
    assert state['width']==26 and state['height']==26,state
    for axis in ['x','y']:assert abs(state[axis]-states['idle'][axis])<.1,states
    subprocess.run(['grim',str(a.output/(mode+'.png'))],env=e,check=True,timeout=10)
   assert states['release']['menu'],'Options menu no longer opens'
   assert states['focus']['focus'],'Keyboard focus lost'
   (a.output/'states.json').write_text(json.dumps(states,indent=2)+'\n')
   print('PASS transparent Home options idle/hover/pressed/focused, unchanged 26px bounds and working menu')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
