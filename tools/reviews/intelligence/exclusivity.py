"""Actual shell coordinator + real native popup, private compositor only."""
from pathlib import Path
import os,json,subprocess,time,signal
here=Path(__file__).resolve().parent;repo=here.parents[2];root=Path(os.environ['QUICKINTOSH_REVIEW_DIR'])/'coordinator';(root/'services').mkdir(parents=True)
source=Path(os.environ.get('QUICKINTOSH_REVIEW_SOURCE',repo/'modules/quickintosh/intelligence'))
(root/'intelligence').symlink_to(source,target_is_directory=True)
(root/'services/StatusMenuState.qml').write_text((repo/'modules/quickintosh/compositor/StatusMenuState.qml').read_text())
(root/'services/MenuCoordinator.qml').write_text(Path('/nix/store/9hb1cwxi9qnci16ypbxrnbh8j8yf5vk7-quickintosh-source-unstable-6e8f51b8/services/MenuCoordinator.qml').read_text())
popup_source=(source/'IntelligencePopupState.qml').read_text().replace('@PYTHON@',json.dumps(os.environ['QUICKINTOSH_TEST_PYSIDE']))
popup_source=popup_source.replace('property bool opened: false','property bool opened: false;property int closeCount:0;property int sendCount:0').replace('function dismiss() {','function dismiss() {closeCount++;').replace('channel.write(JSON.stringify(socketRequest)', 'sendCount++;channel.write(JSON.stringify(socketRequest)')
(root/'services/IntelligencePopupState.qml').write_text(popup_source)
(root/'services/qmldir').write_text('module qs.services\nsingleton StatusMenuState StatusMenuState.qml\nsingleton IntelligencePopupState IntelligencePopupState.qml\nsingleton MenuCoordinator MenuCoordinator.qml\n')
# Exactly the coordinator used in production for CC, notifications, Apple,
# Spotlight and AI. Only those panels' content is omitted from this flow test.
compiled=source.parent/'shell.qml'
shell=(compiled if compiled.exists() else Path('/nix/store/9hb1cwxi9qnci16ypbxrnbh8j8yf5vk7-quickintosh-source-unstable-6e8f51b8/shell.qml')).read_text();a=shell.index('    property var topBarMenuOwners:');b=shell.index('    EmojiPicker{}',a);coordinator=shell[a:b]
helper=''
if 'IntelligencePopupState.present(mode)' in shell:
 a=shell.index('    function openAccountAssistant(mode) {');b=shell.index('\n    }',a)+6;helper=shell[a:b]
(root/'services/EmojiState.qml').write_text('pragma Singleton\nimport QtQml\nQtObject { function close() {} }')
with (root/'services/qmldir').open('a') as f:f.write('singleton EmojiState EmojiState.qml\n')
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
ShellRoot {
 id:appRoot
 property bool ccOpened:false
 property bool notifCenterOpened:false
 property bool appleMenuOpened:false
 property bool spotlightOpened:false
 property bool aiOpened:false
'''+coordinator+helper+'''
 property var trayOwner:({closeRequested:()=>{appRoot.tray=false}})
 property bool wifiOpened:false;property bool bluetoothOpened:false;property bool batteryOpened:false;property bool volumeOpened:false
 property var contextOwner:({closeMenus:()=>{appRoot.contextMenu=false}})
 property bool contextMenu:false
 property bool tray:false
 IpcHandler {target:"popupReview"
  function openAssistant(mode:string):void {IntelligencePopupState.present(mode)}
  function dismiss():void {IntelligencePopupState.dismiss()}
  function openPanel(name:string):void {appRoot[name]=true}
  function context():void {appRoot.contextMenu=true;MenuCoordinator.claim(appRoot.contextOwner)}
  function trayMenu():void {appRoot.tray=true;StatusMenuState.activate(appRoot.trayOwner)}
  function state():string {return JSON.stringify({popup:IntelligencePopupState.opened,cc:appRoot.ccOpened,nc:appRoot.notifCenterOpened,apple:appRoot.appleMenuOpened,spotlight:appRoot.spotlightOpened,ai:appRoot.aiOpened,tray:appRoot.tray,closes:IntelligencePopupState.closeCount,sends:IntelligencePopupState.sendCount,queued:IntelligencePopupState.socketRequest,ownerIsPopup:StatusMenuState.activeMenu===IntelligencePopupState.owner,contextMenu:appRoot.contextMenu})}
 }
}
''')
if helper:
 text=(root/'shell.qml').read_text().replace('function openAssistant(mode:string):void {IntelligencePopupState.present(mode)}','function openAssistant(mode:string):void {appRoot.openAccountAssistant(mode)}');(root/'shell.qml').write_text(text)
e=dict(os.environ,QUICKINTOSH_INTELLIGENCE_PYTHON=os.environ['QUICKINTOSH_TEST_PYSIDE'],QUICKINTOSH_REVIEW_IDLE_MS='1000')
qs=e['QUICKINTOSH_TEST_QS'];proc=subprocess.Popen([qs,'-p',str(root)],env=e,stdout=(root/'shell.log').open('w'),stderr=subprocess.STDOUT,start_new_session=True)
def call(method,*args):
 result=subprocess.run([qs,'-p',str(root),'ipc','call','popupReview',method,*args],env=e,text=True,capture_output=True,timeout=5)
 if result.returncode:raise RuntimeError(str(result.returncode)+': '+result.stdout+' '+result.stderr)
 return result.stdout
def wait(predicate):
 end=time.monotonic()+15
 while time.monotonic()<end:
  if proc.poll() is not None:raise AssertionError((root/'shell.log').read_text())
  try:value=json.loads(call('state'))
  except (ValueError,subprocess.CalledProcessError,RuntimeError):time.sleep(.05);continue
  if predicate(value):return value
  time.sleep(.03)
 raise AssertionError(value)
try:
 wait(lambda _:True)
 for panel,key in [('ccOpened','cc'),('notifCenterOpened','nc'),('appleMenuOpened','apple'),('spotlightOpened','spotlight'),('aiOpened','ai')]:
  call('openAssistant','text');wait(lambda s:s['popup'])
  call('openPanel',panel);wait(lambda s:s[key] and not s['popup'])
  call('openAssistant','text');wait(lambda s:s['popup'] and not s[key])
  # Warm path must keep one native process rather than creating Qt duplicates.
  marker=Path(e['XDG_RUNTIME_DIR'])/'quickintosh-intelligence/popup-process.json'
  pid=json.loads(marker.read_text())['pid']
  call('dismiss');wait(lambda s:not s['popup']);call('openAssistant','text');wait(lambda s:s['popup'])
  assert json.loads(marker.read_text())['pid']==pid
  call('openAssistant','text');wait(lambda s:not s['popup']);call('openAssistant','text');wait(lambda s:s['popup'])
  print('EXCLUSIVE_BOTH_DIRECTIONS',panel,'same native PID',flush=True)
  call('dismiss');wait(lambda s:not s['popup'])
 call('trayMenu');wait(lambda s:s['tray'] and not s['popup'])
 call('openAssistant','text');wait(lambda s:s['popup'] and not s['tray'])
 call('context');wait(lambda s:s['contextMenu'] and not s['popup'])
 call('openAssistant','text');wait(lambda s:s['popup'] and not s['contextMenu'])
 # Cancel before cold initialization: no delayed popup may reopen over a panel.
 call('dismiss');wait(lambda s:not s['popup']);time.sleep(1.3)
 call('openAssistant','text');call('openPanel','ccOpened');wait(lambda s:s['cc'] and not s['popup']);time.sleep(1.5)
 assert json.loads(call('state'))['popup'] is False
 print('PASS exclusive ownership, direct warm socket, process reuse and cold-open cancellation',flush=True)
finally:
 try:call('dismiss')
 except Exception:pass
 proc.terminate()
 try:proc.wait(timeout=4)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
