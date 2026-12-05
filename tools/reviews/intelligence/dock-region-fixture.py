"""Native dock glass lifecycle in the private compositor, using protocol masks."""
import os,json,subprocess,time,shutil
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);root=r/'dock-region';root.mkdir();repo=Path(__file__).resolve().parents[3]
# Reuse the exact region and recovery block generated for the production dock.
source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent/'tahoedock/TahoeDockSurface.qml';text=source.read_text();a=text.index('  BackgroundEffect.blurRegion:dockBlurRegion');b=text.index("  WlrLayershell.namespace:",a);region=text[a:b].replace('target:Hyprland','target:hyprlandFixture')
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
ShellRoot{
 id:root;property int nativeProbeAttempts:0
 QtObject{id:hyprlandFixture;signal rawEvent(var event)}
 QtObject{id:dockGlassPresence;property bool present:true}
 Timer{id:dockNativeRetry;interval:1}
 IpcHandler{target:'regionqa';function cycle(value:bool):void{dockGlassPresence.present=value}function remap(value:bool):void{dock.visible=value}function repair():void{dock.republishGlassRegion()}function lose():void{dock.BackgroundEffect.blurRegion=null}}
 PanelWindow{id:dock;anchors{bottom:true;left:true;right:true}implicitHeight:160;exclusiveZone:-1;color:'transparent'
'''+region+'''
 WlrLayershell.namespace:'quickshell:dock';WlrLayershell.layer:WlrLayer.Top
 Rectangle{id:plate;visible:dockGlassPresence.present;x:(dock.width-width)/2;y:70;width:600;height:80;radius:24;color:'#08000000'
 transform:Translate{id:dockSlide;x:0;y:0}
 Timer{interval:30;running:true;repeat:true;property bool alternate:false;onTriggered:{alternate=!alternate;plate.color=alternate?'#09000000':'#08000000'}}
 Row{anchors.centerIn:parent;spacing:14;Repeater{model:6;Rectangle{width:44;height:44;radius:9;color:'#5078bb'}}}}
 }
}
''')
e=dict(os.environ);qs=e['QUICKINTOSH_TEST_QS'];log=r/'dock-region.log';process=subprocess.Popen([qs,'-p',str(root),'--no-duplicate'],env=e,stdout=log.open('w'),stderr=subprocess.STDOUT)
def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=e,text=True,timeout=5)
def ipc(action,*args):subprocess.run([qs,'-p',str(root),'ipc','call','regionqa',action,*args],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)
def draws():return sum(m['layerGlassDraws'] for m in json.loads(ctl('-j','hyprglass','stats'))['monitors'])
def verify():
 before=draws();time.sleep(.35);subprocess.run(['grim',str(r/'dock-native-glass.png')],env=e,check=True,timeout=5);time.sleep(.1);assert draws()>before,'Native layer glass did not render: '+ctl('-j','hyprglass','status')
try:
 end=time.monotonic()+10
 while 'Configuration Loaded' not in log.read_text() and time.monotonic()<end:
  assert process.poll() is None,log.read_text();time.sleep(.1)
 assert 'Configuration Loaded' in log.read_text(),log.read_text()
 config=r/'hyprland.lua';config.write_text(config.read_text()+'\nhl.plugin.hyprglass.layer("quickshell:dock",{mask_mode="region",live_resample=true})\n')
 ctl('reload');time.sleep(.5);verify()
 ipc('lose');time.sleep(.15);before=draws();subprocess.run(['grim',str(r/'dock-region-lost.png')],env=e,check=True,timeout=5);time.sleep(.1);assert draws()==before,'Missing region must reproduce lost native glass'
 ipc('repair');verify()
 for _ in range(10):
  ipc('cycle','false');time.sleep(.04);ipc('cycle','true');verify()
 for _ in range(3):
  ipc('remap','false');time.sleep(.1);ipc('remap','true');verify()
 assert process.poll() is None,log.read_text()
 print('PASS native dock region: reproduced loss with missing protocol region; republish recovers; 10 visibility and 3 surface remaps keep rendering glass',flush=True)
finally:process.terminate();process.wait(timeout=5)
