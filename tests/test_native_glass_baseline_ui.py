"""Commit the island alpha baseline over a legacy contour rule on private Hyprland."""
from pathlib import Path
import argparse,importlib.util,json,os,signal,subprocess,tempfile,time,types
from PIL import Image,ImageChops,ImageStat

def lua(value):
 if isinstance(value,dict):return '{'+','.join('['+json.dumps(k)+']='+lua(v) for k,v in value.items())+'}'
 if isinstance(value,bool):return 'true' if value else 'false'
 return json.dumps(value)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--policy',type=Path,default=Path(__file__).resolve().parents[1]/'shell/src/settingsapp/native_glass.py');a=p.parse_args()
 env=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True);env.pop('DISPLAY',None)
 spec=importlib.util.spec_from_file_location('baseline',a.policy);glass=importlib.util.module_from_spec(spec);spec.loader.exec_module(glass)
 config=Path(env['QUICKINTOSH_TEST_CONFIG']);original=config.read_text();process=None
 def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=env,text=True,stderr=subprocess.STDOUT,timeout=10)
 with tempfile.TemporaryDirectory(prefix='qi-glass-baseline-') as tmp:
  root=Path(tmp);state=root/'state';state.mkdir();include=state/'native-glass-config.lua'
  api=types.SimpleNamespace(STATE=state,os=types.SimpleNamespace(environ=env),lua=lua,run=lambda args:ctl(*args[1:]),write_json=lambda path,value:path.write_text(json.dumps(value)))
  baseline=glass.commands(api,{})
  assert baseline and '"mask_mode"]="alpha"' in baseline
  target=next(part for part in baseline.split(';') if 'layer("quickintosh-island-dashboard"' in part)
  legacy=baseline.replace(target,target.replace('"mask_mode"]="alpha"','"mask_mode"]="contour"').replace('"mask_threshold"]=0.004','"mask_threshold"]=0.18'))
  snippet='\n-- native-baseline-qa\nhl.plugin.hyprglass.config({enabled=true,layers={enabled=true,force_live_resample=false}})\n'+legacy+'\nlocal f=io.open('+json.dumps(str(include))+',"r");if f then f:close();dofile('+json.dumps(str(include))+') end\n'
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot {
 PanelWindow{anchors{top:true;bottom:true;left:true;right:true}exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background;color:'#071b34'
  Rectangle{anchors.left:parent.left;anchors.top:parent.top;anchors.bottom:parent.bottom;width:parent.width/2;color:'#f0f0f0'}
 }
 PanelWindow{anchors.top:true;implicitWidth:500;implicitHeight:220;exclusiveZone:-1;WlrLayershell.layer:WlrLayer.Overlay;WlrLayershell.namespace:'quickintosh-island-dashboard';color:'#20000000'}
}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
  try:
   config.write_text(original+snippet);ctl('reload');assert not ctl('configerrors').strip()
   with (a.output/'qml.log').open('w') as f:process=subprocess.Popen([env['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=env,stdout=f,stderr=f,start_new_session=True)
   time.sleep(2);assert process.poll() is None,(a.output/'qml.log').read_text()
   def capture(name):
    ctl('dismissnotify');time.sleep(.8);path=a.output/(name+'.png');subprocess.run(['grim',str(path)],env=env,check=True,timeout=15);return Image.open(path).convert('RGB')
   before=capture('legacy-contour')
   glass.apply(api,{})
   assert include.is_file() and '"mask_feather"]=0.004' in include.read_text()
   after=capture('default-alpha')
   stats=json.loads(ctl('-j','hyprglass','stats'));assert sum(m['layerGlassDraws'] for m in stats['monitors'])>0,stats
   width=before.width;box=(width//2-250,0,width//2+250,220)
   changed=sum(ImageStat.Stat(ImageChops.difference(before.crop(box),after.crop(box))).mean)/3
   assert changed>1,changed
   ctl('reload');assert not ctl('configerrors').strip();again=capture('alpha-after-reload')
   repeat=sum(ImageStat.Stat(ImageChops.difference(after.crop(box),again.crop(box))).mean)/3;assert repeat<2,repeat
   metadata=state/'native-glass-runtime.json';assert not metadata.exists(),'Baseline must not pretend user overrides exist'
   (a.output/'result.json').write_text(json.dumps({'pixelChange':changed,'reloadDifference':repeat,'layerDraws':sum(m['layerGlassDraws'] for m in stats['monitors']),'include':include.read_text()},indent=2)+'\n')
   print('PASS empty-preference baseline changes actual alpha material over legacy contour, persists after reload, preserves uncustomized metadata')
  finally:
   if process and process.poll() is None:os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
   config.write_text(original);ctl('reload')
if __name__=='__main__':main()
