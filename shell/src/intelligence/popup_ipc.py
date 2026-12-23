"""Lightweight popup commands: no Qt import and no account/network request."""
from pathlib import Path
import os,json,socket,uuid,fcntl,subprocess,sys
RUNTIME=Path(os.environ.get('XDG_RUNTIME_DIR','/tmp/quickintosh-'+str(os.getuid())))/'quickintosh-intelligence'

def write_intent(action,mode='text',extra=None):
    RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
    value={'id':uuid.uuid4().hex,'action':action,'mode':mode,**(extra or {})}
    path=RUNTIME/'popup-intent.json';temp=path.with_name(path.name+'.'+value['id'])
    temp.write_text(json.dumps(value));temp.chmod(0o600);temp.replace(path)
    return value

def send_intent(value):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
            client.settimeout(.15);client.connect(str(RUNTIME/'window.sock'))
            client.sendall(json.dumps(value).encode()+b'\n')
            return True
    except (OSError,ValueError):return False

def process_alive(pid):
    try:
        process=Path('/proc')/str(int(pid))
        if process.joinpath('stat').read_text().split(') ',1)[1].split()[0]=='Z':return False
        return str(Path(__file__).with_name('app.py')).encode() in process.joinpath('cmdline').read_bytes().split(b'\0')
    except (OSError,ValueError,IndexError):return False

def command(action,mode='text',extra=None):
    RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (RUNTIME/'popup-startup.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        value=write_intent(action,mode,extra)
        if send_intent(value) or action in ['close','refresh']:return
        launch=RUNTIME/'popup-process.json'
        try:
            pid=json.loads(launch.read_text())['pid']
            if not process_alive(pid):raise ProcessLookupError('Popup is no longer running')
            # The running process watches the same intent file. Do not launch
            # duplicate Qt engines during initialization or a busy event loop.
            return
        except (OSError,ValueError,KeyError,TypeError):pass
        log=RUNTIME/'popup.log'
        with log.open('ab') as stream:
            log.chmod(0o600)
            process=subprocess.Popen([os.environ.get('QUICKINTOSH_INTELLIGENCE_PYTHON',sys.executable),str(Path(__file__).with_name('app.py')),'--mode',mode],start_new_session=True,stdout=stream,stderr=stream)
        launch.write_text(json.dumps({'pid':process.pid}));launch.chmod(0o600)
