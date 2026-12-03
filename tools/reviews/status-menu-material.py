"""Capture real status host/volume/tray components in a preexisting private compositor.
Only the tray DBus model is replaced by deterministic test entries. Audio uses
an optional private PipeWire daemon; this script refuses the host runtime/HOME.
"""
import json,os,re,subprocess,time
from pathlib import Path
p=Path(os.environ['QUICKINTOSH_PRIVATE_REVIEW']).resolve();e=json.loads((p/'qt-env.json').read_text())
assert str(p).startswith('/tmp/') and str(e['HOME']).startswith(str(p)+'/') and str(e['XDG_RUNTIME_DIR']).startswith(str(p)+'/')
assert e['HYPRLAND_INSTANCE_SIGNATURE']!=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')
# Mirror the production rule: QML owns the fade, with no second compositor fade.
config=p/'hyprland.lua'
if 'quickintosh-panel-owned-animation' not in config.read_text():
 with config.open('a') as stream:stream.write('\nhl.layer_rule({name="quickintosh-panel-owned-animation",match={namespace="^quickshell:(statusmenu|traymenu)$"},no_anim=true})\n')
 subprocess.run(['hyprctl','reload'],env=e,capture_output=True,check=True)
source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']);root=p/'menu-source';root.mkdir()
subprocess.run(['cp','-as',str(source)+'/.',str(root)],check=True)
for folder in [root,*[v for v in root.rglob('*') if v.is_dir() and not v.is_symlink()]]:folder.chmod(0o755)
def write(name,text):
 path=root/name
 if path.exists() or path.is_symlink():path.unlink()
 if name=='shell.qml' and os.environ.get('QUICKINTOSH_GLASS_DIAGNOSTIC')=='1':
  text=text.replace('\n }\n QtObject {id:trayModel', '\n  Repeater{model:110;Rectangle{required property int index;x:140+index*6;y:36;width:3;height:560;color:"#101010"}}\n }\n QtObject {id:trayModel',1)
 path.write_text(text)
name='ui/topbar/statusarea/systemtray/TrayContextMenuPanel.qml';s=(source/name).read_text();s=re.sub(r'QsMenuOpener \{\s*id: opener\s*menu: root._currentMenu\s*\}', 'QtObject {id:opener;property var entries:root._currentMenu ? root._currentMenu.children:[]}',s);s=s.replace('opener.children','opener.entries');write(name,s)
name='ui/topbar/statusarea/StatusSubMenuWindow.qml';s=(source/name).read_text().replace('    id: root','    id: root\n    property var reviewContainer:null',1).replace('                    id: menuContainer','                    id: menuContainer\n                    Component.onCompleted:root.reviewContainer=menuContainer',1);write(name,s)
write('shell.qml','''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.ui.topbar.statusarea
import qs.ui.topbar.statusarea.volume
import qs.ui.topbar.statusarea.systemtray
Scope {
 id:root;property bool volumeMode:false;property int triggeredCount:0;property var testHost:root.volumeMode ? volumeHost:host
 TestCase{id:input;name:"Status menu review";when:false}
 Component.onCompleted:Theme.setMode("dark")
 PanelWindow {anchors {top:true;left:true;right:true;bottom:true} exclusiveZone:-1;color:"#a2bad5";WlrLayershell.layer:WlrLayer.Background
  Rectangle{x:140;y:20;width:390;height:590;color:"#e59ac9"}
  Rectangle{x:140;y:210;width:390;height:140;color:"#80b3f0"}
 }
 QtObject {id:trayModel;property var children:[
  {text:"Open Discord",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++},
  {text:"",enabled:false,isSeparator:true,hasChildren:false,checkState:0},
  {text:"Mute",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++},
  {text:"Deafen",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++},
  {text:"Open Voice & Video Settings",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++},
  {text:"",enabled:false,isSeparator:true,hasChildren:false,checkState:0},
  {text:"Check For Updates…",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++},
  {text:"Acknowledgements",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++},
  {text:"",enabled:false,isSeparator:true,hasChildren:false,checkState:0},
  {text:"Quit Discord",enabled:true,isSeparator:false,hasChildren:false,checkState:0,triggered:()=>root.triggeredCount++}
 ]}
 StatusSubMenuWindow {id:host;xPos:200;opened:false;contentComponent:tray;onCloseRequested:opened=false}
 StatusSubMenuWindow {id:secondTray;xPos:280;opened:false;contentComponent:tray;onCloseRequested:opened=false}
 StatusSubMenuWindow {id:volumeHost;xPos:360;glassMaterial:true;opened:false;contentComponent:volume;onCloseRequested:opened=false}
 PanelWindow {anchors {top:true;left:true;right:true} implicitHeight:32;exclusiveZone:0;color:"#29292e";WlrLayershell.layer:WlrLayer.Top
  Rectangle{x:200;width:70;height:32;color:"#404046";Text{anchors.centerIn:parent;text:"Tray A";color:"white"}MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:{root.volumeMode=false;host.opened=!host.opened}}}
  Rectangle{x:280;width:70;height:32;color:"#404046";Text{anchors.centerIn:parent;text:"Tray B";color:"white"}MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:{root.volumeMode=false;secondTray.opened=!secondTray.opened}}}
  Rectangle{x:360;width:70;height:32;color:"#404046";Text{anchors.centerIn:parent;text:"Volume";color:"white"}MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:{root.volumeMode=true;volumeHost.opened=!volumeHost.opened}}}
 }
 Component {id:volume;VolumePanel{}}
 Component {id:tray;TrayContextMenuPanel{menuHandle:trayModel}}
 IpcHandler {target:"menuReview"
  function showMenu(kind:string):void{host.opened=false;volumeHost.opened=false;secondTray.opened=false;root.volumeMode=kind==="volume";Qt.callLater(()=>root.testHost.opened=true)}
  function hideMenu():void{root.testHost.opened=false}
  function hover(y:int):void{input.mouseMove(root.testHost.reviewContainer,140,y)}
  function click(y:int):void{input.mouseClick(root.testHost.reviewContainer,140,y)}
  function state():string{return JSON.stringify({opened:root.testHost.opened,animating:root.testHost.animating,closing:root.testHost.closingAnimation,trayOpen:host.opened,secondOpen:secondTray.opened,secondOpacity:secondTray.reviewContainer?.opacity,volumeOpen:volumeHost.opened,opacity:root.testHost.reviewContainer?.opacity,height:root.testHost.reviewContainer?.height,triggered:root.triggeredCount,theme:Theme.mode})}
 }
}''')
qs=os.environ['QUICKINTOSH_TEST_QS'];log=(p/'menu.log').open('w');proc=subprocess.Popen([qs,'-p',str(root),'--no-duplicate'],env=e,stdout=log,stderr=log,start_new_session=True);(p/'menu.pid').write_text(str(proc.pid))
def call(method,*args):return subprocess.check_output([qs,'-p',str(root),'ipc','call','menuReview',method,*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=10)
def wait(predicate):
 end=time.monotonic()+20
 while time.monotonic()<end:
  try:state=json.loads(call('state'))
  except (ValueError,subprocess.CalledProcessError):time.sleep(.1);continue
  if predicate(state):return state
  time.sleep(.1)
 raise AssertionError(state)
out=Path(os.environ['QUICKINTOSH_REVIEW_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
def capture(name):subprocess.run(['grim','-o','QAMENU',str(out/(name+'.png'))],env=e,check=True)
wait(lambda s:s.get('height') is not None and s['theme']=='dark')
for kind in ['tray','volume']:
 call('showMenu',kind);wait(lambda s:s['opacity']==1 and not s['animating']);capture(kind+'-after');call('hover',180 if kind=='tray' else 200);time.sleep(.2);capture(kind+'-hover')
 call('hideMenu');wait(lambda s:not s['opened'] and not s['closing'] and not s['animating']);capture(kind+'-closed')
 for _ in range(5):
  call('showMenu',kind);wait(lambda s:s['opacity']==1 and not s['animating']);call('hideMenu');wait(lambda s:not s['closing'] and not s['animating'])
# Actual Wayland pointer events prove the overlay mask passes through the bar.
pointer=subprocess.Popen([os.environ['QUICKINTOSH_PRIVATE_POINTER']],env=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(line):pointer.stdin.write(line+'\n');pointer.stdin.flush();assert pointer.stdout.readline().strip()=='ok'
def rightClick(x):
 send(f'at {x*1920/900} {16*1080/650}');time.sleep(.05);send('rightdown');send('rightup')
call('showMenu','tray');wait(lambda s:s['trayOpen'] and s['opacity']==1)
rightClick(310);wait(lambda s:s['secondOpen'] and not s['trayOpen'] and s['secondOpacity']==1 and s['opacity']==0);capture('tray-switch')
rightClick(230);wait(lambda s:s['trayOpen'] and not s['secondOpen'])
rightClick(390);wait(lambda s:s['volumeOpen'] and not s['trayOpen'] and not s['secondOpen'])
rightClick(310);wait(lambda s:s['secondOpen'] and not s['volumeOpen'])
rightClick(310);wait(lambda s:not s['trayOpen'] and not s['secondOpen'] and not s['volumeOpen'])
pointer.stdin.write('quit\n');pointer.stdin.flush();pointer.wait(timeout=3)
call('showMenu','tray');wait(lambda s:s['opacity']==1 and not s['animating']);call('click',22);wait(lambda s:s['triggered']==1 and not s['opened']);print('PASS: real host/volume/tray components, hover, tray action, native right-click switching and repeated show/hide completion in private session.',flush=True)
