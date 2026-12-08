"""Verify optical refraction, not just alpha/blur, on the native GTK file manager."""
from pathlib import Path
import argparse,json,os,re,subprocess,tempfile,time
from PIL import Image,ImageChops
from test_native_glass import Api,glass
p=argparse.ArgumentParser(description='Compare real compositor refraction with identical blur on a private native Finder')
for key in ['environment','bundle','output']:p.add_argument('--'+key,type=Path,required=True)
p.add_argument('--text-background',action='store_true',help='Compare text bleed before/after the dedicated frosted material')
a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);bundle=a.bundle;env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
material=next(command.replace('quickintosh-finder','finder-optics-qa') for command in glass.commands(Api,{}).split(';') if 'preset("quickintosh-finder",' in command)

def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=env,text=True,timeout=8)
config=a.environment.resolve().parent/'hyprland.lua';before=config.read_text();assert 'hl.monitor(' in before
with tempfile.TemporaryDirectory(prefix='qi-finder-optics-') as tmp:
 home=Path(tmp);q=home/'background';q.mkdir();background='''import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot {PanelWindow{anchors{top:true;bottom:true;left:true;right:true}color:'#20343b';exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background;mask:Region{}
 Grid{anchors.fill:parent;columns:64;spacing:0;Repeater{model:64*36;Rectangle{width:30;height:30;color:Math.floor(index/64)%2===index%2 ? '#cfdbe1':'#173f55'}}}
}}'''
 if a.text_background:background=background.replace("Grid{anchors.fill:parent;columns:64;spacing:0;Repeater{model:64*36;Rectangle{width:30;height:30;color:Math.floor(index/64)%2===index%2 ? '#cfdbe1':'#173f55'}}}","Row{anchors.fill:parent;Repeater{model:['#101820','#e8e8e8'];Rectangle{id:half;required property string modelData;width:800;height:1080;color:modelData;Column{anchors.fill:parent;spacing:7;Repeater{model:40;Text{text:'Terminal background content repeated abcdefgh 0123456789 '+index;font.family:'monospace';font.pixelSize:14;color:half.modelData==='#101820' ? '#eeeeee':'#202020'}}}}}}")
 (q/'shell.qml').write_text(background)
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
  if a.text_background:
   import statistics
   metrics=[]
   for label,x,width,height in [('dark',360,1000,700),('light',850,1000,700),('resized',360,900,620)]:
    ctl('eval','hl.dispatch(hl.dsp.window.resize({x='+str(width)+',y='+str(height)+',window='+sel+'}))')
    pair={};rough={}
    for name,blur in [('legacy',.65),('current',1.8)]:
     config.write_text(before+'\n'+material.replace('["blur_strength"]=1.8','["blur_strength"]='+str(blur))+'\n');ctl('reload');time.sleep(.3)
     ctl('eval','hl.dispatch(hl.dsp.window.tag({tag="+hyprglass_preset_finder-optics-qa",window='+sel+'}))')
     # Blur is cached by background geometry. Invalidate the sample, rather
     # than claiming a config reload alone produced a meaningful comparison.
     ctl('eval','hl.dispatch(hl.dsp.window.move({x='+str(x+1)+',y=160,window='+sel+'}))');time.sleep(.15)
     ctl('eval','hl.dispatch(hl.dsp.window.move({x='+str(x)+',y=160,window='+sel+'}))');time.sleep(.4)
     path=out/(label+'-'+name+'.png');subprocess.run(['grim',str(path)],env=env,check=True)
     w=next(c for c in json.loads(ctl('clients','-j')) if c['address']==w['address']);wx,wy=w['at'];im=Image.open(path).convert('RGB').crop((wx,wy,wx+w['size'][0],wy+w['size'][1]));pair[name]=im;im.save(out/(label+'-'+name+'-crop.png'))
     rows=[statistics.mean(sum(im.getpixel((px,py)))/3 for px in range(24,100)) for py in range(260,height-50)]
     rough[name]=statistics.mean(abs(rows[i+1]-rows[i]) for i in range(len(rows)-1))
    assert rough['legacy']>.5 and rough['current']<rough['legacy']*.1,(label,rough)
    assert ImageChops.difference(pair['legacy'],pair['current']).crop((251,0,width,height)).getbbox() is None,'Opaque file area changed'
    metrics.append(dict(case=label,variation=rough,paneMean=statistics.mean(sum(pair['current'].getpixel((50,py)))/3 for py in range(260,height-50))))
   assert abs(metrics[0]['paneMean']-metrics[1]['paneMean'])>20,metrics
   (out/'result.json').write_text(json.dumps(metrics,indent=2));print('PASS actual frosted Finder: >90% less text-row bleed on light/dark and resized backgrounds, transparent color response and unchanged opaque files')
  for name,enabled,strength in ([] if a.text_background else [('disabled',False,0),('flat',True,0),('refracted',True,2)]):
   config.write_text(before+'\n'+material.replace('["refraction_strength"]=2.0','["refraction_strength"]='+str(strength))+'\n')
   ctl('reload');time.sleep(.5)
   ctl('eval','hl.dispatch(hl.dsp.window.tag({tag="+hyprglass_preset_finder-optics-qa",window='+sel+'}));hl.dispatch(hl.dsp.window.tag({tag="'+('-' if enabled else '+')+'hyprglass_disabled",window='+sel+'}))')
   time.sleep(.5);subprocess.run(['grim',str(out/(name+'.png'))],env=env,check=True)
  (out/'stats-after.txt').write_text(ctl('hyprglass','stats'));w=next(c for c in json.loads(ctl('clients','-j')) if c['address']==w['address']);(out/'window.json').write_text(json.dumps(w,indent=2))
  if a.text_background:raise SystemExit(0)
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
