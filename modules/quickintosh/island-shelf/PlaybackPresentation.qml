import QtQuick
import qs.services

// Hosts animate their complete surface, never individual metadata children.
// A paused player remains inspectable when explicitly opened by the user.
Item {
 id:root
 visible:false
 property bool presented:false
 property bool playing:false
 property bool suspended:false
 property bool initialized:false
 property bool wanted:true
 property bool hidden:false
 property real progress:1
 signal dismissed()
 function reveal(){hidden=false;wanted=true;progress=1}
 function updatePlayback(){
  if(!initialized || !presented || suspended)return
  if(playing){hidden=false;wanted=true;progress=1}
  else{wanted=false;progress=0}
 }
 onPlayingChanged:{if(playing && initialized)reveal();else updatePlayback()}
 onPresentedChanged:if(presented)reveal()
 onSuspendedChanged:if(suspended)reveal()
 onProgressChanged:if(initialized && !wanted && progress===0 && !hidden){hidden=true;dismissed()}
 Behavior on progress{enabled:root.initialized && !SettingsPreferences.accessibility.reduceMotion;NumberAnimation{duration:280;easing.type:Easing.InOutCubic}}
 Component.onCompleted:initialized=true
}
