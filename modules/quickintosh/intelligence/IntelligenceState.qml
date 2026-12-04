pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.ui.topbar.statusarea.ai
Singleton {
 id:root
 property var session:({status:'unauthenticated'})
 property var models:[]
 property string model:''
 property string voice:'vale'
 readonly property var voices:['arbor','breeze','cove','ember','juniper','maple','sol','spruce','vale']
 readonly property var voiceLabels:['Arbor','Breeze','Cove','Ember','Juniper','Maple','Sol','Spruce','Vale']
 property string userCode:''
 property string error:''
 property bool busy:false
 property bool loginPending:false
 property double loginDeadline:0
 property string requested:''
 property string pending:''
 function run(action){if(worker.running){pending=action;return}error='';requested=action;busy=true;worker.command=[@PYTHON@,'-S',Quickshell.shellDir+'/intelligence/control.py',action];worker.running=true}
 function selectVoice(value){if(worker.running || !voices.includes(value))return;requested='preferences';worker.command=[@PYTHON@,'-S',Quickshell.shellDir+'/intelligence/control.py','preferences','--voice',value];worker.running=true}
 function refresh(){run('web-status')}
 function signIn(){loginPending=true;loginDeadline=Date.now()+300000;run('web-login')}
 function signOut(){loginPending=false;IntelligencePopupState.dismiss();run('web-logout')}
 function selectModel(value){if(worker.running)return;requested='preferences';worker.command=[@PYTHON@,'-S',Quickshell.shellDir+'/intelligence/control.py','preferences','--value',value];worker.running=true}
 Process {
  id:worker
  stdout:StdioCollector{onStreamFinished:{try{
   const data=JSON.parse(text)
   if(data.error){root.error=I18n.tr(data.message || 'Unable to connect to ChatGPT. Please try again.');return}
   if(root.requested==='web-login'){root.userCode='';root.session={status:'pending'}}
   else if(root.requested==='models'){root.models=data.models || [];if(!root.pending)root.pending='preferences'}
   else if(root.requested==='preferences'){root.model=data.model || root.models[0] || '';root.voice=data.voice || 'vale'}
   else {root.session=data;if(data.status==='authenticated')root.loginPending=false;else if(root.loginPending && Date.now()<root.loginDeadline)root.session={status:'pending'};else root.loginPending=false;if(root.requested==='web-logout'){root.userCode='';root.models=[];root.model=''}if(data.status==='authenticated'){root.userCode='';AiConfig.set('provider','chatgpt');if(!root.pending)root.pending='preferences'}}
  }catch(error){root.error=I18n.tr('Unable to connect to ChatGPT. Please try again.')}}}
  onExited:{root.busy=false;if(root.pending){const action=root.pending;root.pending='';Qt.callLater(()=>root.run(action))}}
 }
 Timer{interval:5000;repeat:true;running:root.loginPending && !root.busy;onTriggered:root.refresh()}
}
