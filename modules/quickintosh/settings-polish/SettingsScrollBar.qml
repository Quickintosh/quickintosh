import QtQuick
import QtQuick.Controls
import qs.services
ScrollBar{
 id:control
 orientation:Qt.Vertical
 readonly property string preference:ShellConfig.options.appearance.scrollbarVisibility
 // Pixel deltas are typical of high-resolution touchpads. A conventional
 // wheel offers no persistent indication of scrollable content.
 property bool preciseInput:false
 // Some pages put the bar in a gutter outside the Flickable. Drive its
 // attached position directly so the track and thumb scroll the same view.
 WheelHandler {
  parent:control
  target:null
  enabled:control.vertical && control.interactive && control.size>0 && control.size<1
  acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad
  onWheel:event=>{
   const delta=event.pixelDelta.y || event.angleDelta.y/120*72
   if (!delta) {
    event.accepted=false
    return
   }
   event.accepted=true
   const step=delta*control.size/Math.max(1,control.height)
   control.position=Math.max(0,Math.min(1-control.size,control.position-step))
  }
 }
 WheelHandler {
  target:null
  parent:control.parent
  acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad
  blocking:false
  onWheel:event=>{
   control.preciseInput=event.device.type===PointerDevice.TouchPad || event.pixelDelta.y!==0 || event.pixelDelta.x!==0
   event.accepted=false
  }
 }
 policy:preference==='always' || (preference==='automatic' && !preciseInput) ? ScrollBar.AlwaysOn:ScrollBar.AsNeeded
 visible:size<1
 minimumSize:.08
 implicitWidth:horizontal ? 32:12
 implicitHeight:horizontal ? 12:32
 verticalPadding:horizontal ? inset:3
 property bool sidebar:false
 horizontalPadding:horizontal ? 3:inset
 property real inset:hovered || pressed ? 0.5 : 1.5
 Behavior on inset {
  NumberAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:140}
 }
 hoverEnabled:true
 contentItem:Rectangle{
  implicitWidth:6;implicitHeight:32;radius:width/2;antialiasing:true
  color:Theme.textSecondary
  opacity:control.pressed || control.hovered ? .9:control.policy===ScrollBar.AlwaysOn || control.active ? .65:0
  Behavior on opacity{NumberAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:150}}
 }
 background:Rectangle{
  radius:6;color:Theme.isLight ? '#10000000':'#40000000'
  visible:control.active || control.hovered || control.policy===ScrollBar.AlwaysOn
 }
}
