"""Private switcher foreground geometry, navigation and background preservation."""
from pathlib import Path
import os,subprocess,tempfile,time,json,signal
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ['DBUS_SESSION_BUS_ADDRESS']=='unix:path=/nonexistent'
source=Path(os.environ['QI_QUICKLOOK_SOURCE']);out=Path(os.environ['QI_QUICKLOOK_OUTPUT']);out.mkdir(parents=True,exist_ok=True);qs=os.environ['QI_TEST_QS']
with tempfile.TemporaryDirectory(prefix='qi-switcher-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name not in ('shell.qml','ui'):(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 (root/'ui').mkdir()
 for p in (source/'ui').iterdir():(root/'ui'/p.name).symlink_to(p,target_is_directory=p.is_dir())
 p=root/'ui/switcher';p.unlink();p.mkdir()
 for q in (source/'ui/switcher').iterdir():(p/q.name).symlink_to(q,target_is_directory=q.is_dir())
 p=p/'WindowSwitcher.qml';s=p.read_text().replace('    id: root','    id: root;property var reviewWindow:null',1).replace('            id: win','            id: win;Component.onCompleted:root.reviewWindow=win',1);p.unlink();p.write_text(s.replace('property bool failed: false', 'objectName: "qa-icon-"+cellItem.index; property bool failed: false'))
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.switcher
ShellRoot{
 WindowSwitcher{id:app}
 function find(item,name="switcher-selected-label"){if(!item)return null;if(item.objectName===name)return item;for(const c of item.children || []){const match=find(c,name);if(match)return match}return null}
 IpcHandler{target:'qa'
 function populate(value:string):void{const count=Number(value);const names=['Terminal','Roblox Studio','System Settings'];const icons=['utilities-terminal','system-file-manager','preferences-system'];const list=[];for(let i=0;i<count;i++)list.push({name:names[i%3],caption:names[i%3],cls:i%3===1?'robloxstudiobeta.exe':icons[i%3],entry:{icon:i%3===1?'wine':icons[i%3]},fallback:IconResolver.generic(),count:i+1,addr:'',handle:null});app.apps=list;app.index=Math.min(1,count-1);app.opened=true;app.shown=true}
 function next():void{app.step(1)}
 function prev():void{app.step(-1)}
 function cancel():void{app.cancel()}
 function commit():void{app.commit()}
 function state():string{const w=app.reviewWindow,label=find(w?.contentItem),icon=find(w?.contentItem,"qa-icon-1");return JSON.stringify({source:String(icon?.source),loaded:icon?.status===Image.Ready,opened:app.opened,index:app.index,count:app.apps.length,width:w?.width,height:w?.height,cell:w?.cell,iconSize:w?.iconSize,label:label?.text,labelX:label?.x,labelWidth:label?.width})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache')
 with (out/'switcher.log').open('w') as log:
  proc=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',*map(str,args)],env=env,text=True,timeout=10)
  try:
   time.sleep(7);results=[]
   for count in (3,1,12,40):
    call('populate',count);time.sleep(1.2 if count==3 else .35);state=json.loads(call('state'));assert state['count']==count and state['width']<=1800 and state['iconSize']<=108.1,state
    if count==3:
     assert state['cell']==116 and state['label']=='Roblox Studio',state
     assert state['loaded'] and state['source'].endswith('/roblox.png'),state
     subprocess.run(['grim',str(out/'switcher-three.png')],env=env,check=True)
     call('next');assert json.loads(call('state'))['label']=='System Settings'
     call('next');assert json.loads(call('state'))['index']==0
     call('prev');assert json.loads(call('state'))['index']==2
    results.append(state);call('cancel');assert not json.loads(call('state'))['opened']
   call('populate',3);time.sleep(.2);call('commit');assert not json.loads(call('state'))['opened'];(out/'switcher-result.json').write_text(json.dumps(results,indent=2));print('TAHOE_SWITCHER_LAYOUT_AND_NAVIGATION_OK',flush=True)
  finally:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=10)
 text=(out/'switcher.log').read_text();assert not any(s in text for s in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']),text[-4000:]
