"""Notification routing and group-model behavior without desktop or audio access."""
from pathlib import Path
import os,random,tempfile,unittest,subprocess,shutil
from unittest.mock import patch
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')
def prepare_service(directory):
 root=Path(directory);services=root/'services';services.mkdir();rosa=root/'rosa/services';rosa.mkdir(parents=True)
 service=Path(SOURCE)/'ui/topbar/statusarea/notifcenter/NotifService.qml';(root/'NotifService.qml').write_text(service.read_text().replace('pragma Singleton','',1).replace('Singleton {','Scope {',1))
 stubs={
  'ShellConfig':'''property bool ready:true
property QtObject options:QtObject{
 property QtObject session:QtObject{property bool focus:false}
 property QtObject topbar:QtObject{property string islandProvider:'rosa';property bool notchVisible:true}
 property QtObject notifications:QtObject{property bool enable:true}
}''',
  'SettingsPreferences':'''property bool locked:false
property QtObject notifications:QtObject{property var appNames:[];property bool banners:true;property string placement:'corner';property int duration:5000}
property QtObject focus:QtObject{property bool allowCritical:false}
function appRule(name){return name==='Blocked' ? {allowed:false}:name==='Muted' ? {mutedUntil:Date.now()+3600000}:{}}''',
  'NotificationAudio':'property int played:0;function play(a,b,c){played++}function stop(){}',
  'FocusState':'function permits(n){return false}',
  'NotchState':'property bool focusActive:false',
  'GameMode':'property bool quickGaming:false',
 }
 for name,body in stubs.items():(services/(name+'.qml')).write_text('pragma Singleton\nimport QtQuick\nimport Quickshell\nSingleton{'+body+'}')
 (services/'qmldir').write_text('module qs.services\n'+''.join('singleton '+n+' '+n+'.qml\n' for n in stubs))
 rstubs={'IslandConfig':'function s(key){return true}function on(key){return true}','LickNotifications':'property int received:0;function receive(n){received++}','VoiceCalls':'function receiveNotification(n){}'}
 for name,body in rstubs.items():(rosa/(name+'.qml')).write_text('pragma Singleton\nimport Quickshell\nSingleton{'+body+'}')
 (rosa/'qmldir').write_text('module qs.rosa.services\n'+''.join('singleton '+n+' '+n+'.qml\n' for n in rstubs))

@unittest.skipUnless(SOURCE and qml.QS,'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class Delivery(unittest.TestCase):
 def test_routes_dnd_history_and_stable_groups(self):
  with tempfile.TemporaryDirectory() as directory:
   prepare_service(directory)
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import qs.services
import qs.rosa.services as Rosa
Scope{
 NotifService{id:service}
 property int insertions:0
 property int removals:0
 Connections{target:service.appGroupModel;function onRowsInserted(){insertions++}}
 Connections{target:service;function onPopupRemovalRequested(n){removals++}}
 Component{id:message;QtObject{signal closed();property string appName:'Test';property string summary:'Test';property string body:'';property int urgency:1;property bool dismissed:false;property var actions:[];function dismiss(){dismissed=true;closed()}}}
 function check(ok,label){if(!ok){console.error(label);Qt.exit(71)}}
 Timer{interval:80;running:true;onTriggered:{
  const a=message.createObject(null),b=message.createObject(null),c=message.createObject(null,{appName:'Other'})
  service.pushPopup(a);service.pushPopup(b)
  check(service.popupModel.count===2 && service.popupModel.get(0).notifObj===b,'newest corner first')
  check(insertions===1 && service.appGroupModel.count===1,'same app retains group')
  service.pushPopup(c);service.pushPopup(message.createObject(null))
  check(insertions===2 && service.appGroupModel.count===2,'reordering preserves existing groups')
  service.removePopup(a);check(removals===1 && service.popupModel.count===4,'animated removal is requested')
  service.removePopup(a,true);check(service.popupModel.count===3 && service.trackedCount===4,'banner dismissal keeps history')
  SettingsPreferences.notifications.placement='island';service.pushPopup(message.createObject(null))
  check(Rosa.LickNotifications.received===1 && service.popupModel.count===3,'island has no duplicate corner')
  service.dndEnabled=true;service.pushPopup(message.createObject(null));check(Rosa.LickNotifications.received===1 && service.trackedCount===6,'DND keeps history silently')
  service.dndEnabled=false;ShellConfig.options.topbar.notchVisible=false;service.pushPopup(message.createObject(null));check(service.popupModel.count===4,'hidden island falls back to corner')
  const blocked=message.createObject(null,{appName:'Blocked'});service.pushPopup(blocked);check(blocked.dismissed && service.trackedCount===7,'blocked app is not tracked')
  const audioCount=NotificationAudio.played,muted=message.createObject(null,{appName:'Muted'});service.pushPopup(muted);check(service.popupModel.count===4 && service.trackedCount===8 && NotificationAudio.played===audioCount,'muting keeps history without banner or sound');check(service.receivedTime(muted)===service.receivedTime(muted),'stable receipt timestamp')
  const countBeforeClose=service.popupModel.count;const historyBeforeClose=service.trackedCount;c.closed();check(service.popupModel.count===countBeforeClose-1 && service.trackedCount===historyBeforeClose,'sender close hides banner and retains history');c.destroy();const archived=service.appGroupsList.find(group=>group.appName==='Other').items[0];check(archived.summary==='Test' && archived.actions.length===0,'archived content survives without dead actions');service.dismissGroup([archived]);check(service.trackedCount===historyBeforeClose-1,'manual clear removes archived history');service.dismissNotification(a);check(service.trackedCount===historyBeforeClose-2,'manual clear removes live history')
  service.centerOpened=true;check(service.unreadCount===0,'opening center marks read')
  service.dismissAll();check(service.trackedCount===0 && service.appGroupModel.count===0,'clear all removes live and archived entries');console.log('NOTIFICATION_DELIVERY_OK');Qt.quit()
 }}
}''');self.assertIn('NOTIFICATION_DELIVERY_OK',output)
 def test_sender_lookup_resolves_installed_display_name(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);prepare_service(directory);apps=root/'data/applications';apps.mkdir(parents=True)
   (apps/'org.test.Chat.desktop').write_text('[Desktop Entry]\nType=Application\nName=Friendly Chat\nExec=/usr/bin/true\nStartupWMClass=unrelated-window-class\n')
   with patch.dict(os.environ,{'XDG_DATA_HOME':str(root/'data'),'XDG_DATA_DIRS':str(root/'data')}):
    output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope {
 NotifService{id:service}
 property int attempts:0
 Timer{interval:100;running:true;repeat:true;onTriggered:{
  const entry=service.applicationLookup('Friendly Chat')
  if(!entry){if(++attempts<20)return;console.error('Display name not resolved');Qt.exit(79);return}
  if(entry.id!=='org.test.Chat' || service.applicationLookup('Missing Sender')!==null){Qt.exit(80);return}
  console.log('SENDER_DISPLAY_NAME_LOOKUP_OK');Qt.quit()
 }}
}''')
   self.assertIn('SENDER_DISPLAY_NAME_LOOKUP_OK',output)
 def test_click_activates_sender_and_retains_history(self):
  with tempfile.TemporaryDirectory() as directory:
   prepare_service(directory)
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope {
 id:qa
 NotifService{id:service}
 property int launches:0
 property int focuses:0
 property int actions:0
 property int activations:0
 property var lookups:[]
 Connections{target:service;function onNotificationActivated(){qa.activations++}}
 QtObject{id:entry;property string id:'org.test.Mail';function execute(){qa.launches++}}
 QtObject{id:action;property string identifier:'default';function invoke(){qa.actions++;qa.live.closed()}}
 property var live:null
 Component{id:message;QtObject{signal closed();property int id:41;property string desktopEntry:'org.test.Mail.desktop';property string appName:'Friendly Mail';property string appIcon:'mail';property string summary:'New message';property string body:'Hello';property int urgency:1;property var actions:[];function dismiss(){closed()}}}
 function check(ok,label){if(!ok){console.error(label);Qt.exit(78)}}
 Timer{interval:80;running:true;onTriggered:{
  service.applicationLookup=function(id){qa.lookups=qa.lookups.concat([id]);return id==='org.test.Mail.desktop' ? entry:null}
  service.applicationWindows=[{appId:'org.test.Mail',activate:function(){qa.focuses++}}]
  const notification=message.createObject(qa);qa.live=notification
  service.pushPopup(notification)
  check(service.activateNotification(notification) && qa.focuses===1 && qa.launches===0,'click focuses existing sender window')
  check(qa.lookups[0]==='org.test.Mail.desktop' && service.trackedCount===1,'desktop identity takes priority and click retains history')
  notification.actions=[action]
  check(service.activateNotification(notification) && qa.actions===1 && qa.focuses===2,'default action preserves deep link and raises sender window')
  notification.destroy()
  const archived=service.appGroupsList[0].items[0]
  check(archived.desktopEntry==='org.test.Mail.desktop','closed notifications retain desktop identity')
  service.applicationWindows=[]
  check(service.activateNotification(archived) && qa.launches===1 && service.trackedCount===1,'archived notification launches sender without clearing history')
  check(qa.activations===3,'successful activation closes the notification panel')
  check(!service.activateNotification(null),'missing notification is harmless')
  service.applicationLookup=function(id){return null}
  check(!service.activateNotification(archived) && qa.launches===1 && qa.activations===3,'unknown sender does not launch an unrelated application')
  console.log('NOTIFICATION_SENDER_ACTIVATION_OK');Qt.quit()
 }}
}''')
   self.assertIn('NOTIFICATION_SENDER_ACTIVATION_OK',output)
 def test_groups_match_a_full_rebuild_through_any_sequence(self):
  with tempfile.TemporaryDirectory() as directory:
   prepare_service(directory);seed=random.randrange(2**31);print('seed',seed)
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import qs.services
Scope{
 NotifService{id:service}
 property int seed:%d
 function random(n){seed=(seed*1103515245+12345)%%2147483648;return Math.floor(seed/65536)%%n}
 Component{id:message;QtObject{signal closed();property int id:0;property string appName:'';property string summary:'';property int urgency:1;property var actions:[];function dismiss(){closed()}}}
 function state(){const names=model=>{const out=[];for(let i=0;i<model.count;i++)out.push(model.get(i).groupName);return out},read=groups=>groups.map(g=>[g.appName,g.items.map(n=>n.id)])
  return JSON.stringify([service.trackedCount,service.gameMessages.map(n=>n.id),read(service.systemGroupsList),read(service.appGroupsList),names(service.systemGroupModel),names(service.appGroupModel)])}
 function check(ok,label){if(!ok){console.error(label,'seed %d');Qt.exit(81)}}
 Timer{interval:80;running:true;onTriggered:{
  let live=[],kept=[]
  for(let step=1;step<=400;step++){
   const kind=random(10)
   if(kind<6 || !kept.length){const n=message.createObject(null,{id:step,appName:['','Mail','Chat','systemd','Music'][random(5)],urgency:random(8) ? 1:2});live.push(n);kept.push(step);service.pushPopup(n)}
   else if(kind<8 && live.length){live.splice(random(live.length),1)[0].closed()}
   else{const n=service.gameMessages[random(service.gameMessages.length)],id=n.id;live=live.filter(x=>x!==n);kept=kept.filter(x=>x!==id);if(random(2))service.dismissNotification(n);else service.dismissGroup([n])}
   const quick=state();service.rebuild();check(quick===state(),'step '+step+': '+quick+' is not '+state())
   check(JSON.stringify(service.gameMessages.map(n=>n.id).reverse())===JSON.stringify(kept),'step '+step+' lost a notification')
   check(service.gameMessages.every(n=>service.receivedTime(n)>0) && service.unreadCount===kept.length,'step '+step+' unread or time')
  }
  service.dismissAll();check(service.trackedCount===0 && service.unreadCount===0 && service.popupModel.count===0,'clear all')
  console.log('NOTIFICATION_SEQUENCE_OK');Qt.quit()
 }}
}''' % (seed,seed));self.assertIn('NOTIFICATION_SEQUENCE_OK',output)
 def test_burst_keeps_every_notification_and_only_visible_banners(self):
  popup=(Path(SOURCE)/'ui/topbar/statusarea/notifcenter/NotifPopup.qml').read_text()
  # The surface may not outgrow the display, whatever the banners add up to.
  self.assertIn('Math.min(root.displayScreen?.height || 1080,column.implicitHeight+64)',popup)
  self.assertIn("property:'popupLimit'",popup)
  with tempfile.TemporaryDirectory() as directory:
   prepare_service(directory)
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 NotifService{id:service;popupLimit:15}
 Component{id:message;QtObject{signal closed();property int id:0;property string appName:'App'+id%7;property string summary:'';property int urgency:1;property var actions:[];function dismiss(){closed()}}}
 function check(ok,label){if(!ok){console.error(label);Qt.exit(82)}}
 Timer{interval:80;running:true;onTriggered:{
  const all=[];for(let i=1;i<=1000;i++){const n=message.createObject(null,{id:i});all.push(n);service.pushPopup(n)}
  check(service.popupModel.count===15 && service.popupModel.get(0).notifObj===all[999] && service.popupModel.get(14).notifObj===all[985],'the newest banners stay')
  check(service.trackedCount===1000 && service.unreadCount===1000,'the center keeps all of them')
  service.removePopup(all[0],true);all[0].closed();check(service.popupModel.count===15 && service.trackedCount===1000,'closing one without a banner')
  service.dismissAll();check(service.trackedCount===0 && service.popupModel.count===0,'clear all')
  console.log('NOTIFICATION_BURST_OK');Qt.quit()
 }}
}''');self.assertIn('NOTIFICATION_BURST_OK',output)
 def test_history_has_an_end(self):
  with tempfile.TemporaryDirectory() as directory:
   prepare_service(directory)
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 NotifService{id:service;popupLimit:3;historyLimit:20;unreadLimit:60;historySlack:5}
 property var ends:[]
 Component{id:message;QtObject{signal closed();property int id:0;property string appName:'App'+id%3;property string summary:'';property int urgency:1;property var actions:[]
  function dismiss(){ends.push('dismissed');closed()}function expire(){ends.push(id);closed()}}}
 function check(ok,label){if(!ok){console.error(label,service.trackedCount,JSON.stringify(ends),JSON.stringify(ids()));Qt.exit(84)}}
 function ids(){return service.gameMessages.map(n=>n.id).reverse()}
 function range(a,b){const out=[];for(let i=a;i<=b;i++)out.push(i);return out}
 function same(a,b){return JSON.stringify(a)===JSON.stringify(b)}
 property int last:0
 function push(count,urgency){for(let i=0;i<count;i++)service.pushPopup(message.createObject(null,{id:++last,urgency:urgency || 1}))}
 Timer{interval:80;running:true;onTriggered:{
  push(1,2);push(39)
  check(service.trackedCount===40 && !ends.length,'unread ones stay')
  service.centerOpened=true;push(1)
  check(service.trackedCount===41 && !ends.length,'nothing leaves while someone reads')
  service.centerOpened=false
  // 1 is critical; the last three are on the screen, and newest anyway.
  check(service.trackedCount===20 && same(ends,range(2,22)),'the oldest that were read leave, as expired')
  check(same(ids(),[1].concat(range(23,41))),'critical ones stay')
  const quick=JSON.stringify([ids(),service.appGroupsList.map(g=>g.items.map(n=>n.id))]);service.rebuild()
  check(quick===JSON.stringify([ids(),service.appGroupsList.map(g=>g.items.map(n=>n.id))]),'the groups agree')
  service.unread=[];push(5);service.unread=[];push(1);check(service.trackedCount===26,'a few more wait for the next round')
  service.unread=[];push(1);check(service.trackedCount===21,'then they leave in one go')
  // Nobody looks for weeks.
  ends=[];push(500)
  check(service.unreadCount<=65 && service.unreadCount>=60 && service.trackedCount<=90 && ids()[0]===1 && ids().includes(last),'unread ones have an end too')
  check(!ends.includes('dismissed') && !ends.includes(1),'nobody dismissed them')
  service.dismissAll();check(service.trackedCount===0,'clear all')
  console.log('NOTIFICATION_HISTORY_OK');Qt.quit()
 }}
}''');self.assertIn('NOTIFICATION_HISTORY_OK',output)
 def test_stack_clears_when_a_sender_closes_during_its_exit(self):
  stack=(Path(SOURCE)/'ui/topbar/statusarea/notifcenter/NotifStack.qml').read_text().splitlines()
  body='\n'.join(line for line in stack if line.startswith((' property bool dismissing',' property var dismissTargets',' property real departure',' function dismissAnimated',' NumberAnimation{id:exit;')))
  with tempfile.TemporaryDirectory() as directory:
   prepare_service(directory)
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 id:qa
 NotifService{id:service}
 QtObject{id:easing_;function exit(scale){return 60}}
 Item{id:root;property var items:service.appGroupsList[0]?.items || []
'''+body.replace('NotifService.','service.').replace('ShellMotion.','easing_.')+'''
 }
 property var closing:null
 Component{id:message;QtObject{signal closed();property int id:0;property string appName:'Chat';property string summary:'';property int urgency:1;property var actions:[];function dismiss(){closed()}}}
 function check(ok,label){if(!ok){console.error(label);Qt.exit(83)}}
 Timer{interval:80;running:true;onTriggered:{
  for(let i=1;i<=3;i++){const n=message.createObject(null,{id:i});if(i===2)qa.closing=n;service.pushPopup(n)}
  root.dismissAnimated();check(root.dismissing,'exit runs')
  // As the server does: the signal, then the object goes.
  const n=qa.closing;qa.closing=null;n.closed();n.destroy()
  service.pushPopup(message.createObject(null,{id:4}))
 }}
 Timer{interval:400;running:true;onTriggered:{
  check(!root.dismissing && root.departure===1,'the stack takes input again')
  check(service.trackedCount===1 && service.gameMessages[0].id===4,'only what was dismissed is gone')
  console.log('STACK_EXIT_OK');Qt.quit()
 }}
}''');self.assertIn('STACK_EXIT_OK',output)
 @unittest.skipUnless(shutil.which('dbus-daemon') and shutil.which('gdbus'),'Private D-Bus tools required')
 def test_native_notification_is_archived_without_losing_content(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);prepare_service(directory)
   config=root/'bus.conf';config.write_text('<busconfig><type>session</type><listen>unix:path='+directory+'/bus</listen><auth>EXTERNAL</auth><policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy></busconfig>')
   bus=subprocess.Popen(['dbus-daemon','--config-file='+str(config),'--nofork','--print-address=1'],stdout=subprocess.PIPE,text=True)
   try:
    address=bus.stdout.readline().strip()
    # The shell root owns the server; run its own block against this service.
    shell=(Path(SOURCE)/'shell.qml').read_text();start=shell.index('    NotificationServer {')
    server=shell[start:shell.index('\n    }\n',start)+7].replace('NotifService.','service.')
    with patch.dict(os.environ,{'DBUS_SESSION_BUS_ADDRESS':address}):
     output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications
Scope {
 NotifService{id:service}
'''+server+'''
 property int phase:0
 property string notificationId:''
 Process {
  id:sender
  command:['gdbus','call','--session','--dest','org.freedesktop.Notifications','--object-path','/org/freedesktop/Notifications','--method','org.freedesktop.Notifications.Notify','History Test','0','','Retained title','Retained native body','[]',"{'desktop-entry': <'org.example.Mail'>}",'5000']
  stdout:StdioCollector{onStreamFinished:{const match=text.match(/uint32 (\\d+)/);if(match)notificationId=match[1]}}
  onExited:(code,status)=>{if(code!==0){console.error('Native send failed');Qt.exit(72);return}phase=1;step.start()}
 }
 Process {
  id:closer
  command:['gdbus','call','--session','--dest','org.freedesktop.Notifications','--object-path','/org/freedesktop/Notifications','--method','org.freedesktop.Notifications.CloseNotification',notificationId]
  onExited:(code,status)=>{if(code!==0){Qt.exit(73);return}phase=2;step.start()}
 }
 Timer {
  id:step;interval:120;running:true
  onTriggered:{
   if(phase===0){sender.running=true;return}
   if(phase===1){if(!notificationId || service.trackedCount!==1){Qt.exit(74);return}closer.running=true;return}
   const groups=service.appGroupsList,n=groups[0]?.items[0]
   if(service.trackedCount!==1 || groups[0]?.appName!=='History Test' || !n || n.summary!=='Retained title' || n.body!=='Retained native body' || n.desktopEntry!=='org.example.Mail' || n.actions.length!==0){console.error('Native archive lost its content');Qt.exit(75);return}
   service.dismissAll()
   if(service.trackedCount!==0){Qt.exit(76);return}
   console.log('NATIVE_NOTIFICATION_HISTORY_OK');Qt.quit()
  }
 }
}''')
    self.assertIn('NATIVE_NOTIFICATION_HISTORY_OK',output)
    self.assertNotIn("Can't create role for unsupported data type",output)
   finally:
    bus.terminate();bus.wait(timeout=5);bus.stdout.close()
if __name__=='__main__':unittest.main()
