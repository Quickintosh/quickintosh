import QtQuick
Item {
 id:root
 property bool requested:false
 property bool hidden:false
 property real visibilityProgress:1
 property real collapseProgress:0
 property bool reducedMotion:false
 property bool permitted:true
 property string phase:'idle'
 readonly property bool active:phase!=='idle'
 readonly property bool blank:phase==='revealing' || phase==='primed'
 readonly property bool allowExpansion:phase==='idle' || phase==='expanded'
 signal finished(bool restoreHidden)
 function advance() {
  if(phase==='revealing' && visibilityProgress>=.985){phase='primed';cleanFrame.restart()}
  else if(phase==='closing' && collapseProgress<=.005){phase='idle';finished(true)}
 }
 function cancel(){cleanFrame.stop();phase='idle'}
 onRequestedChanged: {
  if(requested){
   if(!permitted)return
   if(active || hidden || visibilityProgress<.985){cleanFrame.stop();phase='revealing';advance()}
  } else if(active){cleanFrame.stop();phase='closing';advance()}
 }
 onVisibilityProgressChanged:advance()
 onCollapseProgressChanged:advance()
 onPermittedChanged:{
  if(!permitted)cancel()
  else if(requested && (hidden || visibilityProgress<.985)){phase='revealing';advance()}
 }
 Component.onCompleted:if(requested && permitted && (hidden || visibilityProgress<.985)){phase='revealing';advance()}
 Timer{id:cleanFrame;interval:root.reducedMotion ? 0:24;onTriggered:{if(root.requested && root.permitted)root.phase='expanded';else{root.phase='closing';root.advance()}}}
}
