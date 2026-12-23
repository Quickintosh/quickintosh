pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
Singleton {
 id:root
 property int serial:0
 property bool ready:false
 property var pending:({})
 property var queue:[]
 signal completed(int token,bool success,string message)
 function report(message){Quickshell.execDetached(['notify-send','--app-name=Quickintosh',I18n.tr('Unable to complete action'),I18n.tr(message)])}
 function request(action){
  const token=++serial
  if(Object.keys(pending).length>=16){root.report('Too many pending actions');return 0}
  pending[token]=true
  action=Object.assign({},action,{token:token})
  if(root.ready)worker.write(JSON.stringify(action)+'\n')
  else{queue=queue.concat([action]);worker.running=true}
  return token
 }
 function windowAction(target,action){return request({kind:'window',target:target,action:action})}
 function command(argv){return request({kind:'command',argv:argv})}
 function location(name){return request({kind:'location',directory:name})}
 function shortcut(target,steps,terminalAction){return request({kind:'shortcut',target:target,steps:steps,terminalAction:terminalAction || ''})}
 Process{
  id:worker;running:true;stdinEnabled:true;command:['@@activityMonitorPython@@/bin/python3',Quickshell.shellPath('services/menu-actions.py')]
  onStarted:{root.ready=true;for(const item of root.queue)worker.write(JSON.stringify(item)+'\n');root.queue=[]}
  stdout:SplitParser{onRead:line=>{try{const result=JSON.parse(line);delete root.pending[result.token];if(!result.ok)root.report(result.error);root.completed(result.token || 0,!!result.ok,result.error || '')}catch(error){console.warn('Invalid menu action response')}}}
  onExited:{root.ready=false;const tokens=Object.keys(root.pending);root.pending=({});root.queue=[];if(tokens.length){root.report('The menu action service stopped');for(const token of tokens)root.completed(Number(token),false,'The menu action service stopped')}}
 }
}
