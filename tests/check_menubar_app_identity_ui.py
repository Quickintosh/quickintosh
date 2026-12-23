"""Exercise compositor focus snapshots without foreign-toplevel app handles."""
from pathlib import Path
import os,re,tempfile,subprocess,time,json,signal
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ['DBUS_SESSION_BUS_ADDRESS']=='unix:path=/nonexistent'
source=Path(os.environ['QI_QUICKLOOK_SOURCE']);qs=os.environ['QI_TEST_QS']
with tempfile.TemporaryDirectory(prefix='qi-menubar-focus-') as tmp:
 root=Path(tmp)
 for item in source.iterdir():
  if item.name!='shell.qml':(root/item.name).symlink_to(item.resolve(),target_is_directory=item.is_dir())
 node=root
 for part in Path('ui/topbar/menubar/globalmenu').parts:
  node=node/part;original=node.resolve();node.unlink();node.mkdir()
  for item in original.iterdir():(node/item.name).symlink_to(item.resolve(),target_is_directory=item.is_dir())
 focus=root/'focus.json';focus.write_text('{}')
 p=node/'GlobalMenuService.qml';s=p.read_text();p.unlink();s,replaced=re.subn(r'command:\[\(Quickshell\.env\("QUICKINTOSH_ISOLATED"\).*?\),"activewindow","-j"\]',lambda _:'command:'+json.dumps(['cat',str(focus)]),s);assert replaced==1;start=s.index('    readonly property var focusedMonitor:');end=s.index('\n',start);s=s[:start]+'''    readonly property var focusedMonitor:({name:"QA",activeWorkspace:{id:1,name:"1"},specialWorkspace:{name:""}})'''+s[end:];p.write_text(s)
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.menubar.globalmenu
ShellRoot{IpcHandler{target:"qa";function refresh():void{DesktopFiles.desktopFocused=false;GlobalMenuService.refreshFocus()}function state():string{return JSON.stringify({app:GlobalMenuService.appId,category:GlobalMenuService.category,desktop:GlobalMenuService.desktopMode})}}}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache')
 with (root/'runtime.log').open('w') as log:
  proc=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  try:
   time.sleep(3)
   def ipc(method):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',method],env=env,text=True,timeout=5)
   for app,category in [('kitty','terminal'),('ardia','ardia'),('discord','chat'),('spotify','media'),('kitty','terminal'),('','filemanager')]:
    value={'class':app,'title':app,'workspace':{'id':1,'name':'1'},'mapped':True} if app else {}
    focus.write_text(json.dumps(value));ipc('refresh');time.sleep(.15);state=json.loads(ipc('state'));assert state=={'app':app,'category':category,'desktop':not bool(app)},state
   print('MENUBAR_KITTY_ARDIA_DISCORD_SPOTIFY_DESKTOP_OK',flush=True)
  finally:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=5)
  errors=(root/'runtime.log').read_text();assert not any(e in errors for e in ['ReferenceError','TypeError','Failed to load configuration']),errors[-3000:]
