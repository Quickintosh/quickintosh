"""Run compiled alert owner/backend without an open stats view on a private display."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-review-stats-alert-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  directory=root/'services';original=directory.resolve();directory.unlink();directory.mkdir()
  for item in original.iterdir():(directory/item.name).symlink_to(item,target_is_directory=item.is_dir())
  for relative in ['rosa','rosa/overlays']:
   folder=root/relative;original=folder.resolve();folder.unlink();folder.mkdir()
   for item in original.iterdir():(folder/item.name).symlink_to(item,target_is_directory=item.is_dir())
  item=root/'rosa/overlays/Island.qml';text=item.read_text();item.unlink();item.write_text(text.replace('    id: root','    id: root\n    property var qaWindow:null',1).replace('        IslandWindow {','        IslandWindow {\n            Component.onCompleted:root.qaWindow=this',1))
  item=directory/'ShelfState.qml';s=item.read_text();item.unlink();s=s.replace(' id:root',' id:root\n property double qaNow:0',1).replace('},Date.now(),statisticsMonitoring)','},root.qaNow,statisticsMonitoring)').replace('Timer{interval:2000;repeat:true;running:root.statisticsMonitoring;', 'Timer{interval:200000;repeat:true;running:root.statisticsMonitoring;');item.write_text(s)
  item=directory/'ResourcesState.qml';s=item.read_text();item.unlink();item.write_text(s.replace('running: root.watchers>0 && !GameMode.enabled','running: false'))
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 id:main
 Island{id:hub}
 IpcHandler{target:'alertQA'
  function named(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const found=named(child,name);if(found)return found}return null}
  function state():string{const compact=named(hub.qaWindow?.contentItem,'activity-compact');return JSON.stringify({rendered:compact ? compact.activity:null,ready:ShelfState.ready,monitoring:ShelfState.statisticsMonitoring,watchers:ResourcesState.watchers,activities:ShelfState.activities,owners:Object.keys(ShelfState.statisticsOwners).length,kind:hub.kind})}
  function enable(on:bool):void{ShelfState.send({action:'utilityPreferences',values:{statsAlerts:on}})}
  function claim():void{ShelfState.claimStatistics(main);ShelfState.claimStatistics(main)}
  function release():void{ShelfState.releaseStatistics(main)}
  function tick(value:real):void{ResourcesState.cpuPercent=value;ResourcesState.cpuHistory=[value];ResourcesState.memoryTotalGb=16;ResourcesState.memoryPercent=30;ShelfState.qaNow+=2000;ShelfState.statisticsTick()}
  function episode():void{for(let i=0;i<61;i++){ResourcesState.cpuPercent=94;ResourcesState.cpuHistory=[94];ResourcesState.memoryTotalGb=16;ResourcesState.memoryPercent=30;ShelfState.qaNow+=2000;ShelfState.statisticsTick()}}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  with (a.output/'qml.log').open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','alertQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-3500:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,KeyError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+(a.output/'qml.log').read_text()[-3500:])
   wait(lambda s:s['ready']);ipc('enable','true');time.sleep(.2);state=json.loads(ipc('state'));assert not state['monitoring'] and state['watchers']==0,state
   ipc('claim');wait(lambda s:s['monitoring']);assert json.loads(ipc('state'))['watchers']==1,'Repeated claim duplicated watcher'
   ipc('episode');state=wait(lambda s:any(item['id']=='stats-alert-cpu' for item in s['activities']));event=next(item for item in state['activities'] if item['id']=='stats-alert-cpu');assert event['kind']=='systemStats' and event['value']=='94%',event
   wait(lambda s:s['kind']=='systemStats' and s['rendered'] and s['rendered']['title']=='CPU is busy' and s['rendered']['value']=='94%');time.sleep(.5);subprocess.run(['grim',str(a.output/'closed-shelf-alert.png')],env=e,check=True,timeout=10)
   assert len([item for item in state['activities'] if item['id']=='stats-alert-cpu'])==1,state
   ipc('release');wait(lambda s:not s['monitoring'] and s['watchers']==0);ipc('enable','false');ipc('claim');time.sleep(.2);assert json.loads(ipc('state'))['watchers']==0
   (a.output/'state.json').write_text(json.dumps(state,indent=2)+'\n');text=(a.output/'qml.log').read_text()
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in text,text[-3500:]
   print('PASS actual compiled closed island alert via backend, opt-in, one desktop owner/watcher, duplicate-claim protection and release; private accelerated clock only')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
