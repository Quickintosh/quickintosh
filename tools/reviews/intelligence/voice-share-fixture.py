"""Measure PCM received by real call capture streams on private PulseAudio/PipeWire.
PipeWire hardware discovery is disabled; no connection to the user's audio server.
"""
import json,os,subprocess,tempfile,time,sys,math,struct,threading
from pathlib import Path
repo=Path(__file__).resolve().parents[3];backend='pipewire' if '--pipewire' in sys.argv else 'pulseaudio';direct=backend=='pipewire'
with tempfile.TemporaryDirectory(prefix='qi-voice-share-') as folder:
 root=Path(folder);runtime=root/'runtime';runtime.mkdir(mode=0o700);config=root/'config';config.mkdir()
 env=dict(os.environ,HOME=folder,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=str(config),XDG_CONFIG_DIRS='/nonexistent',PIPEWIRE_RUNTIME_DIR=str(runtime),DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',XDG_STATE_HOME=str(root/'state'),PIPEWIRE_REMOTE='pipewire-0',PULSE_SERVER='unix:'+str(runtime/'pulse/native'))
 daemons=[];processes=[];files=[];share=None
 def start(command,**kwargs):
  p=subprocess.Popen(command,env=kwargs.pop('env',env),stderr=(root/(str(len(processes))+'.log')).open('wb'),**kwargs);processes.append(p);return p
 def ctl(*args):return subprocess.check_output(['pactl',*map(str,args)],env=env,text=True,stderr=subprocess.DEVNULL,timeout=3).strip()
 def rows(kind):return json.loads(ctl('--format=json','list',kind))
 def until(check):
  deadline=time.monotonic()+20
  while time.monotonic()<deadline:
   try:
    result=check()
    if result:return result
   except (subprocess.SubprocessError,StopIteration):pass
   if share and share.poll() is not None:raise AssertionError('Router exited: '+str(share.returncode))
   time.sleep(.05)
  raise AssertionError('Timed out waiting for '+backend+' routing: '+json.dumps([{k:r.get(k) for k in ['index','source','client','owner_module']} for r in rows('source-outputs')]))
 def capture(identity,device=None):
  path=root/(identity+'.pcm');audio=path.open('wb');files.append(audio)
  command=['parec','--raw','--format=s16le','--rate=16000','--channels=1','--latency-msec=20']+(['--device='+device] if device else [])
  p=start(command,env=dict(env,PULSE_PROP='application.id='+identity),stdout=audio);return p,path
 def player(identity,device=None):
  return start(['pacat','--playback','--raw','--format=s16le','--rate=16000','--channels=1','--latency-msec=20']+(['--device='+device] if device else []),env=dict(env,PULSE_PROP='application.id='+identity),stdin=subprocess.PIPE,stdout=subprocess.DEVNULL)
 def source_of(identity):
  row=next(r for r in rows('source-outputs') if r.get('properties',{}).get('application.id')==identity)
  return next(r['name'] for r in rows('sources') if r['index']==row['source'])
 def energy(path,frequency):
  raw=path.read_bytes();samples=struct.unpack('<'+'h'*(len(raw)//2),raw[:len(raw)//2*2]);n=len(samples)
  if not n:return 0
  real=sum(v*math.cos(2*math.pi*frequency*i/16000) for i,v in enumerate(samples));imag=sum(v*math.sin(2*math.pi*frequency*i/16000) for i,v in enumerate(samples))
  return 2*math.hypot(real,imag)/n
 try:
  if backend=='pipewire':
   wp=config/'wireplumber/wireplumber.conf.d';wp.mkdir(parents=True)
   (wp/'99-private.conf').write_text('wireplumber.profiles = { main = { monitor.alsa = disabled monitor.alsa-midi = disabled monitor.bluez = disabled monitor.bluez-midi = disabled monitor.v4l2 = disabled monitor.libcamera = disabled support.logind = disabled support.reserve-device = disabled } }')
   for command in [['pipewire'],['pipewire-pulse'],['wireplumber']]:daemons.append(start(command,stdout=subprocess.DEVNULL))
  else:
   (runtime/'pulse').mkdir()
   daemons.append(start(['pulseaudio','-n','--daemonize=no','--use-pid-file=no','--exit-idle-time=-1','--disable-shm=true','--log-level=error','--load=module-native-protocol-unix socket='+str(runtime/'pulse/native')+' auth-anonymous=1'],stdout=subprocess.DEVNULL))
  until(lambda:ctl('info'))
  for sink in ['speakers','physical_pcm','processed_pcm']:ctl('load-module','module-null-sink','sink_name='+sink)
  for name,master in [('microphone','physical_pcm'),('processed_microphone','processed_pcm')]:ctl('load-module','module-remap-source','master='+master+'.monitor','source_name='+name)
  ctl('set-default-source','microphone');ctl('set-default-sink','speakers');original_modules=len(rows('modules'))
  raw_call,raw_pcm=capture('org.fixture.RawCall')
  processed_call,processed_pcm=capture('org.fixture.ProcessedCall','processed_microphone')
  assistant_capture,assistant_pcm=capture('org.quickintosh.Intelligence')
  voice=player('org.quickintosh.Intelligence');foreign=player('org.fixture.Music');physical=player('org.fixture.Physical','physical_pcm');processed=player('org.fixture.Processed','processed_pcm')
  until(lambda:source_of('org.fixture.ProcessedCall')=='processed_microphone')
  router=os.environ.get('QUICKINTOSH_VOICE_ROUTER',str(repo/'modules/quickintosh/intelligence/voice_share.py'))
  share=start([sys.executable,router,str(os.getpid())]+(['--listen'] if '--listen' in sys.argv else []),stdout=subprocess.DEVNULL)
  tag='quickintosh_voice_'+str(os.getpid())
  if direct:
   time.sleep(1)
   assert source_of('org.fixture.RawCall')=='microphone' and source_of('org.fixture.ProcessedCall')=='processed_microphone'
   assistant_output=next(r for r in rows('sink-inputs') if r.get('properties',{}).get('application.id')=='org.quickintosh.Intelligence')
   assert assistant_output['sink']==next(r['index'] for r in rows('sinks') if r['name']=='speakers'),'Native playback must never be rerouted'
  else:until(lambda:source_of('org.fixture.RawCall').startswith(tag+'_mic') and source_of('org.fixture.ProcessedCall').startswith(tag+'_mic'))
  assert source_of('org.fixture.RawCall')!=source_of('org.fixture.ProcessedCall')
  assert ctl('get-default-source')=='microphone';assert source_of('org.quickintosh.Intelligence')=='microphone'
  if direct:
   graph=json.loads(subprocess.check_output(['pw-dump'],env=env,text=True))
   nodes={row['id']:row.get('info',{}).get('props',{}).get('node.name') for row in graph if row.get('type')=='PipeWire:Interface:Node'}
   call_nodes={int(row.get('properties',{}).get('object.id',-1)) for row in rows('source-outputs') if row.get('properties',{}).get('application.id') in ['org.fixture.RawCall','org.fixture.ProcessedCall']}
   for node in call_nodes:
    incoming=[row.get('info',{}).get('output-node-id') for row in graph if row.get('type')=='PipeWire:Interface:Link' and row.get('info',{}).get('input-node-id')==node]
    assert any(nodes.get(origin) in ['microphone','processed_microphone'] for origin in incoming),'Original microphone links were removed'
    voice_nodes={int(row.get('properties',{}).get('object.id',-1)) for row in rows('sink-inputs') if row.get('properties',{}).get('application.id')=='org.quickintosh.Intelligence'}
    assert any(origin in voice_nodes for origin in incoming),'Voice link missing'
  # Measure samples received by the calls themselves, not a separate mix monitor.
  def feed(p,hz):
   pcm=b''.join(struct.pack('<h',int(5000*math.sin(2*math.pi*hz*i/16000))) for i in range(16000))
   p.stdin.write(pcm);p.stdin.flush()
  time.sleep(.3);threads=[threading.Thread(target=feed,args=item) for item in [(voice,660),(physical,220),(processed,440),(foreign,880)]]
  for t in threads:t.start()
  for t in threads:t.join(timeout=5);assert not t.is_alive()
  time.sleep(2)
  measurements={}
  for label,path,mic,other in [('raw_call',raw_pcm,220,440),('processed_call',processed_pcm,440,220),('assistant_microphone',assistant_pcm,220,660)]:
   values={str(hz):round(energy(path,hz),2) for hz in [220,440,660,880]};measurements[label]=values
   assert values[str(mic)]>30,(label,values)
   if label!='assistant_microphone':assert values['660']>30,(label,values)
   assert values[str(other)]<max(20,values[str(mic)]*.1),(label,values)
   if label=='assistant_microphone' and '--listen' in sys.argv:assert values['880']>30,(label,values)
   else:assert values['880']<max(20,values[str(mic)]*.1),(label,values)
  new_call,_=capture('org.fixture.NewCall','processed_microphone');until(lambda:source_of('org.fixture.NewCall')=='processed_microphone' if direct else source_of('org.fixture.NewCall').startswith(tag+'_mic'))
  assert ctl('get-default-source')=='microphone'
  # Sustain continuous audio while calls repeatedly connect/disconnect.
  if '--stress' in sys.argv:
   import concurrent.futures
   def churn():
    for cycle in range(40):
     temporary=start(['parec','--raw','--device=processed_microphone'],env=dict(env,PULSE_PROP='application.id=org.fixture.Reconnect'),stdout=subprocess.DEVNULL)
     time.sleep(.03);temporary.terminate();temporary.wait(timeout=3)
   with concurrent.futures.ThreadPoolExecutor() as executor:
    changing=executor.submit(churn)
    position=raw_pcm.stat().st_size
    pcm=b''.join(struct.pack('<h',int(5000*math.sin(2*math.pi*660*i/16000))) for i in range(1600))
    for cycle in range(200):
     voice.stdin.write(pcm);voice.stdin.flush();time.sleep(.1)
     assert share.poll() is None,'Router stopped during WebRTC reconnects'
    changing.result(timeout=8)
   time.sleep(.5);raw=raw_pcm.read_bytes()[position:];values=struct.unpack('<'+'h'*(len(raw)//2),raw[:len(raw)//2*2])
   rms=[math.sqrt(sum(v*v for v in values[i:i+1600])/1600) for i in range(0,len(values)-1600,1600)]
   active=[i for i,v in enumerate(rms) if v>100]
   assert active,'No sustained voice received'
   gaps=sum(v<100 for v in rms[active[0]:active[-1]+1]);assert gaps<=2,('100ms audio gaps',gaps,rms)
   print('PASS 20-second continuous call capture with 40 reconnects; interior 100ms gaps:',gaps)
  # Preserve a manual per-call input change made while the interceptor is active.
  call=next(r for r in rows('source-outputs') if r.get('properties',{}).get('application.id')=='org.fixture.RawCall')
  if not direct:ctl('move-source-output',call['index'],'processed_microphone')
  if not direct:until(lambda:source_of('org.fixture.RawCall')=='processed_microphone')
  share.terminate();assert share.wait(timeout=8)==0;share=None
  until(lambda:len(rows('modules'))==original_modules)
  until(lambda:source_of('org.fixture.RawCall')==('microphone' if direct else 'processed_microphone') and source_of('org.fixture.ProcessedCall')=='processed_microphone')
  assert source_of('org.fixture.NewCall')=='processed_microphone';assert ctl('get-default-source')=='microphone'
  assert not any(r['name'].startswith(tag) for r in rows('sources')+rows('sinks'))
  print(json.dumps({'backend':backend,'measured_pcm_amplitudes':measurements,'default_input_preserved':True,'manual_call_selection_preserved':True,'modules_cleaned_up':True}))
  print('PASS actual call PCM: raw and processed microphones + assistant voice; foreign audio excluded; assistant cannot hear its own voice; new calls intercepted')
 finally:
  if share and share.poll() is None:share.terminate();share.wait(timeout=8)
  for p in reversed(processes):
   if p.poll() is None:p.terminate()
  for p in reversed(processes):
   try:p.wait(timeout=4)
   except subprocess.TimeoutExpired:p.kill();p.wait()
  for f in files:f.close()
