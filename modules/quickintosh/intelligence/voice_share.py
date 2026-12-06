"""Opt-in voice/microphone mix. Runs off the UI thread; owns and removes its modules."""
import json,os,selectors,signal,subprocess,sys,time
from stream_gain import owned_stream

def pactl(*args):
 return subprocess.check_output(['pactl',*map(str,args)],text=True,stderr=subprocess.DEVNULL,timeout=3).strip()

def run(pid):
 modules=[];moved={};playback={};events=None;previous=None;virtual=None
 def load(name,*args):
  index=pactl('load-module',name,*args);modules.append(index);return index
 def rows(kind):return json.loads(pactl('--format=json','list',kind))
 def index(kind,name):return next(row['index'] for row in rows(kind) if row['name']==name)
 try:
  previous=pactl('get-default-source');output=pactl('get-default-sink')
  # Never capture another monitor: only the user's selected microphone is mixed.
  if previous.endswith('.monitor'):raise RuntimeError('Select a microphone before sharing voice')
  tag='quickintosh_voice_'+str(pid);virtual=tag+'_mic';sink=tag+'_output';mix=tag+'_mix'
  load('module-null-sink','sink_name='+sink,'sink_properties=device.description=Inteligence_Voice')
  load('module-null-sink','sink_name='+mix,'sink_properties=device.description=Inteligence_Microphone_Mix')
  load('module-remap-source','master='+mix+'.monitor','source_name='+virtual,'source_properties="device.description=Inteligence_+_Microphone device.class=filter priority.session=0 node.virtual=true"')
  for source,destination in [(previous,mix),(sink+'.monitor',mix),(sink+'.monitor',output)]:
   load('module-loopback','source='+source,'sink='+destination,'latency_msec=20','source_dont_move=true','sink_dont_move=true')
  source_id=index('sources',previous);virtual_id=index('sources',virtual);sink_id=index('sinks',sink)
  def reconcile():
   for row in rows('sink-inputs'):
    if owned_stream(row,pid) and row['sink']!=sink_id:
     playback.setdefault(row['index'],row['sink']);pactl('move-sink-input',row['index'],sink)
   for row in rows('source-outputs'):
    # Keep the assistant on the physical microphone, so it cannot hear itself.
    if owned_stream(row,pid):
     if row['source']==virtual_id:pactl('move-source-output',row['index'],previous)
    elif row['source']==source_id and row.get('properties',{}).get('media.role')!='filter':
     # Loopbacks belong to this helper's modules and must never be rerouted.
     if str(row.get('owner_module')) in modules:continue
     moved.setdefault(row['index'],row['source']);pactl('move-source-output',row['index'],virtual)
  events=subprocess.Popen(['pactl','subscribe'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
  os.set_blocking(events.stdout.fileno(),False);selector=selectors.DefaultSelector();selector.register(events.stdout,selectors.EVENT_READ)
  reconcile()
  pending=0;buffer=b''
  while os.getppid()!=1:
   for key,_ in selector.select(timeout=max(0,pending-time.monotonic()) if pending else 2):
    chunk=os.read(key.fd,65536)
    if not chunk:return
    buffer+=chunk;lines=buffer.split(b'\n');buffer=lines.pop()[-4096:]
    if any(b'on sink-input' in line or b'on source-output' in line for line in lines):pending=pending or time.monotonic()+.1
   if pending and time.monotonic()>=pending:pending=0;reconcile()
 finally:
  if events:events.terminate();events.wait(timeout=3)
  def safe(*args):
   try:return pactl(*args)
   except (OSError,subprocess.SubprocessError):return None
  for kind,records,listing,target in [('source-output',moved,'source-outputs','source'),('sink-input',playback,'sink-inputs','sink')]:
   if not records:continue
   try:current={row['index']:row[target] for row in json.loads(safe('--format=json','list',listing) or '[]')}
   except (ValueError,TypeError):current={}
   expected=virtual_id if target=='source' else sink_id
   for stream,destination in records.items():
    if current.get(stream)==expected:safe('move-'+kind,stream,destination)
  for module in reversed(modules):safe('unload-module',module)

if __name__=='__main__':
 def stop(*_):raise SystemExit(0)
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:run(int(sys.argv[1]))
 except (OSError,subprocess.SubprocessError,RuntimeError):
  print('Inteligence microphone sharing is unavailable on this audio device.',file=sys.stderr);sys.exit(1)
