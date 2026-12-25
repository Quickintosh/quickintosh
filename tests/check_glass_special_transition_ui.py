"""Compare real native scratchpad frames in a private compositor only."""
from pathlib import Path
import argparse,json,os,signal,subprocess,time
from PIL import Image,ImageChops,ImageStat
p=argparse.ArgumentParser();p.add_argument('--before',required=True);p.add_argument('--after',required=True);p.add_argument('--qs',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
runtime=Path(os.environ['XDG_RUNTIME_DIR']).resolve()
assert not runtime.is_relative_to('/run/user'),'Private compositor required'
a.output.mkdir(parents=True,exist_ok=True)
root=Path(os.environ['HOME'])/'special-fixture';root.mkdir(exist_ok=True)
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot{
 PanelWindow{anchors{top:true;bottom:true;left:true;right:true}exclusiveZone:-1;color:'#285a83';WlrLayershell.namespace:'qa-background';WlrLayershell.layer:WlrLayer.Background;WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
  Repeater{model:20;Rectangle{required property int index;x:index*100;y:0;width:50;height:parent.height;color:index%2 ? '#dc9b53':'#62b5a2'}}}
 FloatingWindow{visible:true;title:'QI behind glass';implicitWidth:1100;implicitHeight:650;color:'#c34960'}
 FloatingWindow{visible:true;title:'QI special glass';implicitWidth:650;implicitHeight:500;color:'#18000000';Text{anchors.centerIn:parent;text:'Special workspace';font.pixelSize:26;color:'white'}}
}''')
def ctl(*args):
 r=subprocess.run(['hyprctl',*args],capture_output=True,text=True,timeout=8)
 assert r.returncode==0,(args,r.stdout,r.stderr)
 assert 'error' not in r.stdout.lower(),r.stdout
 return r.stdout.strip()
def lua(s):return ctl('eval',s)
def stats():return json.loads(ctl('-j','hyprglass','stats'))['monitors'][0]
log=(a.output/'fixture.log').open('w');proc=subprocess.Popen([a.qs,'-p',str(root)],stdout=log,stderr=log,start_new_session=True)
try:
 for _ in range(70):
  clients=json.loads(ctl('-j','clients'));w=next((w for w in clients if w['title']=='QI special glass'),None)
  if w:break
  time.sleep(.1)
 assert w,'Fixture did not map'
 lua('hl.window_rule({name="qa-no-backdrop-glass",match={title="^QI behind glass$"},tag="+hyprglass_disabled"})')
 lua('hl.dispatch(hl.dsp.window.move({workspace="special:qa-glass",follow=false,window="address:'+w['address']+'"}))')
 results={}
 for phase,plugin in [('before',a.before),('after',a.after)]:
  assert ctl('plugin','load',plugin)=='ok'
  lua('hl.plugin.hyprglass.config({enabled=true,default_preset="pomme",windows={background_cache=false,live_resample=true,live_resample_fps=0},layers={enabled=false}})')
  lua('hl.animation({leaf="specialWorkspace",enabled=true,speed=8,bezier="linear",style="slide"})')
  time.sleep(.3)
  draws=[]
  for roundtrip in range(3):
   for direction in ['open','close']:
    ctl('hyprglass','stats','reset')
    lua('hl.dispatch(hl.dsp.workspace.toggle_special("qa-glass"))')
    time.sleep(.24);draws.append(stats()['windowGlassDraws'])
    subprocess.run(['grim','-l','1',str(a.output/f'{phase}-{roundtrip}-{direction}.png')],check=True,timeout=8,capture_output=True)
    time.sleep(1.1)
  results[phase]={'midTransitionGlassDraws':draws}
  if phase=='after' and os.environ.get('QI_TEST_HYPR_CONFIG'):
   config=Path(os.environ['QI_TEST_HYPR_CONFIG']);saved=config.read_text()
   try:
    lua('hl.dispatch(hl.dsp.workspace.toggle_special("qa-glass"))');time.sleep(1.1)
    for xray in [False,True]:
     config.write_text(saved+'\nif hl.plugin.hyprglass then hl.plugin.hyprglass.preset("qa-source",{inherits="pomme",xray='+str(xray).lower()+'});hl.plugin.hyprglass.config({enabled=true,default_preset="qa-source"}) end\n')
     ctl('reload');time.sleep(1)
     subprocess.run(['grim','-l','1',str(a.output/('wallpaper.png' if xray else 'windows-behind.png'))],check=True,timeout=8,capture_output=True)
   finally:
    config.write_text(saved);ctl('reload')
   lua('hl.dispatch(hl.dsp.workspace.toggle_special("qa-glass"))');time.sleep(1.1)
  assert ctl('plugin','unload',plugin)=='ok'
 differences=[]
 for direction in ['open','close']:
  before=Image.open(a.output/f'before-2-{direction}.png').convert('RGB')
  after=Image.open(a.output/f'after-2-{direction}.png').convert('RGB')
  differences.append(sum(ImageStat.Stat(ImageChops.difference(before,after)).mean)/3)
 results['meanFrameDifference']=differences
 assert min(results['after']['midTransitionGlassDraws'])>0,('The glass was not drawn in the transition',results)
 # Only an older plugin has frames without the glass to compare with.
 if Path(a.before).resolve()!=Path(a.after).resolve():assert min(differences)>0.5,('No visible material restored in transition',differences)
 (a.output/'metrics.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
finally:
 if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=5)
 log.close()
