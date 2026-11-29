"""Isolated before/after Settings route and language captures."""
from pathlib import Path
import json,os,subprocess,time,signal
base=Path(os.environ['QUICKINTOSH_REVIEW_SOURCES']);out=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);out.mkdir(parents=True,exist_ok=True)
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user')
qs=os.environ['QUICKINTOSH_TEST_QS']
reports={}
for phase,source in [('before',base/'native-about-20261129'),('after',base/'settings-refinement-20261129')]:
 # Copy root only; review API is never installed into production source.
 import tempfile
 with tempfile.TemporaryDirectory(prefix='qi-settings-locale-') as folder:
  root=Path(folder)
  for p in source.iterdir():
   if p.name!='settings.qml':(root/p.name).symlink_to(p.resolve(),target_is_directory=p.is_dir())
  s=(source/'settings.qml').read_text().replace(' Rectangle{\n  width:window.width/scale',' Rectangle{\n  id:reviewRoot\n  width:window.width/scale').replace("  target:'settingsWindow'",'''  target:'settingsWindow'
  function language(value:string):void{ShellConfig.options.general.language=value}
  function capture(path:string):void{reviewRoot.grabToImage(image=>image.saveToFile(path))}
  function texts():string{let result=[];function visit(item){if(item.text && typeof item.text==='string')result.push(item.text);for(let child of item.children || [])visit(child)}visit(loader.item);return JSON.stringify({lang:I18n.lang,ready:I18n.ready,texts:result})}
''',1);(root/'settings.qml').write_text(s)
  env=dict(os.environ);env.update(HOME=folder,XDG_CONFIG_HOME=folder+'/config',XDG_CACHE_HOME=folder+'/cache',XDG_STATE_HOME=folder+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
  for k in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(k,None)
  log=(out/(phase+'.log')).open('w');app=subprocess.Popen([qs,'-p',str(root/'settings.qml')],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(*args):
   r=subprocess.run([qs,'-p',str(root/'settings.qml'),'ipc','call','settingsWindow',*args],env=env,capture_output=True,text=True,timeout=10)
   if r.returncode:raise RuntimeError(r.stderr)
   return r.stdout
  try:
   for _ in range(80):
    if app.poll() is not None:raise RuntimeError((out/(phase+'.log')).read_text())
    try:
     if json.loads(call('state'))['pages']:break
    except (RuntimeError,ValueError):pass
    time.sleep(.1)
   records=[]
   for language in ['en','pt_BR']:
    call('language',language);time.sleep(.3)
    for page in ['appearance','desktop','displays','compositor']:
     call('navigate',page);time.sleep(.25);state=json.loads(call('state'));text=json.loads(call('texts'));records.append(dict(page=page,state=state,content=text));call('capture',str(out/(phase+'-'+language+'-'+page+'.png')));time.sleep(.1)
   reports[phase]=records
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=10)
   log.close()
(out/'results.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2));print('CAPTURED',[(phase,[(r['state']['page'],r['state']['loaded'],r['content']['lang']) for r in rows]) for phase,rows in reports.items()])
