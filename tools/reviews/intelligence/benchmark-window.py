"""Real Qt/WebEngine timing and process-tree PSS; private synthetic voice only."""
import os,sys,time,json
from pathlib import Path
import psutil
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QGuiApplication
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE'])
from app import Window,configurePopupEnvironment
from control import ensure
QGuiApplication.setAttribute(Qt.AA_ShareOpenGLContexts);configurePopupEnvironment();app=QGuiApplication(sys.argv)
after=os.environ['QUICKINTOSH_BENCH_KIND']=='after';app.setQuitOnLastWindowClosed(not after)
w=Window(ensure(),'text');frames=0;start=time.monotonic();launch=float(os.environ['QUICKINTOSH_BENCH_LAUNCH']);result={'kind':os.environ['QUICKINTOSH_BENCH_KIND']};ready=False;cycle=0;closing_at=None;reopen_at=None
root=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);here=Path(__file__).parent

def frame():
 global frames
 frames+=1
 if reopen_at and 'warm_frame_ms' not in result:result['warm_frame_ms']=round((time.monotonic()-reopen_at)*1000,2)
w.frameSwapped.connect(frame)
def metrics():
 processes=[psutil.Process()]
 try:processes+=processes[0].children(recursive=True)
 except psutil.Error:pass
 pss=cpu=0;live=0;gpu=0;drm_clients=set()
 for p in processes:
  try:
   if p.status()==psutil.STATUS_ZOMBIE:continue
   pss+=p.memory_full_info().pss;times=p.cpu_times();cpu+=times.user+times.system;live+=1
   for fd in Path('/proc',str(p.pid),'fdinfo').iterdir():
    try:
     fields=dict(line.split(':',1) for line in fd.read_text().splitlines() if ':' in line)
     client=fields.get('drm-client-id');device=fields.get('drm-pdev','')
     if client and (device,client) not in drm_clients:
      drm_clients.add((device,client))
      gpu+=sum(int(value.strip().split()[0]) for key,value in fields.items() if key.startswith('drm-engine-'))
    except (OSError,ValueError):pass
  except (psutil.Error,PermissionError):pass
 return {'pss_mib':round(pss/1048576,2),'cpu_seconds':cpu,'processes':live,'frames':frames,'gpu_engine_ns':gpu}
def js(code,callback=None):w.runJavaScript(code,callback)
def poll():
 js("JSON.stringify({ready:!!document.getElementById('composer') && !!document.getElementById('input').placeholder,state:document.body.dataset.state})",loaded)
def loaded(value):
 global ready
 try:data=json.loads(value)
 except (TypeError,ValueError):QTimer.singleShot(30,poll);return
 if not data.get('ready'):QTimer.singleShot(30,poll);return
 if ready:return
 ready=True;result['cold_ready_ms']=round((time.monotonic()-launch)*1000,2)
 result['open_start']=metrics();QTimer.singleShot(1200,open_sample)
def open_sample():
 print('STEP open_sample',round(time.monotonic()-launch,3),flush=True)
 result['open_end']=metrics()
 # Exercise the real SDK, with a real local peer; inject 1s server-cleanup
 # latency so visual dismissal cannot hide behind a localhost-fast response.
 script=(here/'local-peer.js').read_text().replace("window.qaPeer?.close();return Response.json({closed:true})", "window.qaPeer?.close();await new Promise(resolve=>setTimeout(resolve,1000));return Response.json({closed:true})")
 js(script);js("window.quickintoshMode('voice')")
 QTimer.singleShot(2200,wait_voice)
def wait_voice():
 js("JSON.stringify({state:document.body.dataset.state,peer:window.qaPeer?.connectionState})",voice_ready)
def voice_ready(value):
 try:data=json.loads(value)
 except (ValueError,TypeError):data={}
 if data.get('peer')!='connected' or data.get('state')!='listening':
  result['voice_waits']=result.get('voice_waits',0)+1
  if result['voice_waits']>60:raise RuntimeError('Local WebRTC did not connect')
  QTimer.singleShot(100,wait_voice);return
 result['voice_connected']=True;QTimer.singleShot(200,close_request)
def close_request():
 print('STEP close_request',round(time.monotonic()-launch,3),flush=True)
 global closing_at
 closing_at=time.monotonic();js('window.quickintoshClose()')
def visibility(*_):
 if w.isVisible() or closing_at is None:return
 if 'close_visible_ms' in result:return
 print('STEP hidden',time.monotonic()-launch,flush=True);result['close_visible_ms']=round((time.monotonic()-closing_at)*1000,2)
 if after:QTimer.singleShot(1250,hidden_sample)
w.visibilityChanged.connect(visibility)
def cpu_only():
 total=0
 for process in [psutil.Process(),*psutil.Process().children(recursive=True)]:
  try:times=process.cpu_times();total+=times.user+times.system
  except psutil.Error:pass
 return total
def hidden_sample():
 print('STEP hidden_sample',round(time.monotonic()-launch,3),flush=True)
 result['hidden_start']=metrics();result['hidden_cpu_reference']=cpu_only();QTimer.singleShot(1000,hidden_end)
def hidden_end():
 print('STEP hidden_end',round(time.monotonic()-launch,3),flush=True)
 result['hidden_cpu_seconds_excluding_profiler']=round(cpu_only()-result['hidden_cpu_reference'],4);result['hidden_end']=metrics();result['suspended']=w.rootObject().property('suspended')
 if not result['suspended']:raise RuntimeError('Hidden WebEngine must be frozen')
 global reopen_at
 reopen_at=time.monotonic();w.reopen('text');QTimer.singleShot(5,warm_ready)
def warm_ready():
 print('STEP warm_ready',round(time.monotonic()-launch,3),flush=True)
 js("JSON.stringify({state:document.body.dataset.state,hidden:document.getElementById('input').hidden,error:!document.getElementById('error').hidden})",finish_warm)
def finish_warm(value):
 print('STEP finish_warm',round(time.monotonic()-launch,3),flush=True)
 data=json.loads(value)
 if data['hidden']:
  if time.monotonic()-reopen_at>3:raise RuntimeError('Reopen did not switch mode')
  QTimer.singleShot(5,warm_ready);return
 assert not data['error'],data
 result['warm_ready_ms']=round((time.monotonic()-reopen_at)*1000,2)
 # Idle TTL is shortened only by the private review environment.
 result['warm_same_process']=True;w.dismiss()
def exiting():
 print('STEP exiting',round(time.monotonic()-launch,3),flush=True)
 result['elapsed_ms']=round((time.monotonic()-launch)*1000,2);result['exit_metrics']=metrics()
 (root/'metrics.json').write_text(json.dumps(result,indent=2));print('BENCHMARK',json.dumps(result),flush=True)
app.aboutToQuit.connect(exiting)
w.show();QTimer.singleShot(30,poll)
QTimer.singleShot(25000,lambda:QGuiApplication.exit(2))
app.exec()
