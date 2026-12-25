pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.ui.topbar.menubar.globalmenu
Singleton {
 id:root
 property var menus:[]
 property int actionSerial:0
 property bool locationInUse:false
 readonly property int focusedPid:GlobalMenuService.desktopMode ? 0:Number(GlobalMenuService.windowSnapshot?.pid || 0)
 function send(data){if(worker.running)worker.write(JSON.stringify(data)+'\n')}
 onFocusedPidChanged:{menus=[];send({focus:focusedPid})}
 function invoke(owner,id,targetPid){send({action:'invoke',owner:owner,id:id,targetPid:targetPid || root.focusedPid,token:++root.actionSerial})}
 function open(owner,id){send({action:'open',owner:owner,id:id})}
 Process{id:worker;running:true;stdinEnabled:true;command:['@@quickLookPython@@/bin/python3',Quickshell.shellPath('services/appmenu-broker.py')]
  onStarted:root.send({focus:root.focusedPid})
  onExited:root.locationInUse=false
  stdout:SplitParser{onRead:line=>{try{const result=JSON.parse(line);if(result.location!==undefined)root.locationInUse=result.location;else if(result.actionResult!==undefined){if(!result.ok)MenuActions.report(result.error || 'Action failed')}else if(result.pid===root.focusedPid)root.menus=result.menus}catch(error){console.warn('App menu response:',error)}}}
 }
}
