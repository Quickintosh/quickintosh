"""Checked local menubar actions. No shell interpolation and no ambient focus input."""
import json,os,re,signal,subprocess,sys,time
from pathlib import Path

detached=[]
def reap_detached(*_):
    # SIGCHLD only examines children we deliberately released; synchronous
    # command statuses remain owned by subprocess.run/wait.
    for child in tuple(detached):
        if child.poll() is not None:detached.remove(child)

def launch(argv):
    child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    try:
        status=child.wait(timeout=.25)
        if status:raise ActionError('Action failed')
    except subprocess.TimeoutExpired:
        detached.append(child)
        reap_detached()

class ActionError(Exception):
    pass

def run(argv,timeout=8):
    result=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
    if result.returncode:raise ActionError('Action failed')
    return result.stdout

def ctl(*args):
    output=run(['hyprctl',*args],3)
    if output.lstrip().lower().startswith(('error','unknown request','invalid dispatcher')):raise ActionError('Action failed')
    return output

def require_window(target):
    address=target.get('address','');pid=target.get('pid')
    if not re.fullmatch(r'0x[0-9a-fA-F]+',str(address)) or not isinstance(pid,int) or pid<=0:
        raise ActionError('The original window is no longer available')
    clients=json.loads(ctl('clients','-j'))
    if not any(c.get('address')==address and c.get('pid')==pid for c in clients):
        raise ActionError('The original window is no longer available')
    return address,pid

def focus_window(target):
    address,pid=require_window(target)
    ctl('eval','hl.dispatch(hl.dsp.focus({window='+json.dumps('address:'+address)+'}))')
    for _ in range(20):
        focused=json.loads(ctl('activewindow','-j'))
        if focused.get('address')==address and focused.get('pid')==pid:return
        time.sleep(.015)
    raise ActionError('Unable to focus the original window')

def shortcuts(request):
    target=request.get('target') or {};steps=request.get('steps') or []
    if not isinstance(steps,list) or not 1<=len(steps)<=4:raise ActionError('Unsupported menu action')
    terminal_action=request.get('terminalAction')
    if terminal_action:
        address,pid=require_window(target)
        client=next((c for c in json.loads(ctl('clients','-j')) if c.get('address')==address and c.get('pid')==pid),None)
        if client is None:raise ActionError('The original window is no longer available')
        if 'kitty' in str(client.get('class','')).lower():
            keys={'copy':'C','paste':'V','search':'slash','zoom-in':'equal','zoom-out':'minus','zoom-reset':'BackSpace','fullscreen':'F11'}
            if terminal_action not in keys:raise ActionError('Unsupported menu action')
            steps=[{'mods':'CTRL SHIFT','key':keys[terminal_action]}]
    validated=[]
    for step in steps:
        key=step.get('key','');mods=step.get('mods','').strip().split()
        if not re.fullmatch(r'[A-Za-z0-9_+\-]+',key) or any(m not in ['CTRL','SHIFT','ALT','SUPER','CONTROL'] for m in mods):
            raise ActionError('Unsupported menu action')
        # Hyprland resolves against the current (usually unshifted) keymap.
        # Sending an uppercase keysym can fail before modifiers are applied.
        if len(key)==1 and key.isalpha():key=key.lower()
        if key in ['plus','+']:
            key='equal'
            if 'SHIFT' not in mods:mods.append('SHIFT')
        validated.append((key,' + '.join(mods)))
    focus_window(target)
    for index,(key,mods) in enumerate(validated):
        require_window(target)
        focused=json.loads(ctl('activewindow','-j'))
        if focused.get('address')!=target['address'] or focused.get('pid')!=target['pid']:
            raise ActionError('The active window changed; the action was cancelled')
        ctl('eval','hl.dispatch(hl.dsp.send_shortcut({key='+json.dumps(key)+',mods='+json.dumps(mods)+',window='+json.dumps('address:'+target['address'])+'}))')
        if index+1<len(validated):time.sleep(.06)

def execute(request):
    kind=request.get('kind')
    if kind=='shortcut':shortcuts(request)
    elif kind=='window':
        address,pid=require_window(request.get('target') or {})
        if request.get('action')!='maximize':raise ActionError('Unsupported menu action')
        ctl('eval','hl.dispatch(hl.dsp.window.fullscreen({action="toggle",mode="maximized",window='+json.dumps('address:'+address)+'}))')
    elif kind=='location':
        directory=request.get('directory')
        if directory not in ['DOCUMENTS','DOWNLOAD','PICTURES','MUSIC','VIDEOS']:raise ActionError('Unsupported menu action')
        destination=run(['xdg-user-dir',directory],3).strip()
        if not destination or not Path(destination).is_absolute() or not Path(destination).is_dir():raise ActionError('The requested folder is not available')
        launch(['rice-file-manager',destination])
    elif kind=='command':
        argv=request.get('argv')
        if not isinstance(argv,list) or not 1<=len(argv)<=24 or any(not isinstance(x,str) or '\0' in x or len(x)>4096 for x in argv):
            raise ActionError('Unsupported menu action')
        # Menu commands are immutable vectors supplied by the shell's catalogs.
        # Native exported menus use their own broker, never a command vector.
        if argv[0] in ['rice-file-manager','xdg-open']:launch(argv)
        else:run(argv,120 if argv[:2]==['hyprctl','kill'] else 12)
    else:raise ActionError('Unsupported menu action')
    return {'ok':True}

def reply(request):
    token=request.get('token');result={'token':token}
    try:result.update(execute(request))
    except FileNotFoundError:result.update(ok=False,error='The required application is not installed')
    except subprocess.TimeoutExpired:result.update(ok=False,error='The action timed out')
    except (ActionError,OSError,ValueError,TypeError) as e:
        result.update(ok=False,error=str(e) if isinstance(e,ActionError) else 'Unable to complete action')
    return result

def main():
    signal.signal(signal.SIGCHLD,reap_detached)
    for line in sys.stdin:
        try:
            request=json.loads(line)
            if not isinstance(request,dict):raise ValueError('Expected an action')
            print(json.dumps(reply(request)),flush=True)
        except (ValueError,TypeError):print(json.dumps({'ok':False,'error':'Unsupported menu action'}),flush=True)
if __name__=='__main__':main()
