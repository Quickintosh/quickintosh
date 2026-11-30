"""Minimize a specific Finder window through the dock's hidden-workspace convention."""
from pathlib import Path
import fcntl,json,os,subprocess,sys,tempfile

def command(*args):
 return subprocess.check_output(['hyprctl',*args],text=True,timeout=5)

def registry():
 return Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'quickintosh/finder-minimized.json'

def save(path,data):
 fd,name=tempfile.mkstemp(dir=path.parent,prefix='.finder-minimized-')
 try:
  with os.fdopen(fd,'w') as stream:json.dump(data,stream);stream.flush();os.fsync(stream.fileno())
  os.replace(name,path)
 finally:
  Path(name).unlink(missing_ok=True)

def move(address,workspace):
 if not isinstance(address,str) or not address.startswith('0x') or not address[2:] or any(c not in '0123456789abcdefABCDEF' for c in address[2:]):raise ValueError('Invalid window address')
 expression='hl.dispatch(hl.dsp.window.move({workspace='+json.dumps(workspace)+',window='+json.dumps('address:'+address)+',follow=false}))'
 result=command('eval',expression)
 if 'error' in result.lower():raise RuntimeError('Compositor rejected window move')

def minimize(pid,title):
 clients=json.loads(command('clients','-j'))
 own=[c for c in clients if c.get('pid')==pid and c.get('class','').lower()=='org.gnome.nautilus']
 candidates=[c for c in own if c.get('title')==title]
 active=json.loads(command('activewindow','-j'))
 chosen=next((c for c in own if c['address']==active.get('address')),None)
 if chosen is None:
  matches=candidates if candidates else own
  if len(matches)!=1:raise ValueError('Cannot identify the Finder window unambiguously')
  chosen=matches[0]
 address=chosen['address'];workspace=chosen['workspace'];origin=workspace['id'] if workspace['id']>0 else workspace['name']
 path=registry();path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 with path.with_suffix('.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  data=json.loads(path.read_text()) if path.exists() else {}
  if workspace.get('name','').startswith('special:hidden_'):return
  data[address]={'workspace':origin,'pid':pid,'session':os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')};save(path,data)
  try:move(address,'special:hidden_orggnomenautilus')
  except Exception:
   data.pop(address,None);save(path,data);raise

def restore_window(client):
 path=registry()
 if not path.exists():return False
 address=client['address']
 with path.with_suffix('.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);data=json.loads(path.read_text())
  if address not in data:return False
  record=data[address]
  matches=isinstance(record,dict) and record.get('pid')==client.get('pid') and record.get('session')==os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') and client.get('class','').lower()=='org.gnome.nautilus'
  if matches and client.get('workspace',{}).get('name','').startswith('special:hidden_'):move(address,record['workspace'])
  data.pop(address);save(path,data)
 return True

if __name__=='__main__':
 try:
  if len(sys.argv)!=4 or sys.argv[1]!='minimize':raise ValueError('Expected minimize PID TITLE')
  minimize(int(sys.argv[2]),sys.argv[3])
 except Exception as error:sys.exit('Finder minimize: '+str(error))
