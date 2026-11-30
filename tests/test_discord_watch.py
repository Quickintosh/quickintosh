"""Real inotify/debounce check in a temporary home with a harmless installer."""
from pathlib import Path
import os,subprocess,tempfile,time,unittest,shutil
class Watcher(unittest.TestCase):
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
