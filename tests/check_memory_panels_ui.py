"""Cycle real panels inside an explicitly private compositor; never on the user's bus."""
from pathlib import Path
import json,os,signal,subprocess,tempfile,time
assert os.environ.get('QI_PRIVATE_MEMORY_TEST')=='1'
qs=os.environ['QI_TEST_QS'];out=Path(os.environ['QI_MEMORY_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
report={}
for phase,source in [('baseline',Path(os.environ['QI_MEMORY_BASE'])),('candidate',Path(os.environ['QI_MEMORY_CANDIDATE']))]:
 if os.environ.get('QI_MEMORY_PHASE') and phase!=os.environ['QI_MEMORY_PHASE']:continue
 with tempfile.TemporaryDirectory(prefix='qi-memory-panels-') as tmp:
  root=Path(tmp)
  for item in source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  shell=(source/'shell.qml').read_text();pos=shell.rfind('}')
  shell=shell[:pos]+'''IpcHandler{
 target:'memoryBench'
 function init():void{appRoot.interfaceShown=true;RenderingState.set('measureFrames',true)}
 function panel(name:string):void{
  appRoot.ccOpened=false;appRoot.volumeOpened=false;appRoot.appleMenuOpened=false;appRoot.notifCenterOpened=false;appRoot.wifiOpened=false;appRoot.bluetoothOpened=false;appRoot.batteryOpened=false;appRoot.spotlightOpened=false
  if(name==='control')appRoot.ccOpened=true
  else if(name==='volume')appRoot.volumeOpened=true
  else if(name==='apple')appRoot.appleMenuOpened=true
  else if(name==='notifications')appRoot.notifCenterOpened=true
  else if(name==='wifi')appRoot.wifiOpened=true
  else if(name==='bluetooth')appRoot.bluetoothOpened=true
  else if(name==='battery')appRoot.batteryOpened=true
  else if(name==='spotlight')appRoot.spotlightOpened=true
 }
 function frames():string{return JSON.stringify(RenderingState.statistics())}
}
'''+shell[pos:];(root/'shell.qml').write_text(shell)
  env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None)
  config=Path(env['HOME'])/'.config/quickintosh';config.mkdir(parents=True)
  if os.environ.get('QI_MEMORY_CONFIG'):
   (config/'shell-config.json').write_text(Path(os.environ['QI_MEMORY_CONFIG']).read_text())
  else:(config/'shell-config.json').write_text(json.dumps({'wallpaper':{'path':'','videoPath':'','videoEnabled':False}}))
  if phase=='candidate' and os.environ.get('QI_MEMORY_ALLOCATOR'):
   env['LD_PRELOAD']=os.environ['QI_MEMORY_ALLOCATOR']
   env.pop('MALLOC_CONF',None)

  log=(out/(phase+'-panels.log')).open('w');app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(target,method,*args):
   assert app.poll() is None,(out/(phase+'-panels.log')).read_text()
   r=subprocess.run([qs,'-p',tmp,'ipc','call',target,method,*args],env=env,capture_output=True,text=True,timeout=30)
   if r.returncode:raise RuntimeError(r.stdout+r.stderr)
   return r.stdout
  def memory():
   values={r.split(':')[0]:int(r.split()[1]) for r in Path('/proc/'+str(app.pid)+'/smaps_rollup').read_text().splitlines()[1:] if ':' in r}
   return {k:values[k] for k in ['Rss','Pss','Private_Dirty','SwapPss']}
  try:
   time.sleep(22)
   for _ in range(200):
    try:call('memoryBench','init');break
    except (RuntimeError,subprocess.TimeoutExpired):time.sleep(.1)
   time.sleep(12);rows=[];latencies=[]
   for cycle in range(int(os.environ.get("QI_MEMORY_CYCLES","3"))):
    for panel in ['control','volume','apple','notifications','wifi','bluetooth','battery','spotlight']:
     started=time.monotonic();call('memoryBench','panel',panel);latencies.append((time.monotonic()-started)*1000);time.sleep(.24)
     state=json.loads(call('rice','state'));assert not state['locked'],state
     call('memoryBench','panel','close');time.sleep(.12)
    for page in [0,1,2,6,7,8,10,14]:
     call('shelf','open',str(page));time.sleep(.24);call('shelf','close');time.sleep(.12)
    time.sleep(3.2);rows.append({'cycle':cycle+1,**memory()});(out/(phase+'-samples.json')).write_text(json.dumps(rows,indent=2))
   idleSeconds=float(os.environ.get('QI_MEMORY_IDLE_SECONDS','0'))
   if idleSeconds:time.sleep(idleSeconds)
   report[phase]={'idleMemoryKiB':memory(),'samplesKiB':rows,'ipcRoundtripMs':{'max':max(latencies),'median':sorted(latencies)[len(latencies)//2]},'frames':json.loads(call('memoryBench','frames')),'panelOpenClosePairs':16*len(rows)}
   (out/'panels-result.json').write_text(json.dumps(report,indent=2))
  finally:
   if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=10)
   log.close()
(out/'panels-result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
