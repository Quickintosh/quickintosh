"""Actual compiled Super+P launcher and native Qt pointer/keyboard editing."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-launcher-edit-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  folder=root/'qa-launcher';folder.mkdir()
  for item in (a.source/'ui/topbar/statusarea/spotlight').iterdir():(folder/item.name).symlink_to(item)
  path=folder/'SpotlightWindow.qml';s=path.read_text();path.unlink();s=s.replace('    id: root','    id: root\n    property var qaSearch:null\n    property var qaMenu:null\n    property var qaWindow:null',1);s=s.replace("objectName:'launcher-search-field'","objectName:'launcher-search-field'\n                                    Component.onCompleted:{root.qaSearch=searchField;root.qaMenu=searchEditMenu;root.qaWindow=win}");path.write_text(s)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import "qa-launcher" as Launcher
ShellRoot{
 Launcher.SpotlightWindow{id:launcher}
 Component.onCompleted:Qt.callLater(()=>launcher.opened=true)
 TestCase{id:pointer;when:false;name:'LauncherEditing';parent:launcher.qaWindow?.contentItem || null}
 IpcHandler{target:'editQA'
  function state():string{const m=launcher.qaMenu,f=launcher.qaSearch;return JSON.stringify({ready:!!f,visible:m?.visible,text:f?.text,selection:f?.selectedText,x:m?.x,y:m?.y,width:m?.width,height:m?.height,parentWidth:m?.parent?.width,parentHeight:m?.parent?.height,expected:MenuBarMetrics.submenuFill.toString(),background:m?.background?.color.toString(),items:m?Array.from({length:m.count},(_,i)=>{const v=m.itemAt(i);return {text:v?.text,enabled:v?.enabled,height:v?.height,color:v?.contentItem?.color?.toString()}}):[]})}
  function open():void{const f=launcher.qaSearch;f.text='owned text';f.selectAll();pointer.mouseClick(f,30,f.height/2,Qt.RightButton)}
  function choose(index:int):void{const v=launcher.qaMenu.itemAt(index);pointer.mouseClick(v,v.width/2,v.height/2,Qt.LeftButton)}
  function reopen():void{const f=launcher.qaSearch;pointer.mouseClick(f,30,f.height/2,Qt.RightButton)}
  function shortcutUndo():void{launcher.qaSearch.forceActiveFocus();pointer.keyClick(Qt.Key_Z,Qt.ControlModifier)}
  function edge():void{launcher.qaMenu.openAt(launcher.qaSearch,10000,10000)}
  function hover(index:int):void{const v=launcher.qaMenu.itemAt(index);pointer.mouseMove(v,v.width/2,v.height/2)}
  function dismissMenu():void{pointer.keyClick(Qt.Key_Escape)}
  function light(value:bool):void{Theme.setMode(value ? 'light':'dark')}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None)
  qs=env['QUICKINTOSH_TEST_QS'];app=None
  try:
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','editQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    state={}
    for _ in range(100):
     try:
      state=json.loads(ipc('state'))
      if predicate(state):return state
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(state)
   wait(lambda s:s['ready']);time.sleep(1);ipc('open');before=wait(lambda s:s['visible'])
   assert before['background']==before['expected'],before
   assert before['x']>=0 and before['y']>=0 and before['x']+before['width']<=before['parentWidth'] and before['y']+before['height']<=before['parentHeight'],before
   assert before['items'][3]['enabled'] and before['items'][4]['enabled'],before
   subprocess.run(['grim',str(out/'launcher-menu.png')],env=env,check=True)
   ipc('choose','3');wait(lambda s:not s['visible'] and s['text']=='')
   ipc('reopen');wait(lambda s:s['visible']);ipc('choose','5');wait(lambda s:not s['visible'] and s['text']=='owned text')
   ipc('reopen');wait(lambda s:s['visible']);ipc('choose','0');wait(lambda s:not s['visible'] and s['text']=='')
   ipc('reopen');wait(lambda s:s['visible']);ipc('choose','1');wait(lambda s:not s['visible'] and s['text']=='owned text')
   ipc('shortcutUndo');wait(lambda s:s['text']=='')
   ipc('light','true');ipc('reopen');light=wait(lambda s:s['visible'] and s['background']==s['expected'] and s['background']!=before['background']);assert light['items'][3]['color']=='#77777c',light
   subprocess.run(['grim',str(out/'launcher-menu-light.png')],env=env,check=True)
   ipc('dismissMenu');wait(lambda s:not s['visible']);ipc('edge');edge=wait(lambda s:s['visible']);assert edge['x']+edge['width']<=edge['parentWidth'] and edge['y']+edge['height']<=edge['parentHeight'],edge
   subprocess.run(['grim',str(out/'launcher-menu-edge.png')],env=env,check=True)
   ipc('dismissMenu');after=wait(lambda s:not s['visible'])
   log=(out/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in log,log[-6000:]
   (out/'result.json').write_text(json.dumps(dict(before=before,light=light,edge=edge,after=after),indent=2));print('PASS actual Super+P search, native right-click menu, Cut/Paste/Undo, Escape and screen containment')
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
