pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.rosa.services
Singleton {
 id:root
 property int pid:0
 property bool active:false
 property double startedAt:0
 property int elapsed:0
 property string file:""
 readonly property string monitor:Focus.screen ? Focus.screen.name : ""
 readonly property string clock:Math.floor(root.elapsed/60)+":"+String(root.elapsed%60).padStart(2,"0")
 FileView {
  path:(Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME")+"/.local/state")+"/nixos-rice/wf-recorder.pid"
  watchChanges:true; printErrors:false
  onFileChanged:reload()
  onLoaded:{root.pid=parseInt(text().trim())||0;if(root.pid>0){root.startedAt=Date.now()/1000;check.running=true}}
  onLoadFailed:{root.pid=0;root.active=false}
 }
 Process {id:check;command:["kill","-0",String(root.pid)];onExited:code=>{root.active=code===0;if(!root.active)root.pid=0}}
 Timer {interval:1000;repeat:true;running:root.pid>0;onTriggered:{if(!check.running)check.running=true;root.elapsed=Math.max(0,Math.floor(Date.now()/1000-root.startedAt))}}
 function stop(){if(root.active)Quickshell.execDetached(["rice-shell","action","screen-record"])}
}
