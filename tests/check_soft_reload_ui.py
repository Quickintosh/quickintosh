"""Full-shell reload regression, explicitly restricted to a private compositor."""
from pathlib import Path
import json,os,signal,socket,subprocess,tempfile,time
assert os.environ.get('QI_PRIVATE_MEMORY_TEST')=='1'
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ.get('DBUS_SESSION_BUS_ADDRESS')=='unix:path=/nonexistent'
source=Path(os.environ['QI_MEMORY_CANDIDATE']);out=Path(os.environ['QI_MEMORY_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
qs=os.environ['QI_TEST_QS'];report={}
with tempfile.TemporaryDirectory(prefix='qi-soft-reload-') as tmp:
 root=Path(tmp)
 for item in source.iterdir():
  if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
 text=(source/'shell.qml').read_text();end=text.rfind('}')
 text=text[:end]+'''Binding{target:Quickshell;property:'watchFiles';value:false}
 property string reloadRevision:'one'
 IpcHandler{target:'reloadBench';function revision():string{return appRoot.reloadRevision}}
 '''+text[end:];file=root/'shell.qml';file.write_text(text)
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QS_NO_RELOAD_POPUP='1');env.pop('DISPLAY',None)
 config=root/'.config/quickintosh';config.mkdir(parents=True);(config/'shell-config.json').write_text(json.dumps({'wallpaper':{'path':'','videoPath':'','videoEnabled':False}}))
 log=(out/'shell.log').open('w');started=time.monotonic();app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
 def call(target,method):
  assert app.poll() is None,'Shell exited'
  r=subprocess.run([qs,'-p',tmp,'ipc','call',target,method],env=env,capture_output=True,text=True,timeout=15)
  if r.returncode:raise RuntimeError(r.stdout+r.stderr)
  return r.stdout.strip()
 def ready(revision):
  for _ in range(100):
   try:
    if call('reloadBench','revision')==revision and call('rice','status')=='ready' and json.loads(call('shelf','status'))['ready']:return
   except (RuntimeError,subprocess.TimeoutExpired):pass
   time.sleep(.15)
  raise RuntimeError('Reload failed to become ready')
 def layers():
  data=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True,timeout=5))
  return {layer['namespace'] for monitor in data.values() for group in monitor['levels'].values() for layer in group}
 # The compositor reuses the addresses of closed layers, so an address that is still there proves nothing.
 events=socket.socket(socket.AF_UNIX);events.connect(os.environ['XDG_RUNTIME_DIR']+'/hypr/'+os.environ['HYPRLAND_INSTANCE_SIGNATURE']+'/.socket2.sock');events.setblocking(False)
 def closed_layers():
  text=b''
  try:
   while part:=events.recv(65536):text+=part
  except BlockingIOError:pass
  return {line.partition('>>')[2] for line in text.decode(errors='replace').splitlines() if line.startswith('closelayer>>')}
 try:
  ready('one');report['coldReadyWallMs']=(time.monotonic()-started)*1000;time.sleep(5)
  call('rice','bar');before=json.loads(call('rice','state'));assert not before['bar'];originalLayers=layers();closed_layers();report['pid']=app.pid;trials=[]
  # Changed source tests real reload rather than the no-change fast path.
  for revision in ['two','three']:
   file.write_text(text.replace("reloadRevision:'one'","reloadRevision:'"+revision+"'"))
   start=time.monotonic()
   if revision=='two':
    shortcuts=json.loads(subprocess.check_output(['hyprctl','globalshortcuts','-j'],env=env,text=True,timeout=5))
    assert any(x['name']=='quickintosh:reload' for x in shortcuts),'Reload shortcut was not registered'
    dispatched=subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.global("quickintosh:reload"))'],env=env,check=True,capture_output=True,text=True,timeout=5)
    assert dispatched.stdout.strip()=='ok',dispatched.stdout
   else:call('rice','reload')
   ready(revision)
   trials.append({'revision':revision,'readyWallMs':(time.monotonic()-start)*1000})
   assert json.loads(call('rice','state'))==before,'Persistent shell settings changed'
   time.sleep(1)
  retained=(originalLayers & layers())-closed_layers();report['retainedLayerSurfaces']=sorted(retained);report['layerSurfacesBefore']=sorted(originalLayers)
  # A malformed candidate must leave the previous usable generation alive.
  file.write_text(text+'\ninvalid QML {')
  call('rice','reload');time.sleep(1)
  assert call('reloadBench','revision')=='three';assert call('rice','status')=='ready'
  file.write_text(text.replace("reloadRevision:'one'","reloadRevision:'recovered'"));call('rice','reload');ready('recovered')
  report.update(nativeGlobalShortcut=True,reloads=trials,samePid=app.poll() is None,errorKeptOldGeneration=True,recovery=True,stateUnchanged=True)
  (out/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
  assert retained,'No native layer surface was retained'
 finally:
  if app.poll() is None:
   start=time.monotonic();os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=15);report['stopWallMs']=(time.monotonic()-start)*1000
  (out/'result.json').write_text(json.dumps(report,indent=2));log.close()
