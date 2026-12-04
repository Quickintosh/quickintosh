from pathlib import Path
import tempfile,os,subprocess,time,signal,re,json
source=Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
assert os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'].startswith('/tmp/')
with tempfile.TemporaryDirectory(prefix='qi-provider-sync-') as tmp:
 r=Path(tmp);home=r/'home';(home/'.config').mkdir(parents=True)
 for item in source.iterdir():
  if item.name!='shell.qml':(r/item.name).symlink_to(item)
 (r/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.ui.topbar.statusarea.ai
ShellRoot {IpcHandler {target:'providerQA';function state():string{return JSON.stringify({provider:AiConfig.provider,path:AiConfig._path,model:AiConfig.cloudModel,ready:AiConfig.keysLoaded})}}}
''')
 e=dict(os.environ,HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),XDG_CACHE_HOME=str(home/'cache'),XDG_STATE_HOME=str(home/'state'),XDG_RUNTIME_DIR=os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'],WAYLAND_DISPLAY=os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND'],DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland')
 for k in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:e.pop(k,None)
 qs=os.environ['QUICKINTOSH_TEST_QS']
 with (r/'log').open('w') as log:p=subprocess.Popen([qs,'--no-duplicate','-p',str(r)],env=e,stdout=log,stderr=log,start_new_session=True)
 def state():return json.loads(subprocess.check_output([qs,'-p',str(r),'ipc','call','providerQA','state'],env=e,text=True,stderr=subprocess.DEVNULL,timeout=3))
 try:
  time.sleep(1);current=state();deadline=time.monotonic()+8
  while (not current['path'] or not current['ready']) and time.monotonic()<deadline:time.sleep(.1);current=state()
  path=Path(current['path']);assert path.is_relative_to(home),path;path.parent.mkdir(parents=True,exist_ok=True)
  for provider in ['chatgpt','ollama','chatgpt']:
   path.write_text(json.dumps({'provider':provider,'cloudModel':'sample-model'}))
   deadline=time.monotonic()+3
   while time.monotonic()<deadline:
    current=state()
    if current['provider']==provider:break
    time.sleep(.05)
   assert current['provider']==provider,current
  print('PASS: live AiConfig sees provider/model updates from separate-process file writes without shell restart')
 finally:
  if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
  print('\n'.join(line for line in (r/'log').read_text().splitlines() if any(word in line for word in ['ERROR','ReferenceError','TypeError'])))
