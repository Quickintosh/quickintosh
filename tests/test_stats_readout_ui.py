"""Actual status-area readout controls, fixed-width updates and shared sampling."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-stats-readout-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  for relative in ['services','island-shelf']:
   folder=root/relative;original=folder.resolve();folder.unlink();folder.mkdir()
   for item in original.iterdir():(folder/item.name).symlink_to(item,target_is_directory=item.is_dir())
  file=root/'services/ResourcesState.qml';s=file.read_text();file.unlink();file.write_text(s.replace('running: root.watchers>0 && !GameMode.enabled','running: false'))
  file=root/'island-shelf/ShelfStats.qml';s=file.read_text();file.unlink();file.write_text(s.replace(' id:root',' id:root\n property alias qaMenu:options',1))
  file=root/'island-shelf/gpu_stats.py';file.unlink();file.write_text('import json;print(json.dumps({"available":False,"percent":None,"devices":0}))\n')
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.ui.topbar.statusarea
import "island-shelf"
ShellRoot{
 id:main
 property int clicks:0
 property int lastPage:-1
 TestCase{id:pointer;when:false;name:'ReadoutPointer'}
 Connections{target:ShelfState;function onReveal(page){main.lastPage=page;main.clicks++}}
 PanelWindow{id:barWindow;anchors{left:true;right:true;top:true}implicitHeight:36;color:'#202024';WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive
  StatusArea{id:area;anchors.right:parent.right;anchors.rightMargin:24;anchors.verticalCenter:parent.verticalCenter;hostWindow:barWindow;barWidth:barWindow.width}
 }
 PanelWindow{id:mirrorWindow;visible:false;anchors{left:true;bottom:true}width:180;height:36;color:'#202024';ShelfStatsReadout{id:second;anchors.centerIn:parent;ink:'white'}}
 PanelWindow{id:optionsWindow;visible:false;anchors{left:true;bottom:true}width:540;height:280;color:'#202024';ShelfStats{id:stats;anchors.fill:parent;anchors.margins:22}}
 function find(item,predicate){if(!item)return null;if(predicate(item))return item;for(const child of item.children || []){const hit=find(child,predicate);if(hit)return hit}return null}
 function readout(){return find(area,item=>item.objectName==='shelf-stats-readout')}
 function click(item){pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
 IpcHandler{target:'readoutQA'
  function state():string{const r=readout();return JSON.stringify({ready:ShelfState.ready,width:r?.width,height:r?.height,visible:r?.visible,watching:r?.watching,watchers:ResourcesState.watchers,owners:Object.keys(ShelfState.statisticsReadouts).length,sampling:ShelfState.statisticsSampling,gpu:ShelfState.statisticsNeedsGpu,shown:r?.shownKeys,values:r?.shownKeys.map(key=>r.value(key)),last:main.lastPage,clicks:main.clicks,preferences:ShelfState.utilityPreferences,menu:stats.qaMenu.visible})}
  function settings(on:bool):void{optionsWindow.visible=on}
  function options():void{click(find(stats,item=>item.objectName==='stat-options'))}
  function toggle():void{click(find(stats.qaMenu.contentItem,item=>item.objectName==='stat-menubar'))}
  function sample(value:real):void{ResourcesState.cpuHistory=[value];ResourcesState.cpuPercent=value;ResourcesState.memoryPercent=45;ResourcesState.memoryTotalGb=16;ResourcesState.storageTotalGb=100;ResourcesState.storagePercent=90;ResourcesState.netDownBps=100000;ResourcesState.cpuTempAvailable=true;ResourcesState.cpuTempC=74}
  function pair(left:string,right:string):void{ShelfState.send({action:'utilityPreferences',values:{statsLeft:left,statsRight:right}})}
  function mirror(on:bool):void{mirrorWindow.visible=on}
  function bar(on:bool):void{barWindow.visible=on}
  function activate():void{click(readout())}
  function focus():void{readout().forceActiveFocus(Qt.TabFocusReason)}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  with (a.output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
  keyboard=None
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','readoutQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def state():return json.loads(ipc('state'))
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-4000:]
     try:
      last=state()
      if predicate(last):return last
     except (ValueError,KeyError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+(a.output/'qml.log').read_text()[-4000:])
   def capture(name):time.sleep(.4);subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   wait(lambda s:s['ready']);assert not state()['visible'] and state()['watchers']==0
   ipc('sample','9');ipc('settings','true');time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('toggle');wait(lambda s:s['visible']);time.sleep(.25);ipc('settings','false');state9=wait(lambda s:s['watching'] and s['watchers']==1);assert state9['values']==['9%','45%'],state9;capture('cpu-memory')
   ipc('sample','100');state100=wait(lambda s:s['values']==['100%','45%']);assert abs(state100['width']-state9['width'])<.1,(state9,state100)
   ipc('activate');wait(lambda s:s['last']==2 and s['clicks']==1)
   ipc('mirror','true');wait(lambda s:s['owners']==2);assert state()['watchers']==1,'multiple readouts duplicated sampler';ipc('mirror','false');wait(lambda s:s['owners']==1)
   ipc('pair','gpu','memory');wait(lambda s:s['shown']==['gpu','memory'] and s['gpu']);wait(lambda s:s['values'][0]=='—');capture('gpu-unavailable')
   ipc('bar','false');wait(lambda s:s['owners']==0 and s['watchers']==0);ipc('bar','true');wait(lambda s:s['owners']==1 and s['watchers']==1)
   wtype='/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype';keyboard=subprocess.Popen([wtype,'-k','Shift_L','-s','60000'],env=e);time.sleep(.2);ipc('focus');subprocess.run([wtype,'-k','Return'],env=e,check=True,timeout=5);wait(lambda s:s['clicks']==2)
   ipc('settings','true');time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('toggle');wait(lambda s:not s['visible']);ipc('settings','false');wait(lambda s:s['owners']==0 and s['watchers']==0)
   saved=json.loads((root/'.local/state/quickintosh/island-shelf/utilities.json').read_text());assert saved['statsMenubar'] is False and saved['statsLeft']=='gpu',saved
   text=(a.output/'qml.log').read_text()
   for error in ['TypeError','ReferenceError','Binding loop','Failed to load configuration']:assert error not in text,text[-4000:]
   (a.output/'states.json').write_text(json.dumps({'nine':state9,'hundred':state100,'final':state()},indent=2)+'\n');print('PASS real StatusArea readout, actual options and activation, stable 9→100 width, GPU unavailable, one shared sampler/two views, visibility release, keyboard and persistence')
  finally:
   if keyboard and keyboard.poll() is None:keyboard.terminate();keyboard.wait(timeout=5)
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
