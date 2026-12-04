"""Load the complete production shell on the enclosing private compositor.
No panel content is removed. Descendants are reaped by a private subreaper.
"""
import os,re,subprocess,time,json,ctypes,signal
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent;package=Path(os.environ['QUICKINTOSH_REVIEW_PACKAGE']);config=source
if os.environ.get('QUICKINTOSH_REVIEW_PATCH_REGISTRATION')=='1':
 config=r/'full-shell-source';config.mkdir()
 for child in source.iterdir():(config/child.name).symlink_to(child)
 (config/'components').unlink();(config/'components').mkdir()
 for child in (source/'components').iterdir():(config/'components'/child.name).symlink_to(child)
 p=config/'components/qmldir';p.unlink();p.write_text((source/'components/qmldir').read_text()+'\nIntelligenceEdgeGlow IntelligenceEdgeGlow.qml\n')
assert 'IntelligenceEdgeGlow IntelligenceEdgeGlow.qml' in (config/'components/qmldir').read_text(),'Production component registration is missing'
e=dict(os.environ);wrapper=(package/'bin/quickintosh').read_text()
for key in ['PATH','QML_IMPORT_PATH','QT_PLUGIN_PATH','XDG_DATA_DIRS']:
 match=re.search(r'^\s*export '+key+r'="([^"]+)"',wrapper,re.M)
 if match:e[key]=match[1].replace('${'+key+':-}',e.get(key,'')).replace('$'+key,e.get(key,''))
e['HTTP_PROXY']=e['HTTPS_PROXY']=e['http_proxy']=e['https_proxy']='http://127.0.0.1:9'
e['NO_PROXY']=e['no_proxy']='127.0.0.1,localhost'
ctypes.CDLL(None).prctl(36,1,0,0,0)  # PR_SET_CHILD_SUBREAPER, our own descendants only.
log=r/'full-shell.log';proc=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'-p',str(config),'--no-duplicate'],env=e,stdout=log.open('w'),stderr=subprocess.STDOUT,start_new_session=True)
def descendants(pid):
 try:children=[int(v) for v in Path(f'/proc/{pid}/task/{pid}/children').read_text().split()]
 except OSError:return []
 return children+[v for child in children for v in descendants(child)]
try:
 end=time.monotonic()+18
 while time.monotonic()<end:
  text=log.read_text()
  if proc.poll() is not None or 'Failed to load configuration' in text:raise AssertionError(text[-7000:])
  if 'Configuration Loaded' in text:break
  time.sleep(.1)
 assert 'Configuration Loaded' in log.read_text(),log.read_text()[-5000:]
 end=time.monotonic()+8
 while True:
  data=json.loads(subprocess.check_output(['hyprctl','-j','layers'],env=e,text=True));layers=[l for m in data.values() for group in m['levels'].values() for l in group]
  if len(layers)>=3 or time.monotonic()>end:break
  time.sleep(.2)
 assert len(layers)>=3,layers
 subprocess.run(['grim',str(r/'complete-shell.png')],env=e,check=True,timeout=5)
 print('PASS complete production shell loads with real component registry and '+str(len(layers))+' layers',flush=True)
finally:
 for pid in reversed(descendants(os.getpid())):
  try:os.kill(pid,signal.SIGTERM)
  except ProcessLookupError:pass
 try:proc.wait(timeout=4)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
 for pid in descendants(os.getpid()):
  try:os.kill(pid,signal.SIGKILL)
  except ProcessLookupError:pass
