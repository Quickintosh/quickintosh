"""Private center flow, inline-reply stub, stable drafts and bounded delegate stress."""
from pathlib import Path
import os,tempfile,subprocess,json,time,signal
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ.get('DBUS_SESSION_BUS_ADDRESS')=='unix:path=/nonexistent'
source=Path(os.environ['QI_NOTIFICATION_SOURCE']);out=Path(os.environ['QI_NOTIFICATION_OUTPUT']);out.mkdir(parents=True,exist_ok=True);qs=os.environ['QI_TEST_QS']
with tempfile.TemporaryDirectory(prefix='qi-center-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name not in ['shell.qml','ui']:(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 # Expose only the test window, without replacing real interaction handlers.
 for rel in ['ui','ui/topbar','ui/topbar/statusarea','ui/topbar/statusarea/notifcenter']:
  original=source/rel;p=root/rel;p.mkdir()
  for e in original.iterdir():
   if rel=='ui' and e.name=='topbar' or rel=='ui/topbar' and e.name=='statusarea' or rel=='ui/topbar/statusarea' and e.name=='notifcenter':continue
   (p/e.name).symlink_to(e,target_is_directory=e.is_dir())
 p=root/'ui/topbar/statusarea/notifcenter/NotifCenter.qml';text=p.read_text().replace('    id: root','    id: root\n    property var reviewWindow:null',1).replace('                id: ncWin','                id: ncWin\n                Component.onCompleted:root.reviewWindow=ncWin',1);p.unlink();p.write_text(text)
 from PIL import Image
 wall=root/'wallpaper.png';Image.new('RGB',(1920,1080),(74,110,150)).save(wall)
 (root/'.config/quickintosh').mkdir(parents=True)
 (root/'.config/quickintosh/shell-config.json').write_text(json.dumps({'wallpaper':{'path':str(wall),'videoEnabled':False,'dim':0}}))
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.ui.topbar.statusarea.notifcenter
ShellRoot{
 id:app
 PanelWindow{visible:true;anchors{left:true;right:true;top:true;bottom:true} WlrLayershell.layer:WlrLayer.Background;color:'#456f91';Image{anchors.fill:parent;source:'REVIEW_WALL_URL';fillMode:Image.PreserveAspectCrop}}
 property string replyValue:''
 property var replyCard:null
 property var draftInput:null
 property var messages:[]
 NotifCenter{id:center;opened:false}
 Component{id:message;QtObject{property int id:0;property string appName:'Mail';property string appIcon:'mail-client';property string summary:'Design review';property string body:'The updated files are ready for review.';property int urgency:1;property var actions:[];property bool tracked:true;property bool hasInlineReply:true;property string inlineReplyPlaceholder:'Reply';function sendInlineReply(text){app.replyValue=text}function dismiss(){NotifService.removeFromCenter(this);NotifService.removePopup(this,true)}}}
 function find(item,name){if(!item)return null;if(item.objectName===name && item.visible!==false)return item;for(const c of item.children || []){const result=find(c,name);if(result)return result}return null}
 function shownControls(item){if(!item)return 0;let n=['notification-clear-control','notification-details-control','notification-actions'].includes(item.objectName) && item.visible && item.opacity>.01 ? 1:0;for(const c of item.children || [])n+=shownControls(c);return n}
 function geometry(){const card=app.find(app.stack(),'tahoe-notification-card');let result={};for(const name of ['notification-card-time','notification-clear-control','notification-card-icon','notification-card-text','notification-details-control']){const item=app.find(card,name);if(item){const p=item.mapToItem(null,0,0);result[name]={x:p.x,y:p.y,width:item.width,height:item.height}}}return result}
 function countCards(item){if(!item)return 0;let n=item.objectName==='tahoe-notification-card' ? 1:0;for(const c of item.children || [])n+=countCards(c);return n}
 function stack(){return find(center.reviewWindow?.contentItem,'tahoe-notification-stack')}
 property int churnId:50000
 IpcHandler{target:'qa'
  function prepare():void{SettingsPreferences.notifications.sounds=false;SettingsPreferences.notifications.placement='corner';NotifService.dndEnabled=false;for(let i=0;i<3;i++){const n=message.createObject(app,{id:i+1,summary:'Design review '+i});app.messages=app.messages.concat([n]);NotifService.pushPopup(n)}center.opened=true}
  function expand(value:bool):void{const s=app.stack();if(s)s.expanded=value}
  function reply():void{const s=app.stack();const card=app.find(s,'tahoe-notification-card');if(card){app.replyCard=card;card.beginReply()}}
  function sendTestReply():void{const card=app.replyCard,input=app.find(card,'notification-reply-input');if(input){input.text='Isolated test reply';card.sendReply()}}
  function arriveWhileReplying():void{app.draftInput=app.find(app.replyCard,'notification-reply-input');Qt.inputMethod.reset();app.draftInput.text='Unsent draft';const n=message.createObject(app,{id:99,summary:'New arrival'});app.messages=app.messages.concat([n]);NotifService.pushPopup(n)}
  function burst():void{for(let i=0;i<100;i++){const n=message.createObject(app,{id:1000+i,summary:'Burst '+i});app.messages=app.messages.concat([n]);NotifService.pushPopup(n)}}
  function reduced(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
  function appearance(mode:string):void{ShellConfig.options.appearance.mode=mode}
  function menu():void{app.find(app.stack(),'tahoe-notification-card')?.openOptions()}
  function closeMenu():void{app.find(app.stack(),'tahoe-notification-card')?.closeOptions()}
  function collapsedReply():void{const s=app.stack();s.expanded=false;Qt.callLater(()=>s.requestReply(s.items[0]))}
  function single():void{const n=message.createObject(app,{id:app.churnId++,summary:'One line',body:''});NotifService.pushPopup(n);center.opened=true}
  function longSingle():void{const n=message.createObject(app,{id:app.churnId++,summary:'Details',body:Array(20).fill('A longer notification with additional content to reveal.').join(' ')});NotifService.pushPopup(n);center.opened=true}
  function churn():void{for(let i=0;i<12;i++){const n=message.createObject(app,{id:app.churnId++,summary:'One line',body:''});NotifService.pushPopup(n);const received=NotifService.receivedTime(n);if(!Number.isFinite(received))throw new Error('Invalid receipt time');n.dismiss();n.destroy()}gc()}
  function clearGroup():void{app.stack()?.dismissAnimated()}
  function toggle(value:bool):void{center.opened=value}
  function state():string{const s=app.stack();return JSON.stringify({detailsExpanded:!!app.find(app.stack(),'tahoe-notification-card')?.expanded,geometry:app.geometry(),opened:center.opened,count:NotifService.trackedCount,stack:!!s,expanded:s?.expanded,height:s?.height,width:center.panelWidth,groupClear:!!app.find(center.reviewWindow?.contentItem,'notification-group-clear'),shownControls:app.shownControls(center.reviewWindow?.contentItem),loadedCards:app.countCards(center.reviewWindow?.contentItem),reply:app.replyValue,draft:app.draftInput?.text || ''})}
 }
}'''.replace('REVIEW_WALL_URL',wall.as_uri()))
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state')
 with (out/'shell.log').open('w') as log:
  p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def call(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=10)
  def state():return json.loads(call('state'))
  def capture(name):subprocess.run(['grim','-l','1',str(out/(name+'.png'))],env=env,check=True)
  native=None
  def pointer(command):
   native.stdin.write(command+'\n');native.stdin.flush();assert native.stdout.readline().strip()=='ok';time.sleep(.06)
  def point_to(x,y):
   for _ in range(6):
    current=json.loads(subprocess.check_output(['hyprctl','-j','cursorpos'],env=env,text=True))
    if abs(current['x']-x)<1 and abs(current['y']-y)<1:break
    pointer(f"move {x-current['x']} {y-current['y']}")
  try:
   executable=Path('/tmp/qi-private-pointer-path').read_text().strip()+'/bin/qi-private-pointer';native=subprocess.Popen([executable],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
   time.sleep(8);call('prepare');time.sleep(1);collapsed=state();assert collapsed['count']==3 and collapsed['stack'],collapsed;capture('collapsed');g=collapsed['geometry'];assert g['notification-card-time']['x']+g['notification-card-time']['width']+5<=g['notification-clear-control']['x'],g
   close=g['notification-clear-control'];point_to(close['x']+12,close['y']+12);time.sleep(.2);assert state()['shownControls']==2,state();capture('collapsed-hover');point_to(640,65)
   call('expand','true');time.sleep(.4);expanded=state();assert expanded['expanded'] and expanded['height']>collapsed['height'],expanded;assert expanded['shownControls']==0 and expanded['groupClear'],expanded;capture('expanded')
   call('menu');time.sleep(.2);capture('options');call('closeMenu');call('reply');time.sleep(.3);capture('reply');call('appearance','light');time.sleep(.4);capture('reply-light');call('appearance','dark');time.sleep(.2);call('arriveWhileReplying');time.sleep(.3);assert state()['draft']=='Unsent draft',state();call('sendTestReply');time.sleep(.4);assert state()['reply']=='Isolated test reply',state();assert state()['count']==3,state()
   call('expand','false');time.sleep(.4);assert not state()['expanded']
   for _ in range(3):call('toggle','false');time.sleep(.1);call('toggle','true');time.sleep(.4)
   call('collapsedReply');time.sleep(.4);assert state()['expanded'];call('expand','true');call('burst');time.sleep(.5);stress=state();assert stress['count']==103 and stress['loadedCards']<30,stress;capture('stress');
   call('clearGroup');time.sleep(.5);empty=state();assert empty['count']==0,empty;capture('empty');call('reduced','true');call('prepare');time.sleep(.1);call('expand','true');time.sleep(.1);assert state()['count']==3 and state()['expanded'],state();call('clearGroup');time.sleep(.15);assert state()['count']==0,state()
   call('reduced','false')
   for _ in range(40):call('churn')
   time.sleep(.5);assert state()['count']==0,state()
   call('single');time.sleep(.4);single=state();g=single['geometry'];assert 'notification-details-control' not in g,'Short notification has useless details arrow';icon=g['notification-card-icon'];text=g['notification-card-text'];assert abs(icon['y']+icon['height']/2-text['y']-text['height']/2)<1,g;capture('single-line');call('clearGroup');time.sleep(.5);call('longSingle');time.sleep(.4);g=state()['geometry'];detail=g['notification-details-control'];point_to(detail['x']+12,detail['y']+12);pointer('down');pointer('up');time.sleep(.3);assert state()['detailsExpanded'],'Details arrow did not reveal content';capture('long-expanded');call('clearGroup');time.sleep(.5);call('prepare');time.sleep(.4);g=state()['geometry'];close=g['notification-clear-control'];point_to(close['x']+12,close['y']+12);pointer('down');pointer('up');time.sleep(.6);assert state()['count']==0,'Collapsed-stack native clear did not remove the group'
   (out/'result.json').write_text(json.dumps({'collapsed':collapsed,'expanded':expanded,'empty':empty,'stress':stress},indent=2));print('TAHOE_CENTER_FLOW_OK',flush=True)
  finally:
   if native and native.poll() is None:native.stdin.write('quit\n');native.stdin.flush();native.wait(timeout=5)
   os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10)
 text=(out/'shell.log').read_text();assert not any(e in text for e in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']),text[-5000:]
