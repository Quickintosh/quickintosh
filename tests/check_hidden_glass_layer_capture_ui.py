"""Transparent shell layers must not turn into full-width blur bands on export."""
from pathlib import Path
import argparse,json,os,signal,subprocess,time
from PIL import Image,ImageChops,ImageStat
p=argparse.ArgumentParser();p.add_argument('--before',required=True);p.add_argument('--after',required=True);p.add_argument('--qs',required=True);p.add_argument('--animator');p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user')
assert a.config.resolve().is_relative_to('/tmp'),'Private config required'
a.output.mkdir(parents=True,exist_ok=True);root=Path(os.environ['HOME'])/'empty-glass-layer';root.mkdir(exist_ok=True)
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
ShellRoot{
 id:qa;property bool topEdge:false;property bool plate:false;property bool alternate:false
 PanelWindow{anchors{top:qa.topEdge;bottom:!qa.topEdge;left:true;right:true}implicitHeight:148;exclusiveZone:-1;color:'transparent';WlrLayershell.namespace:'quickshell:dock';WlrLayershell.layer:WlrLayer.Overlay
 Rectangle{visible:qa.plate;anchors.centerIn:parent;width:420;height:80;radius:24;color:'#30ffffff'}}
 FloatingWindow{visible:true;title:'QA Fullscreen';implicitWidth:1280;implicitHeight:720;color:'#2066aa';Grid{columns:64;Repeater{model:64*36;Rectangle{required property int index;width:20;height:20;color:qa.alternate ? '#ee8c24':(index+Math.floor(index/64))%2 ? '#1662cc':'#89d1ed'}}}}
 FloatingWindow{visible:true;title:'QA Private';implicitWidth:400;implicitHeight:200;color:'#e02028'}
 IpcHandler{target:'glassQA';function palette(value:bool):void{qa.alternate=value}function edgeTop(value:bool):void{qa.topEdge=value}function plateVisible(value:bool):void{qa.plate=value}}
}''')
def ctl(*args):
 r=subprocess.run(['hyprctl',*args],capture_output=True,text=True,timeout=10)
 assert r.returncode==0 and 'error' not in r.stdout.lower(),(args,r.stdout,r.stderr)
 return r.stdout.strip()
def ipc(name,value):
 r=subprocess.run([a.qs,'-p',str(root),'ipc','call','glassQA',name,str(value).lower()],capture_output=True,text=True,timeout=5)
 assert r.returncode==0,r.stderr
 time.sleep(.3)
def grab(name):
 file=a.output/(name+'.png');subprocess.run(['grim','-o','QATEST',str(file)],check=True,capture_output=True,timeout=10)
 return Image.open(file).convert('RGB')
# The dock's own glass, as in modules/hyprland-lua/hyprland.lua.
with a.config.open('a') as config:config.write('\nif hl.plugin.hyprglass then hl.plugin.hyprglass.layer("quickshell:dock",{mask_mode="region",live_resample=true}) end\n')
log=(a.output/'fixture.log').open('w');q=subprocess.Popen([a.qs,'-p',str(root)],stdout=log,stderr=log,start_new_session=True)
try:
 for _ in range(80):
  windows={w['title']:w for w in json.loads(ctl('-j','clients'))}
  if 'QA Fullscreen' in windows and 'QA Private' in windows:break
  time.sleep(.1)
 main='address:'+windows['QA Fullscreen']['address'];private='address:'+windows['QA Private']['address']
 ctl('eval','hl.dispatch(hl.dsp.window.move({workspace="special:glass-band",follow=false,window="'+private+'"}));hl.dispatch(hl.dsp.focus({window="'+main+'"}));hl.dispatch(hl.dsp.window.fullscreen({mode="fullscreen",action="set",layout_aware=false,window="'+main+'"}));hl.dispatch(hl.dsp.window.set_prop({prop="no_screen_share",value="1",window="'+private+'"}))')
 result={}
 for phase,plugin in [('before',a.before),('after',a.after)]:
  assert ctl('plugin','load',plugin)=='ok'
  if a.animator:assert ctl('plugin','load',a.animator)=='ok'
  ctl('reload');assert not ctl('configerrors');time.sleep(.5)
  status=json.loads(ctl('-j','hyprglass','status'));assert status['features']['layers']['active'],status
  result[phase]={}
  for edge in ['bottom','top']:
   ipc('edgeTop',edge=='top');ipc('plateVisible',False)
   reference=grab(phase+'-'+edge+'-reference')
   ctl('eval','hl.dispatch(hl.dsp.workspace.toggle_special("glass-band"))');time.sleep(.6)
   image=grab(phase+'-'+edge)
   box=(0,0,1280,148) if edge=='top' else (0,572,1280,720)
   error=sum(ImageStat.Stat(ImageChops.difference(image.crop(box),reference.crop(box))).mean)/3
   red=sum(r>g*1.8 and r>b*1.8 for r,g,b in image.get_flattened_data());assert red<100,'Private content leaked'
   result[phase][edge]=error
   if phase=='before' and a.before!=a.after:assert error>10,('Blur band not reproduced',edge,error)
   else:assert error<1,('Transparent layer still blurs export',edge,error)
   if phase=='after':
    saved=a.config.read_text()
    try:
     for mode in ['contour','alpha']:
      a.config.write_text(saved.replace('mask_mode="region"','mask_mode="'+mode+'"'))
      ctl('reload');time.sleep(.3)
      variant=grab(phase+'-'+edge+'-'+mode)
      difference=sum(ImageStat.Stat(ImageChops.difference(variant.crop(box),reference.crop(box))).mean)/3
      assert difference<1,('Mask fallback created a band',mode,edge,difference)
    finally:
     a.config.write_text(saved);ctl('reload');time.sleep(.3)
    ipc('plateVisible',True);visible=grab(phase+'-'+edge+'-visible')
    outside=(0,box[1],350,box[3])
    assert sum(ImageStat.Stat(ImageChops.difference(visible.crop(outside),reference.crop(outside))).mean)/3<1
    ipc('palette',True);updated=grab(phase+'-'+edge+'-updated')
    center=(500,box[1]+50,780,box[1]+98)
    assert sum(ImageStat.Stat(ImageChops.difference(updated.crop(center),visible.crop(center))).mean)/3>10,'Captured glass stopped updating'
    ipc('palette',False);ipc('plateVisible',False)
   ctl('eval','hl.dispatch(hl.dsp.workspace.toggle_special("glass-band"))');time.sleep(.6)
  if a.animator:assert ctl('plugin','unload',a.animator)=='ok'
  assert ctl('plugin','unload',plugin)=='ok'
 (a.output/'metrics.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
finally:
 if q.poll() is None:os.killpg(q.pid,signal.SIGTERM);q.wait(timeout=5)
 log.close()
