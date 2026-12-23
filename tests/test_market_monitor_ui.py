"""Exercise the real singleton monitor and shelf IPC with a private provider fixture."""
from pathlib import Path
import argparse,json,os,signal,subprocess,tempfile,time

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--environment',type=Path,required=True);parser.add_argument('--source',type=Path,required=True);args=parser.parse_args()
 env=json.loads(args.environment.read_text());assert not Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user')
 qs=env['QUICKINTOSH_TEST_QS'];source=args.source
 with tempfile.TemporaryDirectory(prefix='qi-market-monitor-') as tmp:
  root=Path(tmp)
  for entry in source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  directory=root/'island-shelf';original=directory.resolve();directory.unlink();directory.mkdir()
  for entry in original.iterdir():(directory/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  p=directory/'dashboard_tools.py';text=p.read_text();p.unlink()
  fixture='''
def fixture_get(self,url,headers=None):
    if '/finance/chart/IBM?' not in url:raise RuntimeError('Unexpected provider request in private test')
    return {'chart':{'result':[{'meta':{'regularMarketPrice':110,'chartPreviousClose':100,'currency':'USD','marketState':'REGULAR','regularMarketTime':1700000000},'indicators':{'quote':[{'close':[100,105,110]}]}}]}}
DashboardTools.get=fixture_get
'''
  assert "if __name__=='__main__':main()" in text
  p.write_text(text.replace("if __name__=='__main__':main()",fixture+"\nif __name__=='__main__':main()"))
  prefs=root/'.local/state/quickintosh/dashboard-tools/preferences.json';prefs.parent.mkdir(parents=True)
  prefs.write_text(json.dumps({'stocks':{'symbols':['IBM'],'provider':'yahoo','ticker':'IBM','monitor':True,'refreshSeconds':60}}))
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
ShellRoot{
 Component.onCompleted:ShelfState.desktop=true
 PanelWindow{implicitWidth:1;implicitHeight:1;color:'transparent'}
 IpcHandler{target:'marketQA'
  function state():string{return JSON.stringify({ready:ShelfState.ready,enabled:ShelfState.marketMonitoring,data:ShelfState.marketData,primary:ShelfState.primaryActivity,activities:ShelfState.activities})}
  function reload():void{ShelfState.reloadMarketMonitoring()}
  function alert(on:bool):void{ShelfState.send({action:'activity',activity:on ? {id:'stock-alert-review',kind:'stocks',title:'Private price-alert fixture',value:'+10.00%',ttl:8}:{id:'stock-alert-review',remove:true}})}
 }
}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None)
  logpath=root/'render.log'
  with logpath.open('w') as log:p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def ipc(*items):return subprocess.check_output([qs,'-p',tmp,'ipc','call','marketQA',*items],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
  def wait(predicate,timeout=25):
   end=time.monotonic()+timeout;last={}
   while time.monotonic()<end:
    if p.poll() is not None:raise AssertionError(logpath.read_text()[-4000:])
    try:
     last=json.loads(ipc('state'))
     if predicate(last):return last
    except (ValueError,subprocess.SubprocessError):pass
    time.sleep(.1)
   raise AssertionError(str(last)+'\n'+logpath.read_text()[-4000:])
  try:
   state=wait(lambda s:s.get('ready') and any(a['id']=='stock-ticker' for a in s.get('activities',[])))
   ticker=next(a for a in state['activities'] if a['id']=='stock-ticker')
   assert ticker['kind']=='stocks' and ticker['value']=='+10.00%' and ticker['color']=='#30d158',ticker
   assert state['data']['rows'][0]['chart']==[0,50,100],state
   ipc('alert','true');wait(lambda s:s.get('primary',{}).get('id')=='stock-alert-review')
   ipc('alert','false');wait(lambda s:s.get('primary',{}).get('id')=='stock-ticker')
   config=json.loads(prefs.read_text());config['stocks']['monitor']=False;prefs.write_text(json.dumps(config));ipc('reload')
   wait(lambda s:not s.get('enabled') and not any(a['id']=='stock-ticker' for a in s.get('activities',[])))
   assert not any(v in logpath.read_text() for v in ['TypeError:','ReferenceError:','Binding loop detected','Failed to load configuration']),logpath.read_text()[-4000:]
   print('PASS background monitor without widget; real shelf ticker IPC; alert preempts ticker and restores it; disable removes activity; no live network')
  finally:
   if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
if __name__=='__main__':main()
