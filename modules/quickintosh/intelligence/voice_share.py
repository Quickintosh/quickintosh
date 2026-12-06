"""Opt-in per-capture microphone interceptor; never changes default devices."""
import json,os,selectors,signal,subprocess,sys,time,shutil
from stream_gain import owned_stream
ROUTER_ID='org.quickintosh.Intelligence.AudioRouter'

def pactl(*args):
 return subprocess.check_output(['pactl',*map(str,args)],text=True,stderr=subprocess.DEVNULL,timeout=3).strip()

def run(pid,share=True,listen=False):
 modules=[];moved={};playback={};events=None;mixes={};direct_links=set()
 direct=shutil.which('pw-link') and shutil.which('pw-dump') and 'PipeWire' in pactl('info')
 def load(name,*args):
  module=pactl('load-module',name,*args);modules.append(module);return module
 def rows(kind):return json.loads(pactl('--format=json','list',kind))
 def index(kind,name):return next(row['index'] for row in rows(kind) if row['name']==name)
 def loop(source,sink):
  props='"application.id='+ROUTER_ID+' media.role=filter"'
  return load('module-loopback','source='+source,'sink='+sink,'latency_msec=60','rate=48000','source_dont_move=true','sink_dont_move=true','source_output_properties='+props,'sink_input_properties='+props)
 try:
  output=pactl('get-default-sink');tag='quickintosh_voice_'+str(pid);sink=tag+'_output'
  sink_id=None
  if not direct:
   load('module-null-sink','sink_name='+sink,'rate=48000','sink_properties=device.description=Inteligence_Voice')
   sink_id=index('sinks',sink);loop(sink+'.monitor',output)
  def mix_for(source):
   source_id=source['index']
   if source_id not in mixes:
    mix=tag+'_mix_'+str(source_id);virtual=tag+'_mic_'+str(source_id)
    load('module-null-sink','sink_name='+mix,'rate=48000','sink_properties=device.description=Inteligence_Microphone_Mix')
    load('module-remap-source','master='+mix+'.monitor','source_name='+virtual,'rate=48000','source_properties="device.description=Inteligence_+_Microphone device.class=filter priority.session=0 node.virtual=true"')
    loop(source['name'],mix);loop(sink+'.monitor',mix)
    mixes[source_id]={'name':virtual,'index':index('sources',virtual)}
   return mixes[source_id]
  def move(kind,stream,destination):
   # Streams routinely disappear between listing and moving (WebRTC reconnects).
   # A vanished stream must not tear down every active call's audio graph.
   try:pactl('move-'+kind,stream,destination);return True
   except subprocess.CalledProcessError:return False
  def link_calls(captures,listening):
   graph=json.loads(subprocess.check_output(['pw-dump'],text=True,timeout=3))
   ports=[row for row in graph if row.get('type')=='PipeWire:Interface:Port']
   output_nodes={int(row.get('properties',{}).get('object.id',-1)) for row in rows('sink-inputs') if owned_stream(row,pid)}
   outputs=[row for row in ports if int(row.get('info',{}).get('props',{}).get('node.id',-1)) in output_nodes and row.get('info',{}).get('direction')=='output']
   voice_outputs=outputs
   # Native application monitor ports exclude assistant playback and router loops.
   playback_nodes={int(row.get('properties',{}).get('object.id',-1)) for row in rows('sink-inputs') if not owned_stream(row,pid) and (row.get('properties') or {}).get('application.id')!=ROUTER_ID and str((row.get('properties') or {}).get('application.process.id','')).isdigit()}
   system_outputs=[row for row in ports if int(row.get('info',{}).get('props',{}).get('node.id',-1)) in playback_nodes and row.get('info',{}).get('direction')=='output']
   nodes={int(row.get('properties',{}).get('object.id',-1)) for row in captures+listening}
   listening_nodes={int(row.get('properties',{}).get('object.id',-1)) for row in listening}
   inputs=[row for row in ports if int(row.get('info',{}).get('props',{}).get('node.id',-1)) in nodes and row.get('info',{}).get('direction')=='input']
   existing={(row.get('info',{}).get('output-port-id'),row.get('info',{}).get('input-port-id')) for row in graph if row.get('type')=='PipeWire:Interface:Link'}
   for target in inputs:
    outputs=system_outputs if int(target.get('info',{}).get('props',{}).get('node.id',-1)) in listening_nodes else voice_outputs
    channel=target.get('info',{}).get('props',{}).get('audio.channel')
    matching=[row for row in outputs if row.get('info',{}).get('props',{}).get('audio.channel')==channel]
    if not matching:
     # One channel per playback node for mono inputs; never sum correlated L/R
     # twice (which overloads microphone DSP and distorts voiced consonants).
     by_node={}
     for row in outputs:by_node.setdefault(row.get('info',{}).get('props',{}).get('node.id'),row)
     matching=list(by_node.values())
    for source in matching:
     pair=(source['id'],target['id'])
     if pair in existing:continue
     result=subprocess.run(['pw-link','-P','-p',json.dumps({'quickintosh.voice.owner':str(pid)}),str(pair[0]),str(pair[1])],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3)
     if result.returncode==0:direct_links.add(pair)
  def reconcile():
   for row in rows('sink-inputs'):
    if not direct and owned_stream(row,pid) and row['sink']!=sink_id:
     if move('sink-input',row['index'],sink):playback.setdefault(row['index'],row['sink'])
   sources={row['index']:row for row in rows('sources')}
   captures=[];listening=[]
   for row in rows('source-outputs'):
    props=row.get('properties') or {};source=sources.get(row['source'])
    if not source:continue
    if owned_stream(row,pid):
     if listen:listening.append(row)
     continue
    if props.get('application.id')==ROUTER_ID or props.get('media.role')=='filter':continue
    if str(row.get('owner_module')) in modules:continue
    # Internal DSP/filter nodes are not application microphone captures.
    if not str(props.get('application.process.id','')).isdigit():continue
    if props.get('node.virtual') in [True,'true'] or source['name'].startswith(tag) or source['name'].endswith('.monitor'):continue
    if row.get('client') is None:continue
    if not share:continue
    if direct:captures.append(row);continue
    mix=mix_for(source)
    if move('source-output',row['index'],mix['name']):moved[row['index']]={'original':row['source'],'interceptor':mix['index']}
   if direct:link_calls(captures,listening)
  events=subprocess.Popen(['pactl','subscribe'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
  os.set_blocking(events.stdout.fileno(),False);selector=selectors.DefaultSelector();selector.register(events.stdout,selectors.EVENT_READ)
  reconcile();pending=0;buffer=b''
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
  if direct:
   try:
    graph=json.loads(subprocess.check_output(['pw-dump'],text=True,timeout=3))
    for link in graph:
     if link.get('type')=='PipeWire:Interface:Link' and str(link.get('info',{}).get('props',{}).get('quickintosh.voice.owner'))==str(pid):
      subprocess.run(['pw-link','-d',str(link['id'])],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3)
   except (OSError,subprocess.SubprocessError,ValueError):pass
  for kind,records,listing,target in [('source-output',moved,'source-outputs','source'),('sink-input',playback,'sink-inputs','sink')]:
   if not records:continue
   try:current={row['index']:row[target] for row in json.loads(safe('--format=json','list',listing) or '[]')}
   except (ValueError,TypeError):current={}
   for stream,record in records.items():
    expected=record['interceptor'] if target=='source' else sink_id
    destination=record['original'] if target=='source' else record
    if current.get(stream)==expected:safe('move-'+kind,stream,destination)
  for module in reversed(modules):safe('unload-module',module)

if __name__=='__main__':
 def stop(*_):raise SystemExit(0)
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:run(int(sys.argv[1]),'--no-share' not in sys.argv,'--listen' in sys.argv)
 except (OSError,subprocess.SubprocessError,RuntimeError,StopIteration):
  print('Inteligence microphone sharing is unavailable on this audio device.',file=sys.stderr);sys.exit(1)
