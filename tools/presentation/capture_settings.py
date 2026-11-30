#!/usr/bin/env python3
"""Capture the real native Settings and verify its custom accent icon center."""
import argparse,json,subprocess,time,signal
from pathlib import Path
p=argparse.ArgumentParser()
for k in ['env-file','source','output','qs']:p.add_argument('--'+k,required=True)
a=p.parse_args();e=json.loads(Path(a.env_file).read_text());assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp') and Path(e['HOME']).resolve().is_relative_to('/tmp');e['QUICKINTOSH_PAGE']='appearance';src=Path(a.source);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
def call(target,*args,path=src):return subprocess.run([a.qs,'-p',str(path),'ipc','call',target,*args],env=e,capture_output=True,text=True,timeout=10,check=True).stdout
call('presentation','init');call('shelf','close');call('presentation','panel','close');call('presentation','clearPreview');call('presentation','floatPlayer','false')
app=subprocess.Popen([a.qs,'-p',str(src/'settings.qml')],env=e,stdout=open(out/'settings-capture.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
try:
 for _ in range(100):
  try:
   state=json.loads(call('settingsWindow','state',path=src/'settings.qml'))
   if state.get('loaded') and state.get('glassReady'):break
  except (ValueError,subprocess.CalledProcessError):pass
  time.sleep(.1)
 assert state.get('loaded') and state.get('glassReady'),state
 call('settingsWindow','open','appearance',path=src/'settings.qml');time.sleep(2)
 info=json.loads(call('settingsWindow','presentationIcon',path=src/'settings.qml'));assert abs(info['x']-info['expectedX'])<.1 and abs(info['y']-info['expectedY'])<.1,info
 (out/'custom-accent-center.json').write_text(json.dumps(info,indent=2));call('settingsWindow','presentationSaveIcon',str(out/'custom-accent-icon.png'),path=src/'settings.qml')
 subprocess.run(['grim','-o','PRESENT',str(out/'settings.png')],env=e,check=True);print('PASS real native Settings, glass ready, custom accent centered',info)
finally:app.terminate();app.wait(timeout=10)
