"""Portal protocol adapter. Never infer a source from the selected UI label."""
import json, os, re, signal, subprocess, sys, tempfile
from pathlib import Path

def run(args, timeout=3):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return ''

def prefixed(data, pos):
    end=data.index(b':',pos); size=int(data[pos:end]); start=end+1
    if size<0 or start+size>len(data): raise ValueError('length')
    return data[start:start+size].decode(),start+size

def sources(env):
    outputs=[];windows=[];spaces=[]
    data=env.get('XDPH_OUTPUT_SHARING_LIST','').encode();pos=0
    while pos<len(data):
        try:
            name,pos=prefixed(data,pos)
            if data[pos:pos+1]!=b':':break
            end=data.index(b';',pos);x,y,w,h=map(int,data[pos+1:end].split(b':'));pos=end+1
            if w>0 and h>0:outputs.append(dict(kind='screen',key=name,title=name,x=x,y=y,w=w,h=h,preview=''))
        except (ValueError,IndexError,UnicodeError):break
    pattern=r'(\d+)\[HC>\](.*?)\[HT>\](.*?)\[HE>\](.*?)\[HA>\]'
    for ident,app,title,address in re.findall(pattern,env.get('XDPH_WINDOW_SHARING_LIST',''),re.S):
        try:address=hex(int(address,16 if address.startswith('0x') else 10))
        except ValueError:address=''
        windows.append(dict(kind='window',key=ident,title=title or app,subtitle=app,app=app,address=address,preview=''))
    data=env.get('XDPH_WORKSPACE_SHARING_LIST_V3','').encode();pos=0
    while pos<len(data):
        try:
            end=data.index(b'[HN>]',pos);ident=int(data[pos:end]);name,pos=prefixed(data,end+5)
            if data[pos:pos+5]!=b'[HM>]':break
            pos+=5;end=data.index(b':',pos);count=int(data[pos:end]);pos=end+1;ports=[]
            for _ in range(count):port,pos=prefixed(data,pos);ports.append(port)
            if data[pos:pos+5]!=b'[HE>]':break
            pos+=5
            if ident>0:spaces.append(dict(kind='workspace-id',key=str(ident),title=name,subtitle=', '.join(ports),preview=''))
        except (ValueError,IndexError,UnicodeError):break
    if not data:
        data=env.get('XDPH_WORKSPACE_SHARING_LIST_V2','').encode();pos=0
        while pos<len(data):
            try:
                name,pos=prefixed(data,pos);end=data.index(b';',pos);ident=int(data[pos+1:end]);pos=end+1
                if ident>0:spaces.append(dict(kind='workspace-id',key=str(ident),title=name,preview=''))
            except (ValueError,IndexError,UnicodeError):break
    return [outputs,windows,spaces]

def selection(reply, groups):
    kind=reply.get('kind');key=str(reply.get('key',''));flags='r' if reply.get('remember') else ''
    if kind=='region':
        match=re.fullmatch(r'(-?\d+),(-?\d+),(\d+),(\d+)',key)
        if not match:return ''
        x,y,w,h=map(int,match.groups());areas=[]
        for m in groups[0]:
            left=max(x,m['x']);top=max(y,m['y']);right=min(x+w,m['x']+m['w']);bottom=min(y+h,m['y']+m['h'])
            if right>left and bottom>top:areas.append(((right-left)*(bottom-top),m,left,top,right-left,bottom-top))
        if not areas:return ''
        _,m,x,y,w,h=max(areas,key=lambda a:a[0]);value=f"region:{m['key']}@{x-m['x']},{y-m['y']},{w},{h}"
    else:
        if not any(item['kind']==kind and item['key']==key for group in groups for item in group):return ''
        value=f'{kind}:{key}'
    if any(c in value for c in '\r\n'):return ''
    return '[SELECTION]'+flags+'/'+value

def show_picker(command, env):
    child=subprocess.Popen(command,env=env,stdout=sys.stderr,start_new_session=True)
    def cancel(signum, _frame):raise SystemExit(128+signum)
    previous=signal.signal(signal.SIGTERM,cancel)
    try:
        child.wait(timeout=600)
    except subprocess.TimeoutExpired:
        pass
    finally:
        if child.poll() is None:
            child.terminate()
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        signal.signal(signal.SIGTERM,previous)


def main():
    groups=sources(os.environ)
    with tempfile.TemporaryDirectory(prefix='quickintosh-share-') as folder:
        root=Path(folder); response=root/'response.json'
        # Capture before mapping the picker. Limit image size and capture time;
        # failure leaves a neutral source card rather than blocking selection.
        monitors=json.loads(run(['hyprctl','monitors','-j']) or '[]')
        clients=json.loads(run(['hyprctl','clients','-j']) or '[]')
        for i,m in enumerate(groups[0]):
            info=next((v for v in monitors if v['name']==m['key']),{})
            m['subtitle']=info.get('description','')+f" · {m['w']} × {m['h']}"
            path=root/f'display-{i}.png'
            run(['grim','-s','0.35','-o',m['key'],str(path)],2)
            if path.exists():
                m['preview']=path.as_uri()
                for item in groups[2]:
                    if item['title']==str(info.get('activeWorkspace',{}).get('name','')):
                        item['preview']=m['preview']
        for item in groups[2]:
            members=[c for c in clients if str(c.get('workspace',{}).get('name',''))==item['title'] and c.get('mapped')]
            item['subtitle']=' · '.join(dict.fromkeys(c.get('class','') for c in members)) or item.get('subtitle','')
        config=root/'sources.json';config.write_text(json.dumps(dict(groups=groups,remember='--allow-token' in sys.argv,portuguese=os.environ.get('LANG','').startswith('pt'))))
        env=dict(os.environ,QI_SHARE_DATA=str(config),QI_SHARE_RESPONSE=str(response),QT_QUICK_CONTROLS_STYLE='Basic')
        if env.get('WAYLAND_DISPLAY'):env.update(XDG_SESSION_TYPE='wayland',QT_QPA_PLATFORM='wayland')
        show_picker([os.environ['QI_SHARE_QS'],'-p',str(Path(__file__).with_name('picker.qml'))],env)
        if response.exists():
            try:answer=selection(json.loads(response.read_text()),groups)
            except (ValueError,TypeError):answer=''
            if answer:print(answer,flush=True)
if __name__=='__main__':main()
