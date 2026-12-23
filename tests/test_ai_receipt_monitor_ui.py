"""Private compiled receipt worker: real scheduling, delivery, click and dedupe."""
from pathlib import Path
import argparse,json,os,signal,subprocess,tempfile,time

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--environment',type=Path,required=True);parser.add_argument('--source',type=Path,required=True);args=parser.parse_args()
 env=json.loads(args.environment.read_text());assert not Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user');qs=env['QUICKINTOSH_TEST_QS']
 with tempfile.TemporaryDirectory(prefix='qi-ai-receipt-monitor-') as tmp:
  root=Path(tmp)
  for entry in args.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  directory=root/'island-shelf';original=directory.resolve();directory.unlink();directory.mkdir()
  for entry in original.iterdir():(directory/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  worker=directory/'dashboard_tools.py';text=worker.read_text();worker.unlink()
  fixture="\nDashboardTools.ai_stats=lambda self,event:{'receipt':{'activeSeconds':3660,'inputTokens':5000,'outputTokens':12000},'rows':[],'note':'Private fixture'}\n"
  worker.write_text(text.replace("if __name__=='__main__':main()",fixture+"\nif __name__=='__main__':main()"))
  prefs=root/'.local/state/quickintosh/dashboard-tools/preferences.json';prefs.parent.mkdir(parents=True);prefs.write_text(json.dumps({'aiStats':{'notifyReceipt':True,'receiptTime':'00:00'}}))
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import "island-shelf"
ShellRoot{
 Component.onCompleted:ShelfState.desktop=true
 id:root
 property string requestedDetail:''
 PanelWindow{implicitWidth:1;implicitHeight:1;color:'transparent'}
 ActivityData{id:event;kind:'aiStats';context:ShelfState.primaryActivity || ({})}
 Connections{target:ShelfState;function onDetailRequested(key){root.requestedDetail=key}}
 IpcHandler{target:'receiptQA'
  function state():string{return JSON.stringify({ready:ShelfState.ready,enabled:ShelfState.aiReceiptEnabled,busy:ShelfState.aiReceiptBusy,error:ShelfState.aiReceiptError,activities:ShelfState.activities,icon:event.value.icon,action:event.value.action,detail:root.requestedDetail})}
  function poll():void{ShelfState.pollAiReceipt()}
  function reload():void{ShelfState.reloadAiReceipts()}
  function open():void{event.action('open')}
  function clear():void{ShelfState.send({action:'activity',activity:{id:'ai-daily-receipt',remove:true}})}
 }
}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None)
  logpath=root/'render.log'
  with logpath.open('w') as log:process=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def ipc(*items):return subprocess.check_output([qs,'-p',tmp,'ipc','call','receiptQA',*items],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
  def wait(predicate):
   end=time.monotonic()+25;last={}
   while time.monotonic()<end:
    if process.poll() is not None:raise AssertionError(logpath.read_text()[-4000:])
    try:
     last=json.loads(ipc('state'))
     if predicate(last):return last
    except (ValueError,subprocess.SubprocessError):pass
    time.sleep(.1)
   raise AssertionError(str(last)+'\n'+logpath.read_text()[-4000:])
  try:
   wait(lambda s:s.get('ready') and s.get('enabled') and not s.get('busy'));ipc('poll')
   state=wait(lambda s:any(a['id']=='ai-daily-receipt' for a in s.get('activities',[])))
   activity=next(a for a in state['activities'] if a['id']=='ai-daily-receipt');assert activity['kind']=='aiStats' and activity['value']=='1h 01m',activity
   assert state['icon']=='cpu' and state['action']=='open',state
   ipc('open');wait(lambda s:s.get('detail')=='aiStats')
   ipc('clear');wait(lambda s:not s.get('activities') and not s.get('busy'));ipc('poll');time.sleep(.5)
   wait(lambda s:not s.get('activities') and not s.get('busy'));assert json.loads(prefs.read_text()).get('aiReceiptDay')
   config=json.loads(prefs.read_text());config['aiStats']['notifyReceipt']=False;prefs.write_text(json.dumps(config));ipc('reload');wait(lambda s:not s.get('enabled') and not s.get('busy'))
   assert not any(v in logpath.read_text() for v in ['TypeError:','ReferenceError:','Binding loop detected','Failed to load configuration']),logpath.read_text()[-4000:]
   print('PASS compiled daily receipt: actual worker/backend, PNG CPU policy, detail action, persisted dedupe and disable; no network or user logs')
  finally:
   if process.poll() is None:os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
if __name__=='__main__':main()
