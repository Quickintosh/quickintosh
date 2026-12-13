"""Real inotify/debounce check in a temporary home with a harmless installer."""
from pathlib import Path
import os,subprocess,tempfile,time,unittest,shutil
class Watcher(unittest.TestCase):
 def test_official_core_replacement_is_observed_without_running_client(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);core=home/'.config/discord/app-1.2.3/modules/discord_desktop_core-1/discord_desktop_core';core.mkdir(parents=True)
   entry=core/'index.js';entry.write_text('initial core')
   source=Path(__file__).resolve().parents[1]/'modules/quickintosh/voice/guard.py';shutil.copy2(source,home/'guard.py')
   log=home/'calls';(home/'install-clients.py').write_text('from pathlib import Path\np=Path.home()/"calls"\np.write_text((p.read_text() if p.exists() else "")+"repair\\n")\n')
   # Hold the helper open until after the simulated client replacement.
   with (home/'install-clients.py').open('a') as helper:
    helper.write('import time;time.sleep(0.4)\n')
   app=subprocess.Popen([os.sys.executable,str(home/'guard.py')],env=dict(os.environ,HOME=folder,QI_DISCORD_WATCH_OWNER='1'))
   def count(expected):
    deadline=time.monotonic()+9
    while time.monotonic()<deadline:
     if log.exists() and len(log.read_text().splitlines())==expected:return
     time.sleep(.1)
    self.fail('Official core repair count '+str(expected))
   try:
    count(1);temporary=core/'updated';temporary.write_text('updated core');temporary.replace(entry);count(2)
   finally:app.terminate();app.wait(timeout=5)
 def test_numeric_version_created_after_login_is_discovered(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);(home/'.config').mkdir();core=home/'.config/discord/0.0.118/modules/discord_desktop_core'
   entry=core/'index.js'
   source=Path(__file__).resolve().parents[1]/'modules/quickintosh/voice/guard.py';shutil.copy2(source,home/'guard.py')
   log=home/'calls';(home/'install-clients.py').write_text('from pathlib import Path\np=Path.home()/"calls"\np.write_text((p.read_text() if p.exists() else "")+"repair\\n")\n')
   app=subprocess.Popen([os.sys.executable,str(home/'guard.py')],env=dict(os.environ,HOME=folder,QI_DISCORD_WATCH_OWNER='1'))
   def count(expected):
    deadline=time.monotonic()+9
    while time.monotonic()<deadline:
     if log.exists() and len(log.read_text().splitlines())==expected:return
     time.sleep(.1)
    self.fail('Official core repair count '+str(expected))
   try:
    count(1);core.mkdir(parents=True);entry.write_text('initial core');count(2);temporary=core/'updated';temporary.write_text('updated core');temporary.replace(entry);count(3)
   finally:app.terminate();app.wait(timeout=5)
 def test_update_burst_runs_once_and_idle_does_not_poll(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);root=home/'.local/share/test/clients';resources=root/'v1/resources';resources.mkdir(parents=True)
   archive=resources/'app.asar';archive.write_text('old')
   source=Path(__file__).resolve().parents[1]/'modules/quickintosh/voice/guard.py';shutil.copy2(source,home/'guard.py')
   log=home/'calls';(home/'install-clients.py').write_text('from pathlib import Path\np=Path.home()/"calls"\np.write_text((p.read_text() if p.exists() else "")+"repair\\n")\n')
   env=dict(os.environ,HOME=str(home),QI_DISCORD_WATCH_OWNER='1')
   p=subprocess.Popen([os.sys.executable,str(home/'guard.py')],env=env)
   def wait_count(n):
    end=time.monotonic()+8
    while time.monotonic()<end:
     if log.exists() and len(log.read_text().splitlines())==n:return
     time.sleep(.1)
    self.fail('Expected repair count '+str(n))
   try:
    wait_count(1)
    for i in range(4):archive.write_text(str(i));time.sleep(.1)
    wait_count(2);time.sleep(3.5);self.assertEqual(len(log.read_text().splitlines()),2)
   finally:p.terminate();p.wait(timeout=5)
if __name__=='__main__':unittest.main()
