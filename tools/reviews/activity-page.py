from pathlib import Path
import subprocess,os,json,time,signal
import tempfile,shutil
required=['QUICKINTOSH_TEST_SOURCE','QUICKINTOSH_TEST_QS','QUICKINTOSH_TEST_PRIVATE_RUNTIME','QUICKINTOSH_TEST_PRIVATE_WAYLAND']
if not all(os.environ.get(k) for k in required):raise SystemExit('Private compositor and built source required')
assert os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'].startswith('/tmp/')
base=Path(tempfile.mkdtemp(prefix='quickintosh-activity-review-'));r=base/'source';r.mkdir();source=Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
for item in source.iterdir():
 if item.name not in ['shell.qml','services']:(r/item.name).symlink_to(item)
service=r/'services';service.mkdir()
for item in (source/'services').iterdir():
 if item.name!='SettingsState.qml':(service/item.name).symlink_to(item)
shutil.copyfile(source/'services/SettingsState.qml',service/'SettingsState.qml');(service/'SettingsState.qml').chmod(0o644)
# Private copies: preserve all existing, production components except the I/O
# singleton. Its real query/refresh functions are exercised with a fake sender.
p=service/'SettingsState.qml';original=p.read_text();query=original[original.index(' function query('):original.index('\n function change(')];refresh=original[original.index(' function refresh('):original.index('\n function bytes(')]
p.write_text('''pragma Singleton
import QtQuick
import Quickshell
Singleton{id:root;property bool ready:true;property var data:({});property var loading:({});property var updated:({});property var queryArguments:({});property var sent:[];property string error:'';property bool changing:false
 signal completed(string name,var result)
 function send(kind,name,args){sent=sent.concat([{kind:kind,name:name,args:args}])}
 function change(name,args){}
'''+query+refresh+'\n}')
(r/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.settingsapp
ShellRoot {
 id:qa
 function report(days,selected){return {date:Qt.formatDate(new Date(),'yyyy-MM-dd'),selectedApp:selected || '',days:Array.from({length:days},(_,i)=>({date:Qt.formatDate(new Date(),'yyyy-MM-dd'),seconds:7200})),total:7200,average:7200/days,hours:Array.from({length:24},(_,i)=>i===9 ? 3600:i===10 ? 2400:i===11 ? 1200:0),apps:[{app:'discord',name:'Discord',icon:'discord',seconds:3600,category:'communication'},{app:'ardia',name:'Ardia',icon:'web-browser',seconds:1800,category:'work'},{app:'steam_app_291550',name:'Brawlhalla',icon:'steam',seconds:1200,category:'entertainment'},{app:'kitty',name:'Kitty',icon:'utilities-terminal',seconds:600,category:'work'}],categories:[{id:'communication',seconds:3600},{id:'work',seconds:2400},{id:'entertainment',seconds:1200}],timeline:[]}}
 PanelWindow {anchors{top:true;left:true}implicitWidth:1084;implicitHeight:900;color:'#202020'
  ActivityPage{id:page;anchors.fill:parent}
 }
 Component.onCompleted:{Theme.setMode('dark');SettingsState.data={'activity-details':qa.report(1,'')}}
 IpcHandler {target:'activityQA'
  function state():string{return JSON.stringify({total:page.stats.total,apps:page.applications.map(app=>app.name || page.appName(app.app)),days:page.dayCount})}
  function stale():void{SettingsState.data={'activity-details':{date:'2001-01-01',days:[],apps:[],selectedApp:'',total:0}}}
  function week():void{page.period=1;SettingsState.data={'activity-details':qa.report(7,'')}}
  function replay():string{SettingsState.loading=({});SettingsState.data={'activity-details':qa.report(7,'')};SettingsState.query('activity-details',true,{date:'2026-12-03',days:7,app:'kitty'});SettingsState.refresh();return JSON.stringify(SettingsState.sent.slice(-1)[0].args)}
 }
}''')
e=dict(os.environ,HOME=str(base/'home'),XDG_CONFIG_HOME=str(base/'home/config'),XDG_CACHE_HOME=str(base/'home/cache'),XDG_STATE_HOME=str(base/'home/state'),XDG_RUNTIME_DIR=os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'],WAYLAND_DISPLAY=os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND'],DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland')
for key in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:e.pop(key,None)
Path(e['HOME']).mkdir(exist_ok=True)
qs=os.environ['QUICKINTOSH_TEST_QS']
with (base/'activity.log').open('w') as log:p=subprocess.Popen([qs,'--no-duplicate','-p',str(r)],env=e,stdout=log,stderr=log,start_new_session=True)
def call(name):return subprocess.check_output([qs,'-p',str(r),'ipc','call','activityQA',name],env=e,text=True,stderr=subprocess.DEVNULL,timeout=3)
try:
 time.sleep(3);print('READY',call('state'));assert json.loads(call('state'))['total']==7200
 subprocess.run(['grim','-g','0,0 1084x900',str(base/'activity-after.png')],env=e,check=True)
 call('stale');time.sleep(.3);assert json.loads(call('state'))['total']==7200;print('STALE_REPORT_RETAINED')
 call('week');time.sleep(.3);assert json.loads(call('state'))['days']==7;assert json.loads(call('state'))['total']==7200
 replay=json.loads(call('replay'));assert replay=={'date':'2026-12-03','days':7,'app':'kitty'},replay;print('QUERY_SCOPE_PRESERVED')
 print('PASS: real ActivityPage day/week, stale-response retention, app metadata and refresh arguments')
finally:
 if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
 print('\n'.join(s for s in (base/'activity.log').read_text().splitlines() if any(t in s for t in ['ERROR','TypeError','ReferenceError','Failed to load'])))

print("Review output:",base)
