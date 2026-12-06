"""Real GIO Unix FD round trips against a private logind fixture."""
from pathlib import Path
import argparse,json,os,selectors,subprocess,tempfile,unittest

def read_line(process,timeout=6):
 with selectors.DefaultSelector() as selector:
  selector.register(process.stdout,selectors.EVENT_READ)
  if not selector.select(timeout):raise AssertionError('Private worker did not respond')
 return process.stdout.readline().strip()

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--python',required=True);parser.add_argument('--worker',type=Path,required=True);args=parser.parse_args()
 with tempfile.TemporaryDirectory(prefix='qi-awake-dbus-') as tmp:
  env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data')
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1'],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
  service=worker=None
  try:
   address=read_line(bus);env.update(DBUS_SYSTEM_BUS_ADDRESS=address,DBUS_SESSION_BUS_ADDRESS=address)
   log=Path(tmp)/'calls.jsonl'
   service=subprocess.Popen([args.python,str(Path(__file__).parent/'fixtures/logind_mock.py'),address,str(log)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   assert read_line(service)=='ready'
   worker=subprocess.Popen([args.python,str(args.worker)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   assert json.loads(read_line(worker))=={'type':'ready'}
   def send(action):worker.stdin.write(json.dumps({'action':action})+'\n');worker.stdin.flush();return json.loads(read_line(worker))
   assert send('enable')=={'type':'inhibit','active':True,'error':''}
   assert send('enable')['active'];assert len(log.read_text().splitlines())==1
   assert not send('disable')['active'];assert send('enable')['active']
   rows=[json.loads(line) for line in log.read_text().splitlines()];assert len(rows)==2 and all(row==['idle','Quickintosh','User requested Stay Awake','block'] for row in rows),rows
   worker.stdin.close();worker.wait(timeout=5);assert worker.returncode==0;assert worker.stderr.read()==''
   print('PASS actual GIO Inhibit descriptor round trips, single ownership, disable/reacquire and EOF cleanup; private D-Bus only')
  finally:
   for process in (worker,service,bus):
    if process:
     if process.poll() is None:process.terminate();process.wait(timeout=5)
     for stream in (process.stdin,process.stdout,process.stderr):
      if stream and not stream.closed:stream.close()
if __name__=='__main__':main()
