"""Exercise real stream gain against an isolated PulseAudio null sink."""
import importlib.util,json,math,os,struct,subprocess,tempfile,time,wave
from pathlib import Path
from PySide6.QtCore import QCoreApplication
repo=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('gain',repo/'modules/quickintosh/intelligence/stream_gain.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with tempfile.TemporaryDirectory(prefix='qi-private-gain-') as folder:
 root=Path(folder);runtime=root/'runtime';runtime.mkdir(mode=0o700);home=root/'home';home.mkdir()
 env=dict(os.environ,HOME=str(home),XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=str(home/'config'),PULSE_SERVER='unix:'+str(root/'pulse.sock'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
 os.environ.update(env)
 daemon=subprocess.Popen(['pulseaudio','-n','--daemonize=no','--use-pid-file=no','--exit-idle-time=-1','--disable-shm=true','--log-level=error','--load=module-native-protocol-unix socket='+str(root/'pulse.sock')+' auth-anonymous=1','--load=module-null-sink sink_name=fixture'],env=env,stdout=subprocess.DEVNULL,stderr=(root/'pulse.log').open('w'))
 streams=[];gain=None
 def inputs():return json.loads(subprocess.check_output(['pactl','--format=json','list','sink-inputs'],env=env,text=True,stderr=subprocess.DEVNULL,timeout=3))
 try:
  deadline=time.monotonic()+6
  while time.monotonic()<deadline:
   try:inputs();break
   except subprocess.SubprocessError:time.sleep(.05)
  else:raise AssertionError((root/'pulse.log').read_text())
  with wave.open(str(root/'tone.wav'),'wb') as audio:
   audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(16000);audio.writeframes(b''.join(struct.pack('<h',int(1000*math.sin(2*math.pi*440*i/16000))) for i in range(16000*12)))
  for identity in [module.APP_ID,'org.foreign.Player']:
   streams.append(subprocess.Popen(['paplay',str(root/'tone.wav')],env=dict(env,PULSE_PROP='application.id='+identity),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
  app=QCoreApplication([]);gain=module.StreamGain();gain.set_level(200);gain.set_active(True)
  deadline=time.monotonic()+5;rows=[]
  while time.monotonic()<deadline:
   app.processEvents();time.sleep(.02);rows=inputs()
   ours=next((row for row in rows if row.get('properties',{}).get('application.id')==module.APP_ID),None)
   if ours and all(value['value']==131072 for value in ours['volume'].values()):break
  else:raise AssertionError(rows)
  foreign=next(row for row in rows if row.get('properties',{}).get('application.id')=='org.foreign.Player')
  assert all(value['value']==65536 for value in foreign['volume'].values()),foreign
  gain.close()
  for _ in range(20):app.processEvents();time.sleep(.01)
  assert not gain.active and not gain.timer.isActive()
  print('PASS real isolated audio: assistant stream boosted to 200%; foreign stream unchanged at 100%; watcher stops when hidden',flush=True)
 finally:
  if gain:gain.close()
  for process in streams:
   process.terminate();process.wait(timeout=3)
  daemon.terminate();daemon.wait(timeout=3)
