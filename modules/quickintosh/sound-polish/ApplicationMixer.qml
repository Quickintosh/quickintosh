import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.Pipewire
import qs.services
import qs.components
import qs.settingsapp
SettingsCard {
 id:root
 title:I18n.tr('Application Volume')
 property bool active:false
 readonly property var streams:active ? Pipewire.nodes.values.filter(n=>n.isStream && n.audio && n.isSink):[]
 PwObjectTracker{objects:root.streams}
 readonly property var groups:{
  const result=[]
  for(const node of streams){
   const props=node.properties || {};const key=props['application.id'] || props['application.process.binary'] || props['application.name'] || node.name
   let group=result.find(g=>g.key===key)
   if(!group){group={key:key,name:props['application.name'] || node.description || node.name,icon:props['application.icon-name'] || node.name,nodes:[]};result.push(group)}
   group.nodes.push(node)
  }
  return result
 }
 Repeater{
  model:ScriptModel{values:root.groups;objectProp:'key'}
  delegate:RowLayout{
   id:entry
   required property var modelData
   Layout.fillWidth:true;spacing:12
   readonly property var nodes:modelData.nodes
   readonly property var first:nodes[0]
   Image{Layout.preferredWidth:24;Layout.preferredHeight:24;source:IconResolver.forAppId(entry.modelData.icon);sourceSize:Qt.size(72,72);fillMode:Image.PreserveAspectFit}
   Text{Layout.fillWidth:true;Layout.minimumWidth:60;text:entry.modelData.name;elide:Text.ElideRight;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13}
   Text{Layout.preferredWidth:42;text:Math.round(level.value*100)+'%';color:Theme.textSecondary;font.pixelSize:11;horizontalAlignment:Text.AlignRight}
   TahoeSlider{
    id:level;Layout.preferredWidth:160;Layout.maximumWidth:root.width*.32;from:0;to:2;stepSize:.01;fillColor:Theme.accent
    property var gestureNodes:[]
    Binding{target:level;property:'value';value:entry.first?.audio?.volume || 0;when:!level.pressed;restoreMode:Binding.RestoreNone}
    onPressedChanged:{if(pressed)gestureNodes=entry.nodes.slice();else gestureNodes=[]}
    onMoved:{const targets=pressed ? gestureNodes:entry.nodes;for(const n of targets)if(root.streams.includes(n) && n.audio)n.audio.volume=value}
    Accessible.name:entry.modelData.name+' '+I18n.tr('Volume')
   }
   TahoeButton{text:entry.first?.audio?.muted ? I18n.tr('Unmute'):I18n.tr('Mute');onClicked:{const muted=!entry.first?.audio?.muted;for(const n of entry.nodes)if(n.audio)n.audio.muted=muted}}
  }
 }
 Text{Layout.fillWidth:true;visible:root.groups.length===0;text:I18n.tr('No applications playing audio');color:Theme.textSecondary;font.pixelSize:12;wrapMode:Text.WordWrap}
 Text{Layout.fillWidth:true;text:I18n.tr('100% is normal volume');color:Theme.textSecondary;font.pixelSize:11}
}
