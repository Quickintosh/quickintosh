"""Real audio routing and cleanup against a private PulseAudio daemon."""
import json,os,subprocess,tempfile,time,signal,sys,math,struct
from pathlib import Path
repo=Path(__file__).resolve().parents[3]
with tempfile.TemporaryDirectory(prefix='qi-voice-share-') as folder:
 root=Path(folder);(root/'runtime').mkdir(mode=0o700)
 env=dict(os.environ,HOME=folder,XDG_RUNTIME_DIR=str(root/'runtime'),PULSE_SERVER='unix:'+str(root/'pulse.sock'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
 processes=[];share=None
 daemon=subprocess.Popen(['pulseaudio','-n','--daemonize=no','--use-pid-file=no','--exit-idle-time=-1','--disable-shm=true','--log-level=error','--load=module-native-protocol-unix socket='+str(root/'pulse.sock')+' auth-anonymous=1','--load=module-null-sink sink_name=speakers','--load=module-null-sink sink_name=physical','--load=module-remap-source master=physical.monitor source_name=microphone'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 def ctl(*args):return subprocess.check_output(['pactl',*map(str,args)],env=env,text=True,stderr=subprocess.DEVNULL,timeout=3).strip()
 def rows(kind):return json.loads(ctl('--format=json','list',kind))
 def until(check):
  deadline=time.monotonic()+20
  while time.monotonic()<deadline:
   try:
    result=check()
    if result:return result
   except (subprocess.SubprocessError,StopIteration):pass
   time.sleep(.05)
  raise AssertionError('Timed out waiting for private audio routing')
 try:
  until(lambda:rows('sinks'));ctl('set-default-source','microphone');ctl('set-default-sink','speakers')
  original_modules=len(rows('modules'))
  # Existing call, assistant microphone and assistant output, plus unrelated music.
  for command,identity in [(['parec','--raw'],'org.fixture.Call'),(['parec','--raw'],'org.quickintosh.Intelligence'),(['pacat','--playback','--raw','--latency-msec=20','--format=s16le','--rate=44100','--channels=2'],'org.quickintosh.Intelligence'),(['pacat','--playback','--raw','--latency-msec=20','--format=s16le','--rate=44100','--channels=2'],'org.fixture.Music')]:
   p=subprocess.Popen(command,env=dict(env,PULSE_PROP='application.id='+identity),stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);processes.append(p)
  until(lambda:len(rows('sink-inputs'))==2 and len([r for r in rows('source-outputs') if r.get('properties',{}).get('application.id')])==2)
  share=subprocess.Popen([sys.executable,str(repo/'modules/quickintosh/intelligence/voice_share.py'),str(os.getpid())],env=env,stderr=subprocess.PIPE)
  name='quickintosh_voice_'+str(os.getpid());until(lambda:ctl('get-default-source')==name+'_mic')
  def routed():
   sources={r['index']:r['name'] for r in rows('sources')};sinks={r['index']:r['name'] for r in rows('sinks')}
   recording={r.get('properties',{}).get('application.id'):sources[r['source']] for r in rows('source-outputs')}
   playing={r.get('properties',{}).get('application.id'):sinks[r['sink']] for r in rows('sink-inputs')}
   return recording.get('org.fixture.Call')==name+'_mic' and recording.get('org.quickintosh.Intelligence')=='microphone' and playing.get('org.quickintosh.Intelligence')==name+'_output' and playing.get('org.fixture.Music')=='speakers'
  until(routed)
  # Confirm actual voice samples reach the virtual microphone (not just graph links).
  captured=root/'mixed.pcm'
  with captured.open('wb') as audio:
   recorder=subprocess.Popen(['parec','--device='+name+'_mic','--raw','--format=s16le','--rate=16000','--channels=1','--latency-msec=20'],env=env,stdout=audio,stderr=subprocess.DEVNULL)
   time.sleep(.2)
   tone=b''.join(struct.pack('<hh',int(6000*math.sin(2*math.pi*660*i/44100)),int(6000*math.sin(2*math.pi*660*i/44100))) for i in range(44100))
   processes[2].stdin.write(tone);processes[2].stdin.flush();time.sleep(2.4)
   recorder.terminate();recorder.wait(timeout=3)
  samples=struct.unpack('<'+'h'*(captured.stat().st_size//2),captured.read_bytes())
  assert samples and max(map(abs,samples))>500,'Voice signal did not reach the call microphone'
  # A new assistant microphone created after default input changes must be isolated too.
  p=subprocess.Popen(['parec','--raw'],env=dict(env,PULSE_PROP='application.id=org.quickintosh.Intelligence'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);processes.append(p)
  until(lambda:all(r['source']==next(s['index'] for s in rows('sources') if s['name']=='microphone') for r in rows('source-outputs') if r.get('properties',{}).get('application.id')=='org.quickintosh.Intelligence'))
  share.terminate();assert share.wait(timeout=8)==0
  assert ctl('get-default-source')=='microphone';assert len(rows('modules'))==original_modules
  assert all(not r['name'].startswith(name) for r in rows('sources')+rows('sinks'))
  assert len(rows('sink-inputs'))==2 and len([r for r in rows('source-outputs') if r.get('properties',{}).get('application.id')])==3
  # Re-enabling is repeatable and does not override a later manual input choice.
  for cycle in range(2):
   share=subprocess.Popen([sys.executable,str(repo/'modules/quickintosh/intelligence/voice_share.py'),str(os.getpid())],env=env,stderr=subprocess.PIPE)
   until(lambda:ctl('get-default-source')==name+'_mic');until(routed)
   if cycle==1:ctl('set-default-source','physical.monitor')
   share.terminate();assert share.wait(timeout=8)==0
   assert ctl('get-default-source')==('physical.monitor' if cycle==1 else 'microphone')
   assert len(rows('modules'))==original_modules
  # Unsupported input fails without leaving any temporary modules or changing defaults.
  failure=subprocess.run([sys.executable,str(repo/'modules/quickintosh/intelligence/voice_share.py'),str(os.getpid())],env=env,stderr=subprocess.PIPE,timeout=5)
  assert failure.returncode==1 and len(rows('modules'))==original_modules
  assert ctl('get-default-source')=='physical.monitor'
  print('PASS private audio: existing call receives mix; assistant mic stays physical; foreign playback untouched; new assistant input protected; disable restores default and removes all modules')
 finally:
  if share and share.poll() is None:share.terminate();share.wait(timeout=8)
  for p in processes:p.terminate();p.wait(timeout=3)
  daemon.terminate();daemon.wait(timeout=3)
