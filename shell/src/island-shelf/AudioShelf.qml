import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell.Widgets
import Quickshell.Services.Pipewire
import qs.services
Item{
 id:root
 property bool inputs:false
 property bool boost:false
 readonly property var streams:Pipewire.nodes.values.filter(n=>n.isStream && n.audio && n.isSink!==inputs && !/^(input|output)\.qi-send-/.test(n.name))
 readonly property var groups:AudioApps.groups(streams, false)
 PwObjectTracker{objects:root.visible ? root.streams:[]}
 ColumnLayout{anchors.fill:parent;spacing:10
  RowLayout{Layout.fillWidth:true;spacing:6
   ShelfButton{objectName:'audio-output-mode';implicitWidth:30;implicitHeight:30;icon:'notch/volume-2.svg';selected:!root.inputs;selectedColor:'#59370c';foreground:!root.inputs ? '#ffad32':'#aaaab3';accessibleLabel:I18n.tr('Application output');onClicked:root.inputs=false}
   ShelfButton{objectName:'audio-input-mode';implicitWidth:30;implicitHeight:30;icon:'notch/mic.svg';selected:root.inputs;selectedColor:'#59370c';foreground:root.inputs ? '#ffad32':'#aaaab3';accessibleLabel:I18n.tr('Application input');onClicked:root.inputs=true}
   Item{Layout.fillWidth:true}
   ShelfButton{objectName:'audio-boost';implicitHeight:30;selected:root.boost;selectedColor:'#59370c';text:root.boost ? '200%':'100%';accessibleLabel:I18n.tr('Allow volume above 100%');onClicked:root.boost=!root.boost}
   ShelfButton{implicitWidth:30;implicitHeight:30;icon:'notch/rotate-ccw.svg';accessibleLabel:I18n.tr('Reset application volumes');enabled:root.streams.length>0;onClicked:root.streams.forEach(n=>{n.audio.volume=1;n.audio.muted=false})}
  }
  ListView{id:list;Layout.fillWidth:true;Layout.fillHeight:true;spacing:6;clip:true;model:root.groups
   ScrollBar.vertical:ShelfScrollBar{}
   delegate:Item{id:row;required property var modelData;width:Math.max(0,list.width-16);height:40
    readonly property var audio:modelData.nodes[0]?.audio
    readonly property bool muted:!!audio?.muted
    function toggleMute(){
     const mute=!muted
     for (const node of modelData.nodes) if(node.audio)node.audio.muted=mute
    }
    Slider{id:volume;objectName:'audio-volume';anchors.fill:parent;padding:0;from:0;to:root.boost ? 2:1;value:row.audio?.volume ?? 0;onMoved:{for(const node of row.modelData.nodes)if(node.audio)node.audio.volume=value}Accessible.name:I18n.tr('%1 volume').arg(row.modelData.name)
     property bool held:false
     onPressedChanged:{if(held!==pressed){held=pressed;ShelfState.interaction(held)}}
     Component.onDestruction:if(held)ShelfState.interaction(false)
     background:ClippingRectangle{x:0;y:0;width:volume.availableWidth;height:volume.availableHeight;radius:20;color:'#101012'
      Rectangle{width:parent.width*volume.visualPosition;height:parent.height;color:row.muted ? '#1a19191c':volume.value>1 ? '#56ffad32':'#38ffffff'}
      Rectangle{visible:root.boost;x:Math.floor(parent.width/2);width:2;height:parent.height;color:'#4d77777d'}
     }
     handle:Item{}
    }
    RowLayout{anchors.fill:parent;anchors.leftMargin:14;anchors.rightMargin:14;spacing:10
     Image{Layout.preferredWidth:18;Layout.preferredHeight:18;source:row.modelData.app===AudioApps.shellId ? AudioApps.shellIcon : IconResolver.forAppId(row.modelData.icon || row.modelData.node);sourceSize:Qt.size(36,36);fillMode:Image.PreserveAspectFit;asynchronous:true}
     Text{Layout.fillWidth:true;text:row.modelData.name;elide:Text.ElideRight;color:row.muted ? '#78787d':ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:13;font.weight:Font.DemiBold;textFormat:Text.PlainText}
     ShelfButton{implicitWidth:28;implicitHeight:28;flat:true;icon:row.muted ? 'volume-off':root.inputs ? 'mic':'volume';foreground:row.muted ? '#ffad32':ShelfStyle.secondary;accessibleLabel:row.muted ? I18n.tr('Unmute'):I18n.tr('Mute');onClicked:row.toggleMute()}
     Text{text:Math.round((row.audio?.volume ?? 0)*100)+'%';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
    }
    TapHandler{acceptedButtons:Qt.RightButton;onTapped:row.toggleMute()}
   }
   Text{anchors.centerIn:parent;visible:list.count===0;text:root.inputs ? I18n.tr('No microphone streams'):I18n.tr('No active audio streams');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:13}
  }
 }
}
