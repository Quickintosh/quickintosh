import QtQuick
import QtQuick.Controls
import qs.services
ScrollBar{
 id:control
 orientation:Qt.Vertical
 policy:ShellConfig.options.appearance.scrollbarVisibility==='always' ? ScrollBar.AlwaysOn:ScrollBar.AsNeeded
 minimumSize:.08
 implicitWidth:10
 padding:3
 active:true
 contentItem:Rectangle{
  implicitWidth:4;implicitHeight:32;radius:2
  color:Theme.textSecondary
  opacity:control.pressed || control.hovered ? .9:ShellConfig.options.appearance.scrollbarVisibility==='scrolling' ? (control.active ? .65:0):.65
 }
 background:Item{}
}
