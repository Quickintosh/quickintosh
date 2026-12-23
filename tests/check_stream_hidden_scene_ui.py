"""A protected window must not erase a public special window in monitor capture."""
from pathlib import Path
import argparse,json,os,signal,subprocess,time
from PIL import Image,ImageChops,ImageStat
p=argparse.ArgumentParser();p.add_argument('--plugin',required=True);p.add_argument('--qs',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user')
a.output.mkdir(parents=True,exist_ok=True);fixture=Path(os.environ['HOME'])/'stream-fixture';fixture.mkdir(exist_ok=True)
(fixture/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot{
 PanelWindow{anchors{bottom:true;left:true;right:true}implicitHeight:95;exclusiveZone:-1;color:'#40ffffff';WlrLayershell.namespace:'qa-stream-blur';WlrLayershell.layer:WlrLayer.Overlay}
 FloatingWindow{visible:true;title:'QI Base';implicitWidth:900;implicitHeight:500;color:'#245aaf'}
 FloatingWindow{visible:true;title:'QI Public';implicitWidth:450;implicitHeight:500;color:'#21b54b'}
 FloatingWindow{visible:true;title:'QI Secret';implicitWidth:450;implicitHeight:500;color:'#e02028'}
}''')
def ctl(*args):
 r=subprocess.run(['hyprctl',*args],capture_output=True,text=True,timeout=8)
 assert r.returncode==0 and 'error' not in r.stdout.lower(),(args,r.stdout,r.stderr)
 return r.stdout.strip()
log=(a.output/'fixture.log').open('w');q=subprocess.Popen([a.qs,'-p',str(fixture)],stdout=log,stderr=log,start_new_session=True)
try:
 for _ in range(70):
  windows={w['title']:w for w in json.loads(ctl('-j','clients')) if w['title'].startswith('QI ')}
  if len(windows)==3:break
  time.sleep(.1)
 assert len(windows)==3,windows
 ctl('eval','hl.layer_rule({name="qa-stream-blur",match={namespace="^qa-stream-blur$"},blur=true,ignore_alpha=0.01});hl.config({decoration={blur={enabled=true,size=12,passes=3}}})')
 for title in ['QI Public','QI Secret']:
  ctl('eval','hl.dispatch(hl.dsp.window.move({workspace="special:stream-test",follow=false,window="address:'+windows[title]['address']+'"}))')
 ctl('eval','hl.dispatch(hl.dsp.workspace.toggle_special("stream-test"))');time.sleep(1)
 for index,title in enumerate(['QI Public','QI Secret']):
  address='address:'+windows[title]['address']
  ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window="'+address+'"}));hl.dispatch(hl.dsp.window.resize({x=500,y=500,window="'+address+'"}));hl.dispatch(hl.dsp.window.move({x='+str(80+index*620)+',y=180,window="'+address+'"}))')
 time.sleep(1)

 ctl('eval','hl.dispatch(hl.dsp.window.set_prop({prop="no_screen_share",value="1",window="address:'+windows['QI Secret']['address']+'"}))')
 # Unload/load exactly the production guard; no change to capture contents.
 ctl('plugin','unload',a.plugin)
 for phase in ['before','after']:
  if phase=='after':assert ctl('plugin','load',a.plugin)=='ok'
  time.sleep(.4);subprocess.run(['grim','-o','QATEST',str(a.output/(phase+'.png'))],check=True,timeout=10,capture_output=True)
  im=Image.open(a.output/(phase+'.png')).convert('RGB');pixels=list(im.get_flattened_data())
  green=sum(g>r*1.8 and g>b*1.3 for r,g,b in pixels);red=sum(r>g*1.8 and r>b*1.8 for r,g,b in pixels)
  print(phase,'public-green',green,'protected-red',red,flush=True)
  assert red<100,'Protected content leaked'
  if phase=='after':
   assert green>50000,'Public special window missing from stream'
   status=json.loads(ctl('-j','quickintosh:stream'))
   # Zero where the compositor isolates the copy itself (modules/hyprland-0.57-seethrough.patch).
   assert status['buffers']<=1,status
   (a.output/'metrics.json').write_text(json.dumps(status,indent=2))
   print('ISOLATED_CAPTURE_RESOURCES',status,flush=True)
   # Independent reference: physically move the protected surface away. The
   # stream behind its exclusion must match this same public scene, including
   # the blurred bottom panel, without reusing the protected monitor cache.
   ctl('eval','hl.dispatch(hl.dsp.window.move({workspace=99,follow=false,window="address:'+windows['QI Secret']['address']+'"}))')
   time.sleep(1)
   reference=a.output/'reference.png';subprocess.run(['grim','-o','QATEST',str(reference)],check=True,timeout=10,capture_output=True)
   ref=Image.open(reference).convert('RGB');band=(0,im.height-90,im.width,im.height)
   error=sum(ImageStat.Stat(ImageChops.difference(im.crop(band),ref.crop(band))).mean)/3
   print('BOTTOM_BLUR_REFERENCE_ERROR',error,flush=True)
   assert error<5,('Blur band differs from actual unprotected scene',error)

finally:
 if q.poll() is None:os.killpg(q.pid,signal.SIGTERM);q.wait(timeout=5)
 log.close()
