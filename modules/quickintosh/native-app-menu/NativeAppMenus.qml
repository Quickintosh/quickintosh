pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.ui.topbar.menubar.globalmenu
Singleton {
 id:root
 property var menus:[]
 readonly property int focusedPid:GlobalMenuService.desktopMode ? 0:Number(GlobalMenuService.windowSnapshot?.pid || 0)
 function send(data){if(worker.running)worker.write(JSON.stringify(data)+'\n')}
 onFocusedPidChanged:{menus=[];send({focus:focusedPid})}
 function invoke(owner,id){send({action:'invoke',owner:owner,id:id})}
 function open(owner,id){send({action:'open',owner:owner,id:id})}
 Process{id:worker;running:true;stdinEnabled:true;command:['@PYTHON@',Quickshell.shellPath('services/appmenu-broker.py')]
  onStarted:root.send({focus:root.focusedPid})
  stdout:SplitParser{onRead:line=>{try{const result=JSON.parse(line);if(result.pid===root.focusedPid)root.menus=result.menus}catch(error){console.warn('App menu response:',error)}}}
 }
}
