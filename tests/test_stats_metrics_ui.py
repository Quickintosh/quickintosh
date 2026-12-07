"""Compiled statistics selectors, real readings, unavailable sensor and overflow UI."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-review-stats-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  shelf=root/'island-shelf';original=shelf.resolve();shelf.unlink();shelf.mkdir()
  for item in original.iterdir():(shelf/item.name).symlink_to(item,target_is_directory=item.is_dir())
  item=shelf/'ShelfStats.qml';text=item.read_text();item.unlink();item.write_text(text.replace(' id:root',' id:root\n property alias qaMenu:options',1))
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 TestCase{id:pointer;when:false;name:'StatisticsPointer'}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:panel.selectPage(2)
 function find(item,test){if(!item)return null;if(test(item))return item;for(const child of item.children || []){const hit=find(child,test);if(hit)return hit}return null}
 function widget(){return find(panel.contentItem,item=>item.objectName==='shelf-stats')}
 function click(item){pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
 IpcHandler{target:'statsQA'
  function state():string{const stats=widget();if(!stats)return '{}';return JSON.stringify({alerts:ShelfState.utilityPreferences.statsAlerts===true,watching:stats.watching,left:stats.leftKey,right:stats.rightKey,all:stats.showAll,shown:stats.shownKeys,gpu:stats.gpu,metrics:stats.keys.map(key=>({key:key,value:stats.metric(key)})),cpuHistory:ResourcesState.cpuHistory.length,memory:ResourcesState.memoryTotalGb,watchers:ResourcesState.watchers,menu:stats.qaMenu.visible,bounds:stats.shownKeys.map(key=>{const item=find(stats,i=>i.objectName==='stat-card-'+key),ring=find(stats,i=>i.objectName==='stat-ring-'+key);if(!item)return null;return {key:key,x:item.x,width:item.width,height:item.height,ringX:ring.mapToItem(item,0,0).x,mirrored:item.mirrored}})})}
  function options():void{click(find(widget(),item=>item.objectName==='stat-options'))}
  function hoverMetric(side:int):void{const menu=widget().qaMenu;const item=menu.itemAt(side);pointer.mouseMove(item,item.width/2,item.height/2)}
  function choose(side:int,index:int):void{click(widget().qaMenu.menuAt(side).itemAt(index))}
  function menuDebug(side:int):string{const menu=widget().qaMenu.menuAt(side);return JSON.stringify({visible:menu.visible,x:menu.x,y:menu.y,width:menu.width,height:menu.height,items:Array.from({length:menu.count},(_,i)=>{const item=menu.itemAt(i),pos=item.mapToItem(panel.contentItem,0,0);return {index:i,text:item.text,x:pos.x,y:pos.y,width:item.width,height:item.height,model:item.metricKey}})})}
  function all():void{click(find(widget().qaMenu.contentItem,item=>item.objectName==='stat-show-all'))}
  function alerts():void{click(find(widget().qaMenu.contentItem,item=>item.objectName==='stat-alerts'))}
  function scroll():void{const scroll=find(widget(),item=>item.contentHeight!==undefined && item.contentY!==undefined);pointer.mouseWheel(scroll,scroll.width/2,scroll.height/2,0,-600,Qt.NoButton,Qt.NoModifier)}
  function scrollState():string{const scroll=find(widget(),item=>item.contentHeight!==undefined && item.contentY!==undefined);return JSON.stringify({width:scroll.width,contentWidth:scroll.contentWidth,height:scroll.height,contentHeight:scroll.contentHeight,y:scroll.contentY})}
  function closeView():void{panel.selectPage(0)}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  with (a.output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
  records={}
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','statsQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-3500:]
     try:
      last=json.loads(ipc('state'))
      if last and predicate(last):return last
     except (ValueError,KeyError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+(a.output/'qml.log').read_text()[-3500:])
   def capture(name):time.sleep(.5);records[name]=json.loads(ipc('state'));subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   initial=wait(lambda s:s['cpuHistory']>=2 and s['memory']>0 and all(len(item['value']['values'])>=2 for item in s['metrics'] if item['key'] in ('network','temperature') and item['value']['available']));assert initial['left']=='cpu' and initial['right']=='memory',initial
   assert initial['bounds'][0]['ringX']<1 and initial['bounds'][1]['mirrored'] and initial['bounds'][1]['ringX']>initial['bounds'][1]['width']/2,initial
   capture('default-pair')
   time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('hoverMetric','0');time.sleep(.8);debug=json.loads(ipc('menuDebug','0'));assert [item['model'] for item in debug['items']]==['cpu','memory','gpu','disk','battery','network','temperature'],debug;(a.output/'submenu.json').write_text(json.dumps(debug,indent=2));subprocess.run(['grim',str(a.output/'submenu.png')],env=e,check=True,timeout=10);ipc('choose','0','5');wait(lambda s:s['left']=='network');capture('network-memory')
   time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('hoverMetric','1');time.sleep(.45);ipc('choose','1','3');wait(lambda s:s['right']=='disk');capture('network-disk')
   time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('alerts');wait(lambda s:s['alerts']);time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('alerts');wait(lambda s:not s['alerts'])
   time.sleep(.25);ipc('options');wait(lambda s:s['menu']);ipc('all');wait(lambda s:s['all'] and len(s['shown'])==7);capture('all-statistics-top')
   for _ in range(5):
    ipc('scroll');time.sleep(.4);scroll=json.loads(ipc('scrollState'))
    if scroll['y']>=scroll['contentHeight']-scroll['height']-.5:break
   assert scroll['y']>=scroll['contentHeight']-scroll['height']-.5 and scroll['contentWidth']<=scroll['width']+.5,scroll;capture('all-statistics-bottom')
   # Replace only the private worker copy to exercise real provider unavailability.
   probe=shelf/'gpu_stats.py';probe.unlink();probe.write_text('import json; print(json.dumps({"available":False,"percent":None,"devices":0}))\n');wait(lambda s:not s['gpu']['available']);state=json.loads(ipc('state'));gpu=next(m['value'] for m in state['metrics'] if m['key']=='gpu');assert gpu['available'] is False
   capture('sensor-unavailable')
   prefs=Path(tmp)/'.local/state/quickintosh/island-shelf/utilities.json';assert prefs.exists(),list(Path(tmp).rglob('utilities.json'));saved=json.loads(prefs.read_text());assert saved['statsLeft']=='network' and saved['statsRight']=='disk' and saved['statsAll'] is True,saved
   ipc('closeView');wait(lambda s:not s['watching']);assert json.loads(ipc('state'))['watchers']==0
   text=(a.output/'qml.log').read_text()
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in text,text[-3500:]
   (a.output/'states.json').write_text(json.dumps(records,indent=2)+'\n');print('PASS mirrored pair, actual selector/menu clicks, seven real metrics, saved selections, unavailable GPU, overflow wheel and watcher release')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
