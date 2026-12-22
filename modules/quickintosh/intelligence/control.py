"""Private local controller. Never reads a browser or Codex credential store."""
from pathlib import Path
import argparse,json,os,sys
HERE=Path(__file__).resolve().parent
RUNTIME=Path(os.environ.get('XDG_RUNTIME_DIR','/tmp/quickintosh-'+str(os.getuid())))/'quickintosh-intelligence'

def request(connection,path,body=None):
    import urllib.request,urllib.error
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request('http://127.0.0.1:'+str(connection['port'])+path,data=data,headers={'Authorization':'Bearer '+connection['access'],'Content-Type':'application/json'},method='POST' if body is not None else 'GET')
    try:
        with urllib.request.urlopen(req,timeout=20) as response:return json.load(response)
    except urllib.error.HTTPError as error:
        try:result=json.load(error)
        except ValueError:result={}
        return {'error':result.get('error','request_failed'),'message':result.get('message','Unable to connect to ChatGPT. Please try again.'),'httpStatus':error.code}

def runtime_revision():
    import hashlib
    digest=hashlib.sha256((str(HERE)+'\0').encode())
    for name in ['server.mjs','app.js','style.css','voice-output.mjs','microphone-input.mjs','control.py']:
        digest.update((HERE/name).read_bytes())
    return digest.hexdigest()

def retire_stale(connection,health):
    """Replace only our idle service; never terminate a running user task."""
    import signal,time
    pid=health.get('pid')
    if not isinstance(pid,int) or pid<=1:return False
    proc=Path('/proc')/str(pid)
    try:
        if proc.stat().st_uid!=os.getuid():return False
        args=(proc/'cmdline').read_bytes().split(b'\0')
        if not any(Path(a.decode(errors='ignore')).name=='server.mjs' and Path(a.decode(errors='ignore')).parent.name=='intelligence' for a in args):return False
        status=request(connection,'/api/harness/status')
        if status.get('error') or status.get('active'):return False
        try:
            if json.loads((RUNTIME/'popup-state.json').read_text()).get('visible'):return False
        except (OSError,ValueError):pass
        os.kill(pid,signal.SIGTERM)
        for _ in range(100):
            try:
                if (proc/'stat').read_text().split(') ',1)[1].split()[0]=='Z':return True
            except OSError:return True
            time.sleep(.05)
        return False
    except (OSError,ValueError,IndexError):return False

def ensure():
    import fcntl,subprocess,time
    RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (RUNTIME/'startup.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        def existing():
            try:
                connection=json.loads((RUNTIME/'connection.json').read_text())
                if not isinstance(connection['port'],int) or not 0<connection['port']<65536:return
                health=request(connection,'/health')
                if health.get('ready'):
                    if health.get('revision')==runtime_revision():return connection
                    if not retire_stale(connection,health):return connection
            except (OSError,ValueError,KeyError):pass
        connection=existing()
        if connection:return connection
        log=RUNTIME/'service.log'
        with log.open('ab') as stream:
            os.chmod(log,0o600)
            process=subprocess.Popen([os.environ.get('QUICKINTOSH_INTELLIGENCE_NODE','node'),str(HERE/'server.mjs')],stdout=stream,stderr=stream,start_new_session=True)
        for _ in range(60):
            connection=existing()
            if connection:return connection
            if process.poll() is not None:raise RuntimeError('The ChatGPT service could not start.')
            time.sleep(.05)
        raise RuntimeError('The ChatGPT service did not become ready.')

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['draft','status','login','logout','models','preferences','open','close','music','web-catalog','web-status','web-login','web-logout','features','harness-status','harness-configure','harness-connect','harness-disconnect','harness-cancel','history-list','history-create','history-select','history-messages','history-update','history-delete','history-clear','history-export']);p.add_argument('--stdin',action='store_true');p.add_argument('--value');p.add_argument('--voice');p.add_argument('--mode',choices=['voice','text'],default='voice');args=p.parse_args()
    if args.action=='draft':
        from popup_ipc import command
        text=json.loads(sys.stdin.readline(160000))
        if isinstance(text,str) and text.strip():
            command('draft','text',{'text':text[:12000]})
        return
    if args.action=='music':
        from popup_ipc import command
        data=json.load(sys.stdin)
        command('music','voice',{'track':data})
        return
    if args.action in ['open','close']:
        from popup_ipc import command
        command('toggle' if args.action=='open' else 'close',args.mode)
        return
    connection=ensure()
    if args.action=='web-catalog':
        print(json.dumps(request(connection,'/api/web-catalog',{} if args.value=='refresh' else None)));return
    if args.action=='web-login':
        import subprocess
        subprocess.Popen([os.environ.get('QUICKINTOSH_INTELLIGENCE_PYTHON',sys.executable),str(HERE/'web_login.py')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        print(json.dumps({'status':'pending'}));return
    if args.action in ['web-status','web-logout']:
        if args.action=='web-logout':
            import urllib.request
            req=urllib.request.Request('http://127.0.0.1:'+str(connection['port'])+'/api/web-account',headers={'Authorization':'Bearer '+connection['access']},method='DELETE')
            with urllib.request.urlopen(req,timeout=5):pass
        print(json.dumps(request(connection,'/api/web-account')));return
    if args.action=='features' or args.action.startswith('harness-') or args.action.startswith('history-'):
        data=json.loads(sys.stdin.readline(200000)) if args.stdin else None
        if args.action=='features':path='/api/features'
        elif args.action.startswith('harness-'):path='/api/harness/'+args.action.split('-',1)[1]
        else:
            action=args.action.split('-',1)[1];path='/api/history/'+('active' if action=='select' else action)
            if args.value:data={'select' if action=='select' else 'id':args.value}
            if action in ['create','clear'] and data is None:data={}
        result=request(connection,path,data)
        if args.action=='history-export' and not result.get('error'):
            output=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'quickintosh/intelligence/exports';output.mkdir(parents=True,exist_ok=True,mode=0o700)
            target=output/(result['chat']['id']+'.json');target.write_text(json.dumps(result,ensure_ascii=False,indent=2));target.chmod(0o600);result={'path':str(target)}
        if args.action in ['history-select','history-create']:
            from popup_ipc import command
            command('refresh',args.mode)
        print(json.dumps(result,ensure_ascii=False));return
    if args.action=='preferences' and args.stdin:
        print(json.dumps(request(connection,'/api/preferences',json.loads(sys.stdin.readline(4096)))));return
    result=request(connection,'/api/'+args.action,{**({'model':args.value} if args.value else {}),**({'voice':args.voice} if args.voice else {})} if args.action=='preferences' and (args.value or args.voice) else {} if args.action in ['login','logout'] else None)
    if args.action=='login' and result.get('verificationUrl'):
        import subprocess
        from urllib.parse import urlparse
        url=result['verificationUrl'];parsed=urlparse(url)
        if parsed.scheme=='https' and parsed.hostname=='auth.openai.com':subprocess.Popen(['xdg-open',url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError) as error:print(json.dumps({'error':'service_unavailable','message':'Unable to start the ChatGPT connection. Please try again.'}));sys.exit(1)
