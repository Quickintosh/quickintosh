"""Exercise the desktop input holes with real pointer events in private Sway."""
import json,os,shutil,subprocess,time
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);repo=Path(__file__).resolve().parents[3];root=r/'desktop-input';root.mkdir();(root/'components/glass').mkdir(parents=True)
for file in ['DesktopInputMask.qml','DesktopInputGeometry.js']:shutil.copyfile(repo/'modules/quickintosh/finder-menus'/file,root/file)
(root/'components/glass/qmldir').write_text('module qs.components.glass\nsingleton GlassTracker GlassTracker.qml\n')
monitor=json.loads(subprocess.check_output(['hyprctl','-j','monitors'],text=True))[0];monitor['specialWorkspace']={'id':-99,'name':'special:D'};monitor['activeWorkspace']={'id':1}
(root/'components/glass/GlassTracker.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property var monitorSnapshots:'+json.dumps([monitor])+';property var clientsSnapshot:[{mapped:true,workspace:{id:1},at:[100,50],size:[1100,800]}]}')
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import qs.components.glass
ShellRoot{
 id:root;property int desktopClicks:0
 IpcHandler{target:'maskqa';function status():string{return JSON.stringify({clicks:root.desktopClicks,holes:inputMask.regions.length,w:inputMask.width,h:inputMask.height,windowW:desk.width,windowH:desk.height})}function clear(){GlassTracker.clientsSnapshot=[]}}
 PanelWindow{id:desk;anchors{left:true;right:true;top:true;bottom:true}color:'#223344';exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Bottom;WlrLayershell.namespace:"quickshell:desktop";WlrLayershell.keyboardFocus:WlrKeyboardFocus.OnDemand;mask:DesktopInputMask{id:inputMask;output:desk.screen}
 MouseArea{anchors.fill:parent;acceptedButtons:Qt.AllButtons;onPressed:root.desktopClicks++}}
}
''')
e=dict(os.environ);qs=e['QUICKINTOSH_TEST_QS'];log=r/'desktop-input.log';p=subprocess.Popen([qs,'-p',str(root),'--no-duplicate'],env=e,stdout=log.open('w'),stderr=subprocess.STDOUT)
def ipc(action):return subprocess.check_output([qs,'-p',str(root),'ipc','call','maskqa',action],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
def click(x,y):
 subprocess.run([e['QUICKINTOSH_TEST_POINTER'],str(x),str(y)],env=e,check=True,timeout=5);time.sleep(.2)
 print('POINTER',x,y,subprocess.check_output(['hyprctl','cursorpos'],env=e,text=True).strip(),ipc('status').strip(),flush=True)
try:
 end=time.monotonic()+12
 while time.monotonic()<end:
  assert p.poll() is None,log.read_text()
  try:
   status=json.loads(ipc('status'))
   if status['holes']==1:break
  except (subprocess.SubprocessError,ValueError):pass
  time.sleep(.1)
 assert status['holes']==1,status
 click(300,150);assert json.loads(ipc('status'))['clicks']==0,'Desktop received click through regular window'
 click(1400,500);assert json.loads(ipc('status'))['clicks']==1,'Exposed desktop stopped receiving clicks'
 ipc('clear');time.sleep(.25);assert json.loads(ipc('status'))['holes']==0
 click(300,150);assert json.loads(ipc('status'))['clicks']==2,'Empty workspace desktop must remain clickable'
 print('PASS real pointer: covered desktop ignores click, exposed desktop accepts it; removing regular app restores input',flush=True)
finally:p.terminate();p.wait(timeout=5)
