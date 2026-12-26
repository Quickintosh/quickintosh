pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
Singleton {
 id:root
 reloadableId:'keepAwake'
 QtObject{id:ownership;property var tokens:({})}
 readonly property bool ownsInhibition:Object.keys(ownership.tokens).length>0
 function claimOwner(owner){if(!owner)return;const key=String(owner);if(ownership.tokens[key])return;const next=Object.assign({},ownership.tokens);next[key]=true;ownership.tokens=next;sync()}
 function releaseOwner(owner){const key=String(owner);if(!ownership.tokens[key])return;const next=Object.assign({},ownership.tokens);delete next[key];ownership.tokens=next}
 property bool enabled:false
 property double until:0
 property double now:Date.now()
 property bool restoring:false
 property bool workerReady:false
 property bool systemInhibited:false
 property string error:''
 readonly property int remainingMinutes:enabled && until>0 ? Math.max(0,Math.ceil((until-now)/60000)):0
 function persist(){if(!restoring && ShellConfig.ready){restoring=true;ShellConfig.options.session.keepAwakeUntil=until;ShellConfig.options.session.keepAwake=enabled;restoring=false}}
 // The helper holds the inhibition for as long as it runs, and there is none without it.
 readonly property bool wanted:enabled && ownsInhibition && ShellConfig.ready
 onWantedChanged:sync()
 function sync(){
  if(!wanted){if(worker.running)worker.stdinEnabled=false}
  else if(!worker.running){worker.stdinEnabled=true;worker.running=true}
  else if(workerReady && worker.stdinEnabled)worker.write(JSON.stringify({action:'enable'})+'\n')
 }
 function start(minutes){
  if(!Number.isFinite(minutes) || !Number.isInteger(minutes) || minutes < -1 || minutes>480)return
  if(minutes===0){stop();return}
  restoring=true;now=Date.now();until=minutes<0 ? 0:now+minutes*60000;enabled=true;restoring=false;persist();sync()
 }
 function stop(){restoring=true;enabled=false;until=0;error='';restoring=false;persist();sync()}
 function toggle(){if(enabled)stop();else start(-1)}
 function _restore(){
  if(!ShellConfig.ready)return
  restoring=true;now=Date.now();const saved=Number(ShellConfig.options.session.keepAwakeUntil);const deadline=Number.isFinite(saved) && saved>0 ? saved:0
  enabled=ShellConfig.options.session.keepAwake && (deadline<=0 || deadline>now);until=enabled ? Math.max(0,deadline):0
  restoring=false;persist();sync()
 }
 onEnabledChanged:{if(!restoring){if(!enabled)until=0;persist();sync()}}
 Component.onCompleted:root._restore()
 Connections{target:ShellConfig;function onReadyChanged(){root._restore()}}
 Connections{target:ShellConfig.options.session;function onKeepAwakeChanged(){if(!root.restoring)restoreSoon.restart()}function onKeepAwakeUntilChanged(){if(!root.restoring)restoreSoon.restart()}}
 Timer{id:restoreSoon;interval:0;onTriggered:root._restore()}
 Timer{interval:1000;repeat:true;running:root.enabled && root.until>0;onTriggered:{root.now=Date.now();if(root.ownsInhibition && root.now>=root.until)root.stop()}}
 Timer{interval:30000;repeat:true;running:root.ownsInhibition && root.enabled && !root.systemInhibited;onTriggered:root.sync()}
 Process {
  id:worker
  command:['@@shelfPython@@/bin/python3',Quickshell.shellPath('island-shelf/awake_inhibit.py')]
  stdout:SplitParser{onRead:line=>{try{const data=JSON.parse(line);if(data.type==='ready'){root.workerReady=true;root.sync()}else if(data.type==='inhibit'){root.systemInhibited=data.active===true;root.error=data.error ? I18n.tr('System sleep inhibition is unavailable. Display idle prevention remains active.'):''}}catch(_){root.error=I18n.tr('System sleep inhibition returned an invalid response.')}}}
  onExited:{const left=!stdinEnabled;root.workerReady=false;root.systemInhibited=false;if(root.wanted && left)Qt.callLater(root.sync);else if(root.wanted)root.error=I18n.tr('System sleep inhibition is unavailable. Display idle prevention remains active.')}
 }
}
