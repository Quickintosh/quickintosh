"""Prove optical refraction independently of alpha or blur in the actual island."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image,ImageChops,ImageStat
from test_native_glass import Api,glass
p=argparse.ArgumentParser(description='Compare island compositor optics with identical blur on a private compositor')
for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);source=a.source;env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-');config=a.environment.resolve().parent/'hyprland.lua';before=config.read_text();assert 'hl.monitor(' in before
baseline=glass.commands(Api,{}).split(';');preset=next(command for command in baseline if 'preset("quickintosh-island",' in command);layer=next(command for command in baseline if 'layer("quickintosh-island-dashboard",' in command)

def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=env,text=True,timeout=8)
with tempfile.TemporaryDirectory(prefix='qi-island-optics-') as tmp:
 home=Path(tmp)
 for item in source.iterdir():
  if item.name!='shell.qml':(home/item.name).symlink_to(item)
 (home/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 PanelWindow{anchors{top:true;bottom:true;left:true;right:true}color:'#20343b';exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background;mask:Region{}
 Grid{anchors.fill:parent;columns:64;spacing:0;Repeater{model:64*36;Rectangle{width:30;height:30;color:Math.floor(index/64)%2===index%2 ? '#cfdbe1':'#173f55'}}}
 }
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:{SettingsPreferences.accessibility.reduceMotion=true;IslandConfig.setStyle('shelfLowBatteryBlack',false);IslandConfig.setStyle('shelfWidth',850);['media','calendar','weather','none'].forEach((key,i)=>IslandConfig.setStyle('shelfSlot'+(i+1),key));panel.selectPage(0)}
 IpcHandler{target:'islandOpticsQA';function state():string{return JSON.stringify({w:panel.width,h:panel.height})}}
}''')
 e=dict(env,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None);qs=e['QUICKINTOSH_TEST_QS'];app=None
 try:
  with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=log,stderr=log)
  for _ in range(100):
   p=subprocess.run([qs,'-p',tmp,'ipc','call','islandOpticsQA','state'],env=e,text=True,capture_output=True)
   if p.returncode==0:break
   assert app.poll() is None,(out/'qml.log').read_text();time.sleep(.1)
  time.sleep(1)
  for name,enabled,strength in [('disabled',False,0),('flat',True,0),('refracted',True,2)]:
   adjusted=preset.replace('preset("quickintosh-island",{','preset("quickintosh-island",{["refraction_strength"]='+str(strength)+',')
   config.write_text(before+'\n'+adjusted+'\n'+layer.replace(',{',',{["exclude"]='+str(not enabled).lower()+',')+'\n');ctl('reload');time.sleep(.7);subprocess.run(['grim',str(out/(name+'.png'))],env=env,check=True)
  (out/'stats.txt').write_text(ctl('hyprglass','stats'));images={name:Image.open(out/(name+'.png')).convert('RGB') for name in ['disabled','flat','refracted']};diff=ImageChops.difference(images['flat'],images['refracted']);diff.save(out/'optical-difference.png');bbox=diff.getbbox();assert bbox,'No optical refraction difference'
  assert ImageChops.difference(images['disabled'],images['flat']).getbbox(),'Native island glass did not activate'
  assert diff.crop((0,400,diff.width,diff.height)).getbbox() is None,'Glass leaked below the island'
  (out/'result.json').write_text(json.dumps({'opticalDifference':bbox,'meanDifference':ImageStat.Stat(diff).mean,'sameBlur':True,'material':preset,'layer':layer},indent=2));print('PASS actual island: compositor refraction changes pixels with identical blur and remains within island/nav bounds')
 finally:
  config.write_text(before);ctl('reload')
  if app and app.poll() is None:app.terminate();app.wait(timeout=5)
