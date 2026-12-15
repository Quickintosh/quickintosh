"""Keep unmapped Finder windows restorable in the dock, with legacy workspace compatibility."""
from pathlib import Path
import fcntl,json,os,subprocess,sys,tempfile,time,re

def command(*args):
 executable=os.environ.get('QUICKINTOSH_HYPRCTL','hyprctl')
 try:return subprocess.check_output([executable,*args],text=True,timeout=5)
 except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
  # DBus-activated windows may inherit a signature from the previous login.
  instances=json.loads(subprocess.check_output([executable,'instances','-j'],text=True,timeout=5))
  matches=[i for i in instances if i.get('wl_socket')==os.environ.get('WAYLAND_DISPLAY')]
  if len(matches)!=1:matches=instances if len(instances)==1 else []
  if len(matches)!=1:raise RuntimeError('Cannot identify the active compositor session')
  os.environ['HYPRLAND_INSTANCE_SIGNATURE']=matches[0]['instance']
  env=dict(os.environ)
  return subprocess.check_output([executable,*args],env=env,text=True,timeout=5)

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

def current_window_mode():
 try:return (Path(os.environ.get('XDG_RUNTIME_DIR','/run/user/'+str(os.getuid())))/'quickintosh-window-mode').read_text().strip()
 except OSError:return 'tiled'

def maximize(pid,title):
 clients=json.loads(command('clients','-j'))
 candidates=[c for c in clients if c.get('pid')==pid and c.get('class','').lower()=='org.gnome.nautilus' and c.get('title')==title and c.get('mapped') is not False and not c.get('hidden')]
 active=json.loads(command('activewindow','-j'))
 chosen=next((c for c in candidates if c['address']==active.get('address')),None)
 if chosen is None:
  if len(candidates)!=1:raise ValueError('Cannot identify the Finder window unambiguously')
  chosen=candidates[0]
 address=chosen['address']
 if not re.fullmatch(r'0x[0-9a-fA-F]+',address):raise ValueError('Invalid window address')
 mode=current_window_mode()
 if mode=='macos':
  result=command('eval','hl._quickintoshWM.zoom('+json.dumps(address)+',false)')
 else:
  result=command('eval','hl.dispatch(hl.dsp.window.fullscreen({mode="maximized",action="toggle",window='+json.dumps('address:'+address)+'}))')
 if 'error' in result.lower():raise RuntimeError('Compositor rejected Finder maximize')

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

def hidden_records():
 try:data=json.loads(registry().read_text())
 except (OSError,ValueError):return {}
 valid={}
 for key,record in data.items():
  if not key.startswith('finder-minimized:') or not isinstance(record,dict):continue
  if record.get('session')!=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):continue
  try:os.kill(int(record['pid']),0)
  except (KeyError,ValueError,OSError):continue
  valid[key]=record
 return valid

def forget(token):
 path=registry();path.parent.mkdir(parents=True,exist_ok=True)
 with path.with_suffix('.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  data=json.loads(path.read_text()) if path.exists() else {}
  data.pop('finder-minimized:'+token,None);save(path,data)

def remember(pid,title,token):
 if not re.fullmatch(r'[0-9]+-[0-9]+',token) or int(token.split('-')[0])!=pid:raise ValueError('Invalid Finder token')
 clients=json.loads(command('clients','-j'));active=json.loads(command('activewindow','-j'))
 own=[c for c in clients if c.get('pid')==pid and c.get('class','').lower()=='org.gnome.nautilus']
 matches=[c for c in own if c.get('title')==title]
 chosen=matches[0] if len(matches)==1 else next((c for c in matches if c['address']==active.get('address')),None)
 if chosen is None:raise ValueError('Cannot identify Finder window')
 mode=current_window_mode()
 if mode=='macos' or os.environ.get('QUICKINTOSH_CLI'):
  subprocess.run([os.environ.get('QUICKINTOSH_CLI','quickintosh'),'ipc','call','windowManager','minimize',chosen['address']],check=True,timeout=5)
  raise SystemExit(10) # Keep the native window mapped; compositor owns this minimize.
 path=registry();path.parent.mkdir(parents=True,exist_ok=True)
 with path.with_suffix('.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  data=json.loads(path.read_text()) if path.exists() else {}
  data['finder-minimized:'+token]={'pid':pid,'title':title,'token':token,'session':os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'),'workspace':chosen['workspace'],'originalAddress':chosen['address'],'size':chosen.get('size',[0,0])}
  save(path,data)

def client_inventory():
 clients=json.loads(command('clients','-j'));mapped={c.get('address') for c in clients}
 for address,record in hidden_records().items():
  if record['originalAddress'] in mapped:continue
  clients.append({'address':address,'pid':record['pid'],'class':'org.gnome.nautilus','initialClass':'org.gnome.nautilus','title':record['title'],'workspace':{'id':-1,'name':'special:hidden_orggnomenautilus'},'size':record['size']})
 return clients

def close_hidden(address):
 record=hidden_records().get(address)
 if record is None:raise ValueError('Minimized Finder window is no longer available')
 subprocess.run(['gapplication','action','org.gnome.Nautilus','quickintosh-window','("close",'+json.dumps(record['token'])+')'],check=True,timeout=5)
 forget(record['token'])

def restore_hidden(address):
 records=hidden_records()
 if address not in records:raise ValueError('Minimized Finder window is no longer available')
 record=records[address];before={c['address'] for c in json.loads(command('clients','-j'))}
 workspace=record['workspace'];wid=workspace.get('id',0);name=workspace.get('name','')
 if wid>0:command('eval','hl.dispatch(hl.dsp.focus({workspace='+str(int(wid))+'}))')
 elif name.startswith('special:'):
  monitors=json.loads(command('monitors','-j'))
  if not any(m.get('specialWorkspace',{}).get('name')==name for m in monitors):
   command('eval','hl.dispatch(hl.dsp.workspace.toggle_special('+json.dumps(name.split(':',1)[1])+'))')
 subprocess.run(['gapplication','action','org.gnome.Nautilus','quickintosh-window','("restore",'+json.dumps(record['token'])+')'],check=True,timeout=5)
 for _ in range(40):
  candidates=[c for c in json.loads(command('clients','-j')) if c.get('pid')==record['pid'] and c['address'] not in before and c.get('class','').lower()=='org.gnome.nautilus']
  if len(candidates)==1:
   forget(record['token']);return candidates[0]['address']
  time.sleep(.05)
 raise RuntimeError('Finder did not remap its minimized window')

if __name__=='__main__':
 try:
  if sys.argv[1:] == ['clients']:print(json.dumps(client_inventory()))
  elif len(sys.argv)==5 and sys.argv[1]=='remember':remember(int(sys.argv[2]),sys.argv[3],sys.argv[4])
  elif len(sys.argv)==3 and sys.argv[1]=='forget':forget(sys.argv[2])
  elif len(sys.argv)==3 and sys.argv[1]=='close-hidden':close_hidden(sys.argv[2])
  elif len(sys.argv)==3 and sys.argv[1]=='restore-hidden':print(restore_hidden(sys.argv[2]))
  elif len(sys.argv)==4 and sys.argv[1]=='maximize':maximize(int(sys.argv[2]),sys.argv[3])
  elif len(sys.argv)==4 and sys.argv[1]=='minimize':minimize(int(sys.argv[2]),sys.argv[3])
  else:raise ValueError('Unknown Finder control request')
 except Exception as error:sys.exit('Finder window control: '+str(error))
