"""Private compiled monitor test: sales ticker, alert priority and share privacy."""
from pathlib import Path
import argparse,json,os,signal,subprocess,tempfile,time

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--environment',type=Path,required=True);parser.add_argument('--source',type=Path,required=True);args=parser.parse_args()
 env=json.loads(args.environment.read_text());assert not Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user');qs=env['QUICKINTOSH_TEST_QS']
 with tempfile.TemporaryDirectory(prefix='qi-sales-monitor-') as tmp:
  root=Path(tmp)
  for entry in args.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  directory=root/'island-shelf';original=directory.resolve();directory.unlink();directory.mkdir()
  for entry in original.iterdir():(directory/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  worker=directory/'dashboard_tools.py';text=worker.read_text();worker.unlink()
  fixture='''
def fixture_get(self,url,headers=None):
    if '/balance_transactions?' not in url:raise RuntimeError('Unexpected provider request in private test')
    return {'data':[{'id':'private-sale','type':'charge','created':int(datetime.now(timezone.utc).timestamp()),'currency':'usd','amount':1000,'fee':50}],'has_more':False}
DashboardTools.get=fixture_get
DashboardTools.require_key=lambda self,tool:'private-fixture-key'
'''
  worker.write_text(text.replace("if __name__=='__main__':main()",fixture+"\nif __name__=='__main__':main()"))
  prefs=root/'.local/state/quickintosh/dashboard-tools/preferences.json';prefs.parent.mkdir(parents=True);prefs.write_text(json.dumps({'sales':{'providers':['stripe'],'monitor':True,'hideWhileSharing':True,'currency':'USD','refreshSeconds':60}}))
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
ShellRoot{
 Component.onCompleted:ShelfState.desktop=true
 PanelWindow{implicitWidth:1;implicitHeight:1;color:'transparent'}
 IpcHandler{target:'salesQA'
  function state():string{return JSON.stringify({ready:ShelfState.ready,enabled:ShelfState.salesMonitoring,data:ShelfState.salesData,activities:ShelfState.activities,primary:ShelfState.primaryActivity})}
  function reload():void{ShelfState.reloadSalesMonitoring()}
  function sharing(on:bool):void{MediaCaptureState.detected=on ? [{kind:'screen',app:'Private sharing fixture'}]:[]}
  function alert(on:bool):void{ShelfState.send({action:'activity',activity:on ? {id:'sale-event-review',kind:'sales',title:'New sale',value:'USD 20',ttl:8}:{id:'sale-event-review',remove:true}})}
 }
}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None)
  logpath=root/'render.log'
  with logpath.open('w') as log:process=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def ipc(*items):return subprocess.check_output([qs,'-p',tmp,'ipc','call','salesQA',*items],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
  def wait(predicate,timeout=25):
   end=time.monotonic()+timeout;last={}
   while time.monotonic()<end:
    if process.poll() is not None:raise AssertionError(logpath.read_text()[-4000:])
    try:
     last=json.loads(ipc('state'))
     if predicate(last):return last
    except (ValueError,subprocess.SubprocessError):pass
    time.sleep(.1)
   raise AssertionError(str(last)+'\n'+logpath.read_text()[-4000:])
  try:
   state=wait(lambda s:s.get('ready') and any(a['id']=='sales-ticker' for a in s.get('activities',[])))
   ticker=next(a for a in state['activities'] if a['id']=='sales-ticker');assert ticker['kind']=='sales' and ticker['value']=='USD 10',ticker
   ipc('alert','true');wait(lambda s:s.get('primary',{}).get('id')=='sale-event-review')
   ipc('sharing','true');wait(lambda s:not any(a['id']=='sales-ticker' or a['id'].startswith('sale-event-') for a in s.get('activities',[])))
   ipc('sharing','false');wait(lambda s:any(a['id']=='sales-ticker' for a in s.get('activities',[])))
   config=json.loads(prefs.read_text());config['sales']['monitor']=False;prefs.write_text(json.dumps(config));ipc('reload')
   wait(lambda s:not s.get('enabled') and not any(a['id']=='sales-ticker' for a in s.get('activities',[])))
   assert not any(v in logpath.read_text() for v in ['TypeError:','ReferenceError:','Binding loop detected','Failed to load configuration']),logpath.read_text()[-4000:]
   print('PASS compiled background sales monitor; transient alert priority; sharing removes amounts; disable removes ticker; no live network')
  finally:
   if process.poll() is None:os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
if __name__=='__main__':main()
