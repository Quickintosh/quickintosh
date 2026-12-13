"""Exercise the production Activity page/backend on the private compositor only."""
from pathlib import Path
import os,json,subprocess,time,re,sqlite3
from datetime import datetime,timedelta
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent
root=r/'activity-review';root.mkdir()
for child in source.iterdir():
 if child.name!='settings.qml':(root/child.name).symlink_to(child)
override=os.environ.get('QUICKINTOSH_REVIEW_ACTIVITY_CODE')
if override:
 (root/'settingsapp').unlink();(root/'settingsapp').mkdir()
 for child in (source/'settingsapp').iterdir():
  if child.name!='ActivityPage.qml':(root/'settingsapp'/child.name).symlink_to(child)
 (root/'settingsapp/ActivityPage.qml').write_text(Path(override).read_text())
s=(source/'settings.qml').read_text();anchor=' id:window';assert anchor in s
s=s.replace(anchor,anchor+'''
 property real navigationMs:0
 property int navigationDays:0
 IpcHandler{target:'activityReview'
  function showProviders():void{if(window.route==='accounts')loader.item.connectDrive(null)}
  function period(index:int):void{const start=Date.now();loader.item.period=index;window.navigationDays=loader.item.report.days?.length || 0;window.navigationMs=Date.now()-start}
  function icons():string{const found=[];function walk(item){if(item.sourceSize!==undefined && item.width===30)found.push({width:item.sourceSize.width,height:item.sourceSize.height,ready:item.status===Image.Ready,failed:!!item.failed,mipmap:item.mipmap,source:String(item.source)});for(const child of item.children || [])walk(child)}walk(loader.item);return JSON.stringify(found)}
  function previous():void{loader.item.moveDate(-1)}
  function current():void{loader.item.anchor=new Date()}
  function state():string{const page=loader.item;return JSON.stringify({navigationMs:window.navigationMs,navigationDays:window.navigationDays,period:page?.period,date:page?.dateKey,days:page?.report.days?.length,total:page?.stats.total,cache:Object.keys(page?.reports || {}).length,ready:SettingsState.ready,loading:!!SettingsState.loading['activity-details']})}
 }
''',1);(root/'settings.qml').write_text(s)
state=Path(os.environ['XDG_STATE_HOME'])/'quickintosh/settings';state.mkdir(parents=True,exist_ok=True)
with sqlite3.connect(state/'activity.sqlite3') as db:
 db.execute('CREATE TABLE events(id INTEGER PRIMARY KEY,start REAL NOT NULL,end REAL NOT NULL,app TEXT NOT NULL,title TEXT NOT NULL DEFAULT "",status TEXT NOT NULL DEFAULT "active")')
 for days in range(32):
  day=(datetime.now()-timedelta(days=days)).replace(hour=9,minute=0,second=0,microsecond=0).timestamp()
  if os.getenv('QUICKINTOSH_STUDIO_VIDEO'):
   for hour in (8,9,10,11,13,14,15,16,19,20):
    start=day+(hour-9)*3600
    duration=300+(days*769+hour*1931)%2850
    app=['discord','spotify','kitty'][(days+hour)%3]
    db.execute('INSERT INTO events(start,end,app) VALUES(?,?,?)',(start,start+duration,app))
   continue
  for index,app in enumerate(['discord','spotify','kitty']):db.execute('INSERT INTO events(start,end,app) VALUES(?,?,?)',(day+index*1200,day+(index+1)*1200,app))
if os.getenv('QUICKINTOSH_STUDIO_VIDEO'):
 prefs=r/'home/.config/quickintosh/core/settings-preferences.json'
 prefs.parent.mkdir(parents=True,exist_ok=True)
 prefs.write_text(json.dumps({'profile':{'displayName':'Alex'},'activity':{'enabled':True}}))
e=dict(os.environ,QUICKINTOSH_PAGE='activity');wrapper=(Path(e['QUICKINTOSH_REVIEW_PACKAGE'])/'bin/quickintosh').read_text()
for key in ['PATH','QML_IMPORT_PATH','QT_PLUGIN_PATH','XDG_DATA_DIRS']:
 for match in re.finditer(r'^\s*export '+key+r'="([^"]+)"',wrapper,re.M):
  e[key]=match[1].replace('${'+key+':-}',e.get(key,'')).replace('$'+key,e.get(key,''))
log=r/'activity-review.log';out=log.open('w');p=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'-p',str(root/'settings.qml'),'--no-duplicate'],env=e,stdout=out,stderr=subprocess.STDOUT)
def ipc(method,*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',str(root/'settings.qml'),'ipc','call','activityReview',method,*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=3).strip()
def state():return json.loads(ipc('state'))
def wait(predicate,timeout=12):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  assert p.poll() is None,log.read_text()[-6000:]
  try:
   value=state()
   if predicate(value):return value
  except (subprocess.CalledProcessError,json.JSONDecodeError):pass
  time.sleep(.04)
 raise AssertionError(log.read_text()[-5000:])
try:
 wait(lambda v:v.get('cache',0)>=3 and v.get('total',0)>0)
 if e.get('QUICKINTOSH_STUDIO_VIDEO'):
  import runpy
  studio=Path(__file__).resolve().parents[2]/'presentation/capture_workspace.py'
  runpy.run_path(str(studio))['capture'](r, root, e, ipc)
  raise SystemExit(0)
 timings=[]
 for index in [1,2,0,2,1,0]*2:
  start=time.perf_counter();ipc('period',index);value=state();elapsed=(time.perf_counter()-start)*1000
  assert value['navigationDays']==[1,7,30][index],value
  assert value['days']==[1,7,30][index] and value['total']==3600*[1,7,30][index],value
  assert not value['loading'],'Cached period unexpectedly requested the worker'
  timings.append({'ipcMs':elapsed,'bindingMs':value['navigationMs']})
 ipc('previous');value=state();assert value['total']>0,'Existing graph flashed empty while changing date'
 wait(lambda v:v.get('days')==1 and v.get('cache',0)>=6 and not v['loading'])
 ipc('current');value=state();assert value['days']==1 and value['total']==3600,value
 if override:
  icons=json.loads(ipc('icons'))
  assert len(icons)==3 and all(icon['width']==128 and icon['height']==128 and icon['mipmap'] and icon['ready'] and not icon['failed'] for icon in icons),icons
  (r/'activity-icons.json').write_text(json.dumps(icons,indent=2))
 subprocess.run(['grim',str(r/'activity-periods.png')],env=e,check=True,timeout=5)
 (r/'activity-period-timings.json').write_text(json.dumps(timings))
 print('PASS real Activity day/week/month: 12 cached switches, no empty report, date navigation; IPC round-trip max ms',round(max(t['ipcMs'] for t in timings),1),'binding max ms',max(t['bindingMs'] for t in timings))
finally:
 p.terminate()
 try:p.wait(timeout=3)
 except subprocess.TimeoutExpired:p.kill();p.wait()
 out.close()
