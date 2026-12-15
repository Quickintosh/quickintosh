import QtQuick
import QtQuick.Controls
import qs.services
ScrollBar{
 id:control
 orientation:Qt.Vertical
 policy:ShellConfig.options.appearance.scrollbarVisibility==='always' ? ScrollBar.AlwaysOn:ScrollBar.AsNeeded
 minimumSize:.08
 implicitWidth:12
 verticalPadding:3
 property bool sidebar:false
 horizontalPadding:hovered || pressed ? (sidebar ? 3:2) : (sidebar ? 4:3)
 Behavior on horizontalPadding {
  NumberAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:140}
 }
 hoverEnabled:true
 contentItem:Rectangle{
  implicitWidth:6;implicitHeight:32;radius:width/2;antialiasing:true
  color:Theme.textSecondary
  opacity:control.pressed || control.hovered ? .9:ShellConfig.options.appearance.scrollbarVisibility==='always' || control.active ? .65:0
  Behavior on opacity{NumberAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:150}}
 }
 background:Item{}
}
