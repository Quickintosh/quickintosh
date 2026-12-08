"""Verify optical refraction, not just alpha/blur, on the native GTK file manager."""
from pathlib import Path
import argparse,json,os,re,subprocess,tempfile,time
from PIL import Image,ImageChops
from test_native_glass import Api,glass
p=argparse.ArgumentParser(description='Compare real compositor refraction with identical blur on a private native Finder')
for key in ['environment','bundle','output']:p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);bundle=a.bundle;env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
material=next(command.replace('quickintosh-finder','finder-optics-qa') for command in glass.commands(Api,{}).split(';') if 'preset("quickintosh-finder",' in command)

def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=env,text=True,timeout=8)
config=a.environment.resolve().parent/'hyprland.lua';before=config.read_text();assert 'hl.monitor(' in before
with tempfile.TemporaryDirectory(prefix='qi-finder-optics-') as tmp:
 home=Path(tmp);q=home/'background';q.mkdir();(q/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot {PanelWindow{anchors{top:true;bottom:true;left:true;right:true}color:'#20343b';exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background;mask:Region{}
 Grid{anchors.fill:parent;columns:64;spacing:0;Repeater{model:64*36;Rectangle{width:30;height:30;color:Math.floor(index/64)%2===index%2 ? '#cfdbe1':'#173f55'}}}
}}''')
 e=dict(env,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_DATA_HOME=tmp+'/.data',XDG_CACHE_HOME=tmp+'/.cache',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',GSETTINGS_BACKEND='memory',GIO_USE_VFS='local',GDK_BACKEND='wayland',GSK_RENDERER='gl',GTK_THEME='MacTahoe-Dark',GTK_A11Y='none');e.pop('DISPLAY',None)
 bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();bg=app=None
 try:
  with (out/'profile.log').open('w') as log:subprocess.run([str(bundle/'runtime/bin/quickintosh-desktop-profile'),'enter'],env=e,stdout=log,stderr=log,check=True)
  with (out/'bg.log').open('w') as log:bg=subprocess.Popen([env['QUICKINTOSH_TEST_QS'],'-p',str(q)],env=e,stdout=log,stderr=log)
  folder=home/'Files';folder.mkdir();(folder/'Example').mkdir()
  with (out/'finder.log').open('w') as log:app=subprocess.Popen([str(bundle/'runtime/bin/quickintosh-finder'),str(folder)],env=e,stdout=log,stderr=log)
  for _ in range(150):
   clients=json.loads(ctl('clients','-j'));w=next((c for c in clients if 'nautilus' in c.get('class','').lower()),None)
   if w:break
   time.sleep(.1)
  assert w;time.sleep(.5);assert bg.poll() is None,(out/'bg.log').read_text();sel=json.dumps('address:'+w['address']);ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+sel+'}));hl.dispatch(hl.dsp.window.resize({x=1000,y=700,window='+sel+'}));hl.dispatch(hl.dsp.window.move({x=360,y=160,window='+sel+'}))');time.sleep(1)
  (out/'stats-before.txt').write_text(ctl('hyprglass','stats'))
  for name,enabled,strength in [('disabled',False,0),('flat',True,0),('refracted',True,2)]:
   config.write_text(before+'\n'+material.replace('["refraction_strength"]=2.0','["refraction_strength"]='+str(strength))+'\n')
   ctl('reload');time.sleep(.5)
   ctl('eval','hl.dispatch(hl.dsp.window.tag({tag="+hyprglass_preset_finder-optics-qa",window='+sel+'}));hl.dispatch(hl.dsp.window.tag({tag="'+('-' if enabled else '+')+'hyprglass_disabled",window='+sel+'}))')
   time.sleep(.5);subprocess.run(['grim',str(out/(name+'.png'))],env=env,check=True)
  (out/'stats-after.txt').write_text(ctl('hyprglass','stats'));w=next(c for c in json.loads(ctl('clients','-j')) if c['address']==w['address']);(out/'window.json').write_text(json.dumps(w,indent=2))
  box=(*w['at'],w['at'][0]+w['size'][0],w['at'][1]+w['size'][1]);images={name:Image.open(out/(name+'.png')).convert('RGB').crop(box) for name in ['disabled','flat','refracted']}
  for name,im in images.items():im.save(out/(name+'-crop.png'))
  diff=ImageChops.difference(images['flat'],images['refracted']);diff.save(out/'optical-difference.png');bbox=diff.getbbox();assert bbox and bbox[0]>=6 and bbox[1]>=6 and bbox[2]<=245 and bbox[3]<=694,bbox
  assert diff.crop((251,0,1000,700)).getbbox() is None,'Opaque file area changed'
  assert ImageChops.difference(images['disabled'],images['flat']).getbbox(),'Compositor glass never activated'
  (out/'result.json').write_text(json.dumps({'opticalDifference':bbox,'opaqueFilePixelsUnchanged':True,'sameBlur':True,'material':material},indent=2));print('PASS native Finder: actual refraction changes translucent pane with identical blur, preserving opaque files/frame')
 finally:
  config.write_text(before);ctl('reload')
  for proc in [app,bg,bus]:
   if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
