"""Private-compositor visual/data and opening regression for unchanged CC queries."""
from pathlib import Path
import json,os,signal,subprocess,tempfile,time
from PIL import Image,ImageChops
assert os.environ.get('QI_PRIVATE_MEMORY_TEST')=='1'
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user'), 'Private runtime required'
assert not os.environ.get('WAYLAND_DISPLAY','').startswith('/'), 'Private relative Wayland socket required'
qs=os.environ['QI_TEST_QS'];out=Path(os.environ['QI_MEMORY_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
report={};trials=[]
sources={'baseline':Path(os.environ['QI_MEMORY_BASE']),'candidate':Path(os.environ['QI_MEMORY_CANDIDATE'])}
for phase in os.environ.get('QI_PHASE_ORDER','baseline,candidate').split(','):
 source=sources[phase]
 with tempfile.TemporaryDirectory(prefix='qi-cc-visual-') as tmp:
  root=Path(tmp)
  for p in source.iterdir():
   if p.name!='shell.qml':(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
  for rel in ['ui','ui/topbar','ui/topbar/statusarea','ui/topbar/statusarea/controlcenter']:
   p=root/rel;p.unlink();p.mkdir()
   for child in (source/rel).iterdir():(p/child.name).symlink_to(child,target_is_directory=child.is_dir())
  p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';text=p.read_text();p.unlink();text=text.replace('    property real panelVisibility: 0','''    property real panelVisibility: 0
    property double testOpenedAt:0
    property real testOpeningMs:0
    Connections{target:root;function onOpenedChanged(){if(root.opened){root.testOpeningMs=0;root.testOpenedAt=Date.now()}}}
    FrameAnimation{running:root.opened && root.testOpenedAt>0;onTriggered:if(root.panelVisibility>=.999){root.testOpeningMs=Date.now()-root.testOpenedAt;root.testOpenedAt=0}}''',1)
  text=text.replace('id: ccWindow', '''id: ccWindow
                IpcHandler{target:'ccFrame'
                 function state():string{return JSON.stringify({settled:!root._ccAnimating,progress:root.panelVisibility,openingMs:root.testOpeningMs,width:ccContent.width,height:ccContent.height,title:root.musicTitle,artist:root.musicArtist,playing:root.musicPlaying,art:root.musicArt,wifi:NetworkManager.wifiEnabled,ssid:NetworkManager.active?.ssid || ''})}
                 function save(path:string):void{ccContent.grabToImage(image=>image.saveToFile(path))}
                }''',1);p.write_text(text)
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.ui.topbar.statusarea.controlcenter
import qs.services
ShellRoot{ControlCenter{id:cc;opened:true}IpcHandler{target:'ccTest';function setPanelExpanded(value:bool):void{cc.opened=value} function edit(value:bool):void{ControlCatalog.galleryOpen=value} function lifetime():string{return JSON.stringify({opened:cc.opened,active:cc._ccLoaderActive,animating:cc._ccAnimating || false,gallery:ControlCatalog.galleryOpen})}}}
''')
  bin=root/'bin';bin.mkdir()
  nm=bin/'nmcli';nm.write_text('''#!/bin/sh
case "$*" in
 'radio wifi') printf 'enabled';;
 '-t -f DEVICE,TYPE,STATE,CONNECTION device status') printf 'wlan0:wifi:connected:Test Network';;
 '-g ACTIVE,SIGNAL,FREQ,SSID,BSSID,SECURITY d w') printf 'yes:95:5180 MHz:Test Network:00\\:11:WPA2';;
esac
''');nm.chmod(0o755)
  env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',PATH=str(bin)+':'+os.environ['PATH']);env.pop('DISPLAY',None)
  if os.environ.get('QI_NATIVE_'+phase.upper()):
   env['QML_IMPORT_PATH']=os.environ['QI_NATIVE_'+phase.upper()]+'/lib/qt-6/qml:'+env.get('QML_IMPORT_PATH','')
  log=(out/(phase+'-visual.log')).open('w');app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(target,method,*args):
   assert app.poll() is None,(out/(phase+'-visual.log')).read_text()
   r=subprocess.run([qs,'-p',tmp,'ipc','call',target,method,*args],env=env,capture_output=True,text=True,timeout=10)
   if r.returncode:raise RuntimeError(r.stdout+r.stderr)
   return r.stdout
  def ready(opening=False):
   for _ in range(150):
    try:
     state=json.loads(call('ccFrame','state'))
     if (not opening or state['openingMs']>0) and state['settled'] and state['progress']>=.999 and state['title']=='Not Playing' and state['wifi'] and state['ssid']=='Test Network':return state
    except (RuntimeError,ValueError):pass
    time.sleep(.04)
   raise RuntimeError('CC not ready '+str(state)+(out/(phase+'-visual.log')).read_text()[-2000:])
  def picture(path):
   path.unlink(missing_ok=True);call('ccFrame','save',str(path))
   for _ in range(100):
    if path.exists():
     try:
      with Image.open(path) as im:return im.convert('RGBA')
     except OSError:pass
    time.sleep(.03)
   raise RuntimeError('No image')
  def capture(name):
   if os.environ.get('QI_VISUAL_SETTLE_SECONDS'):time.sleep(float(os.environ['QI_VISUAL_SETTLE_SECONDS']))
   path=out/(phase+'-'+name+'.png');last=picture(path)
   # Icons of a window just created fade in: wait until nothing moves.
   for _ in range(40):
    time.sleep(.1);now=picture(path)
    if now.tobytes()==last.tobytes():return
    last=now
   raise RuntimeError('Never still')
  try:
   initial=ready();time.sleep(.4);capture('initial');times=[];qtTimes=[]
   for i in range(4):
    call('ccTest','setPanelExpanded','false');time.sleep(.3);start=time.monotonic();call('ccTest','setPanelExpanded','true');state=ready(True);times.append((time.monotonic()-start)*1000);qtTimes.append(state['openingMs']);capture('reopen-'+str(i))
   if phase=='candidate' and os.environ.get('QI_CONTROL_LIFETIME_REVIEW')=='1':
    call('ccTest','edit','true');call('ccTest','setPanelExpanded','false');time.sleep(.04)
    life=json.loads(call('ccTest','lifetime'))
    if life['animating']:assert life['gallery'] and life['active'],life
    call('ccTest','setPanelExpanded','true');time.sleep(.1)
    life=json.loads(call('ccTest','lifetime'));assert life['opened'] and life['active'],life
    call('ccTest','setPanelExpanded','false');time.sleep(.6)
    life=json.loads(call('ccTest','lifetime'));assert not life['active'] and not life['animating'] and not life['gallery'],life
    (out/'control-center-lifetime.json').write_text(json.dumps(life,indent=2))
    call('ccTest','setPanelExpanded','true');ready(True)
   report[phase]={'state':ready(),'openingReadyWallMs':times,'openingQtMs':qtTimes};trials.append({'phase':phase,'openingQtMs':qtTimes})
   (out/'visual-trials.json').write_text(json.dumps(trials,indent=2))
  finally:
   if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=10)
   log.close()
a=dict(report['baseline']['state']);b=dict(report['candidate']['state']);a.pop('openingMs');b.pop('openingMs');assert a==b,report
for name in ['initial']+['reopen-'+str(i) for i in range(4)]:
 a=Image.open(out/('baseline-'+name+'.png')).convert('RGBA');b=Image.open(out/('candidate-'+name+'.png')).convert('RGBA');assert a.size==b.size
 if os.environ.get('QI_ALLOW_CC_DESIGN_CHANGE')!='1':assert ImageChops.difference(a.convert('RGB'),b.convert('RGB')).getbbox() is None,(name,'RGB mismatch')
 if os.environ.get('QI_ALLOW_CC_DESIGN_CHANGE')!='1':assert ImageChops.difference(a.getchannel('A'),b.getchannel('A')).getbbox() is None,(name,'alpha mismatch')
report['comparedCaptures']=5
report['pixelEquivalenceRequired']=os.environ.get('QI_ALLOW_CC_DESIGN_CHANGE')!='1';report['trials']=trials
(out/'visual-result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
