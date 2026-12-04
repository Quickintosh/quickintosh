"""Private local controller. Never reads a browser or Codex credential store."""
from pathlib import Path
import argparse,fcntl,json,os,subprocess,sys,time,urllib.request,urllib.error
HERE=Path(__file__).resolve().parent
RUNTIME=Path(os.environ.get('XDG_RUNTIME_DIR','/tmp/quickintosh-'+str(os.getuid())))/'quickintosh-intelligence'

def request(connection,path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request('http://127.0.0.1:'+str(connection['port'])+path,data=data,headers={'Authorization':'Bearer '+connection['access'],'Content-Type':'application/json'},method='POST' if body is not None else 'GET')
    try:
        with urllib.request.urlopen(req,timeout=20) as response:return json.load(response)
    except urllib.error.HTTPError as error:
        try:result=json.load(error)
        except ValueError:result={}
        return {'error':result.get('error','request_failed'),'message':result.get('message','Unable to connect to ChatGPT. Please try again.'),'httpStatus':error.code}

def ensure():
    RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (RUNTIME/'startup.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        def existing():
            try:
                connection=json.loads((RUNTIME/'connection.json').read_text())
                if not isinstance(connection['port'],int) or not 0<connection['port']<65536:return
                if request(connection,'/health').get('ready'):return connection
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
    p=argparse.ArgumentParser();p.add_argument('action',choices=['status','login','logout','models','preferences','open']);p.add_argument('--value');p.add_argument('--mode',choices=['voice','text'],default='voice');args=p.parse_args()
    connection=ensure()
    if args.action=='open':
        subprocess.Popen([os.environ.get('QUICKINTOSH_INTELLIGENCE_PYTHON',sys.executable),str(HERE/'app.py'),'--mode',args.mode],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return
    result=request(connection,'/api/'+args.action,{'model':args.value} if args.action=='preferences' and args.value else {} if args.action in ['login','logout'] else None)
    if args.action=='login' and result.get('verificationUrl'):
        from urllib.parse import urlparse
        url=result['verificationUrl'];parsed=urlparse(url)
        if parsed.scheme=='https' and parsed.hostname=='auth.openai.com':subprocess.Popen(['xdg-open',url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,urllib.error.URLError) as error:print(json.dumps({'error':'service_unavailable','message':'Unable to start the ChatGPT connection. Please try again.'}));sys.exit(1)
