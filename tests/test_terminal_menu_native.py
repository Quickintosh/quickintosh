"""Run inside the explicitly private nested-Hyprland QA runner, never host focus."""
from pathlib import Path
import os,json,subprocess,time,importlib.util,signal
root=Path(os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME']);assert str(root).startswith('/tmp/qcalc-')
e=dict(os.environ,XDG_RUNTIME_DIR=str(root),WAYLAND_DISPLAY=os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND'],HYPRLAND_INSTANCE_SIGNATURE=os.environ['QUICKINTOSH_TEST_PRIVATE_HYPRLAND'])
out=Path(os.environ['QUICKINTOSH_TEST_CALCULATOR_OUTPUT']);repo=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('backend',Path(os.environ['QUICKINTOSH_TEST_SOURCE'])/'services/menu-actions.py');backend=importlib.util.module_from_spec(spec);spec.loader.exec_module(backend)
original_run=backend.run
def trace_run(argv,timeout=8):
 result=subprocess.run(argv,env=e,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
 with (out/'dispatch.jsonl').open('a') as f:f.write(json.dumps(dict(argv=argv,code=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
 if result.returncode:raise backend.ActionError('Action failed')
 return result.stdout
backend.run=trace_run
# backend subprocesses inherit only this explicit private compositor environment.
os.environ.update(e)
kitty='/nix/store/6lv0hrjw5kvl8dkvkcnc4cfalhzfxplx-kitty-0.48.2/bin/kitty';socket=str(root/'kitty.sock')
child=root/'terminal-child.py';child.write_text('''import os,sys,tty,time,select,re,json
from pathlib import Path
tty.setraw(0);print('MENU_QA_SELECTION',flush=True)
query='\\x1bP+q'+b'kitty-query-font_size'.hex()+'\\x1b\\\\'
buffer=b'';last=0
while True:
 if time.monotonic()-last>.15:sys.stdout.write(query);sys.stdout.flush();last=time.monotonic()
 if select.select([0],[],[],.03)[0]:
  data=os.read(0,4096);buffer+=data
  Path(sys.argv[1]+'/input.bin').write_bytes(buffer)
  for m in re.finditer(rb'1\\+r[0-9a-f]+=([0-9a-f]+)',buffer):
   try:Path(sys.argv[1]+'/font.json').write_text(json.dumps(float(bytes.fromhex(m[1].decode()).decode())))
   except ValueError:pass
''')
processes=[]
def run(argv):return subprocess.check_output(argv,env=e,text=True,stderr=subprocess.PIPE,timeout=8)
def rc(*args):return run([kitty,'@','--to','unix:'+socket,*args])
def clients():return json.loads(run(['hyprctl','clients','-j']))
def wait(fn):
 end=time.monotonic()+8;last=None
 while time.monotonic()<end:
  try:
   last=fn()
   if last:return last
  except (OSError,ValueError,subprocess.SubprocessError):pass
  time.sleep(.04)
 raise AssertionError(last)
def font():return json.loads((out/'font.json').read_text())
try:
 processes.append(subprocess.Popen(['/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype','-k','equal','-k','minus','-k','BackSpace','-k','F11','-k','v','-k','c','-k','slash','-s','600000'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
 log=(out/'kitty.log').open('w');processes.append(subprocess.Popen([kitty,'--config','NONE','--listen-on','unix:'+socket,'--override','allow_remote_control=yes','--override','font_size=12','--override','scrollback_pager=/usr/bin/less --RAW-CONTROL-CHARS','--title','Private Menu Kitty','python3',str(child),str(out)],env=e,stdout=log,stderr=log))
 client=wait(lambda:next((c for c in clients() if c.get('title')=='Private Menu Kitty'),None));target={k:client[k] for k in ['address','pid']};baseline=wait(lambda:font())
 records=[]
 def action(name,key='X'):
  result=backend.reply(dict(kind='shortcut',target=target,terminalAction=name,steps=[dict(mods='CTRL',key=key)]));assert result['ok'],result
  records.append(dict(action=name,result=result))
 action('zoom-in');wait(lambda:font()>baseline);larger=font();action('zoom-out');wait(lambda:font()==baseline);action('zoom-in');wait(lambda:font()>baseline);action('zoom-reset');wait(lambda:font()==baseline)
 for expected in [1,0]:
  result=backend.reply(dict(kind='window',target=target,action='maximize'));assert result['ok'],result
  wait(lambda:next(c for c in clients() if c['address']==target['address'])['fullscreen']==expected)
 action('fullscreen');wait(lambda:next(c for c in clients() if c['address']==target['address'])['fullscreen']==2);action('fullscreen');wait(lambda:next(c for c in clients() if c['address']==target['address'])['fullscreen']==0)
 action('copy') # Actual dispatch; clipboard selection is covered separately by unit routing.
 copy=subprocess.Popen(['wl-copy','--foreground','MENU_PASTE_OK'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);processes.append(copy);time.sleep(.15);action('paste');wait(lambda:b'MENU_PASTE_OK' in (out/'input.bin').read_bytes())
 action('search');wait(lambda:len(json.loads(rc('ls'))[0]['tabs'][0]['windows'])>1)
 run(['grim',str(out/'terminal-search.png')])
 (out/'menu-result.json').write_text(json.dumps(dict(records=records,fontBaseline=baseline,fontZoomed=larger,copyDispatch=True,paste=True,searchOverlay=True,fullscreen=True),indent=2));print('PASS Kitty zoom/reset, fullscreen, paste and scrollback search via checked native backend')
finally:
 for process in reversed(processes):
  if process.poll() is None:
   process.terminate()
   try:process.wait(timeout=4)
   except subprocess.TimeoutExpired:process.kill();process.wait()
