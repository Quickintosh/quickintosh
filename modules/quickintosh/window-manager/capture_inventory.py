"""Obtain a visible window's exact compositor frame, without taking input focus."""
import json,os,re,subprocess,sys
from pathlib import Path
address=sys.argv[1];restoring=sys.argv[2]=='true'
if not re.fullmatch(r'0x[0-9a-fA-F]+',address):raise ValueError('Invalid window address')
def ctl(*args):return subprocess.check_output(['hyprctl',*args],text=True,timeout=5)
clients=json.loads(ctl('clients','-j'))
client=next((c for c in clients if c['address']==address),None)
if client and not restoring:
 path=Path(os.environ['XDG_RUNTIME_DIR'])/'quickintosh-genie-frame.json'
 path.unlink(missing_ok=True)
 ctl('eval','if hl._quickintoshWM then hl._quickintoshWM.prepareCapture('+json.dumps(address)+') end')
 try:
  frame=json.loads(path.read_text())
  client['quickintoshFrame']=frame if frame.get('address')==address and frame.get('pid')==client.get('pid') else None
 except (OSError,ValueError):client['quickintoshFrame']=None
print(json.dumps(clients))
