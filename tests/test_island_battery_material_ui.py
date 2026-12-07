"""Actual UPower changes select the low-battery finish; stale devices stay dimmed."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-review-battery-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  for relative in ['rosa','rosa/overlays']:
   directory=root/relative;original=directory.resolve();directory.unlink();directory.mkdir()
   for item in original.iterdir():(directory/item.name).symlink_to(item,target_is_directory=item.is_dir())
  dashboard=root/'rosa/overlays/IslandDashboard.qml';text=dashboard.read_text();dashboard.unlink();dashboard.write_text(text.replace('    id: panel','    id: panel\n    readonly property var qaMaterial:({red:body.color.r,green:body.color.g,blue:body.color.b,alpha:body.color.a})',1))
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 function find(item,predicate){if(!item)return null;if(predicate(item))return item;for(const child of item.children || []){const hit=find(child,predicate);if(hit)return hit}return null}
 IpcHandler{target:'batteryQA'
  function state():string{const battery=find(panel.contentItem,item=>item.objectName==='shelf-batteries');return JSON.stringify({present:Power.present,plugged:Power.plugged,percent:Power.percent,saving:ShelfState.lowBatteryMaterial,material:panel.qaMaterial,enabled:IslandConfig.s('shelfLowBatteryBlack'),configured:IslandConfig.s('shelfMaterial'),devices:battery ? battery.shown:null,dimmed:battery ? !!find(battery,item=>item.modelData?.id==='stale' && item.opacity===.4):false})}
  function saving(on:bool):void{IslandConfig.setStyle('shelfLowBatteryBlack',on)}
  function batteryView():bool{panel.detailWidget='batteries';panel.selectPage(13);const item=find(panel.contentItem,c=>c.objectName==='shelf-batteries');if(!item)return false;item.reviewDevices=[{id:'live',name:'Connected notebook',percent:82,charging:true,connected:true,kind:'laptop'},{id:'stale',name:'Last seen phone',percent:44,charging:false,connected:false,kind:'phone'}];return true}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',GIO_USE_VFS='local');e.pop('DISPLAY',None);processes=[]
  try:
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);processes.append(bus);address=bus.stdout.readline().strip();e.update(DBUS_SYSTEM_BUS_ADDRESS=address,DBUS_SESSION_BUS_ADDRESS=address)
   service=subprocess.Popen(['/nix/store/5rziv4y1hvkimk8d1x20k7afh9p5z1qd-python3-3.14.7-env/bin/python3',str(Path(__file__).parent/'fixtures/upower_service.py')],env=e,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);processes.append(service);assert service.stdout.readline().strip()=='UPOWER_QA_READY'
   with (a.output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f);processes.append(app)
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','batteryQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+18;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-3500:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,KeyError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   def power(percent,plugged,present=True):subprocess.run(['gdbus','call','--system','--dest','org.freedesktop.UPower','--object-path','/org/freedesktop/UPower','--method','org.freedesktop.UPower.SetReviewPower',str(float(percent)),str(plugged).lower(),str(present).lower()],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)
   states={}
   def capture(name):
    time.sleep(.5);states[name]=json.loads(ipc('state'));subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   wait(lambda s:s['saving'] and s['present'] and s['percent']==15);capture('low-battery-black')
   power(16,False);wait(lambda s:not s['saving'] and s['percent']==16);capture('recovered-dynamic')
   power(14,True);wait(lambda s:s['plugged'] and not s['saving']);capture('charging-dynamic')
   power(14,False);wait(lambda s:s['saving']);ipc('saving','false');wait(lambda s:not s['saving']);capture('disabled-dynamic')
   ipc('saving','true');power(0,False,False);wait(lambda s:not s['present'] and not s['saving']);capture('desktop-no-battery')
   end=time.monotonic()+10
   while ipc('batteryView').strip()!='true':assert time.monotonic()<end;time.sleep(.1)
   wait(lambda s:s['devices'] and len(s['devices'])==2 and s['dimmed']);capture('cached-device-dimmed')
   assert all(s['configured']=='dynamic' for s in states.values()),states
   assert states['low-battery-black']['material']=={'red':0,'green':0,'blue':0,'alpha':1},states
   for name in ['recovered-dynamic','charging-dynamic','disabled-dynamic','desktop-no-battery']:assert states[name]['material']['alpha']<.02,(name,states[name])
   log=(a.output/'qml.log').read_text()
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in log,log[-3500:]
   (a.output/'states.json').write_text(json.dumps(states,indent=2)+'\n');print('PASS real private UPower low/recovery/charging/disabled/desktop states; chosen material preserved; cached disconnected device remains dimmed')
  finally:
   for proc in reversed(processes):
    if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
if __name__=='__main__':main()
