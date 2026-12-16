import "../island-shelf"
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Controls.impl as ControlsImpl
import QtQuick.Layouts
import qs.settingsapp
import qs.services
import qs.components

Item {
 id:root;Layout.fillWidth:true;implicitHeight:entry.implicitHeight
 readonly property var cfg:ShellConfig.options.edges
 readonly property var ids:['none','launchpad','spotlight','controlCenter','notifications','widgets','clipboard','quickNote','focus','lock','sleep']
 readonly property var labels:['—','Applications','Spotlight','Control Center','Notification Center','Edit Widgets','Clipboard','Quick Note','Focus','Lock Screen','Put Display to Sleep']
 function open(){editor.open()}
 SettingsCard{id:entry;width:parent.width;title:I18n.tr('Hot Corners');SettingsRow{objectName:'hot-corners-open';iconIndex:-1;label:I18n.tr('Hot Corners');kind:'navigate';onActivated:root.open()}}

 Dialog {
  id:editor;objectName:'hot-corners-dialog'
  parent:Overlay.overlay;anchors.centerIn:parent
  width:Math.min(700,parent.width-48);height:Math.min(650,parent.height-48)
  modal:true;dim:false;focus:true;padding:20
  background:Rectangle{radius:18;color:Theme.isLight ? "#ffffff":"#2b2b2d";border.width:1;border.color:Theme.cardRim}
  header:Item {
   implicitHeight:58
   Text{anchors{left:parent.left;leftMargin:20;verticalCenter:parent.verticalCenter}text:I18n.tr('Hot Corners');color:Theme.textPrimary;font.family:'SF Pro Display';font.pixelSize:20;font.weight:Font.DemiBold}
  }
  contentItem:ScrollView {
   clip:true;contentWidth:availableWidth
   ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
   ColumnLayout {
    width:parent.width;spacing:16
    SettingsCard{SettingsRow{label:I18n.tr('Enable Hot Corners');kind:'switch';checked:root.cfg.hotCorners;onToggled:value=>root.cfg.hotCorners=value}}
    Item {
     Layout.fillWidth:true;Layout.preferredHeight:260
     Item {
      id:monitor
      anchors.centerIn:parent
      width:Math.min(176,parent.width*.27);height:width
      readonly property string wallpaper:WallpaperSettings.previewPath('','desktop')
      onWallpaperChanged:if(wallpaper && WallpaperSettings.isVideo(wallpaper))WallpaperLibrary.request(wallpaper)
      Image {
       x:monitor.width*30/256;y:monitor.height*47/256
       width:monitor.width*196/256;height:monitor.height*122/256
       source:!monitor.wallpaper ? '':WallpaperSettings.isVideo(monitor.wallpaper) ? (WallpaperLibrary.thumbnails[monitor.wallpaper] || ''):QuickLookState.urlFor(monitor.wallpaper)
       asynchronous:true;sourceSize:Qt.size(480,320);fillMode:Image.PreserveAspectCrop;clip:true
      }
      ControlsImpl.IconImage {
       anchors.fill:parent
       source:"../assets/control-gallery/monitor.png"
       color:Theme.isLight ? "#57585d" : "#98999e"
       mipmap:true
      }
     }
     Repeater {
      model:['topLeft','topRight','bottomLeft','bottomRight']
      ColumnLayout {
       id:corner;required property string modelData;required property int index
       width:Math.min(235,(parent.width-16)/2);x:index%2 ? parent.width-width:0;y:index<2 ? 0:174;spacing:6
       Text{font.family:'SF Pro Text';text:I18n.tr(['Top Left','Top Right','Bottom Left','Bottom Right'][corner.index]);color:Theme.textSecondary;font.pixelSize:12}
       TahoeCombo{objectName:'hot-corner-choice-'+corner.index;Layout.fillWidth:true;model:root.labels;currentIndex:Math.max(0,root.ids.indexOf(root.cfg[corner.modelData+'Action']));onActivated:index=>root.cfg[corner.modelData+'Action']=root.ids[index]}
       RowLayout {
        spacing:3
        Repeater{model:[{label:'⌘',bit:Qt.MetaModifier},{label:'⌥',bit:Qt.AltModifier},{label:'⌃',bit:Qt.ControlModifier},{label:'⇧',bit:Qt.ShiftModifier}]
         TahoeButton{required property var modelData;text:modelData.label;checkable:true;checked:!!(root.cfg[corner.modelData+'Modifiers'] & modelData.bit);onClicked:root.cfg[corner.modelData+'Modifiers']=root.cfg[corner.modelData+'Modifiers'] ^ modelData.bit;Layout.preferredWidth:40}
        }
       }
      }
     }
    }
    SettingsCard {
     SettingsRow{label:I18n.tr('Disable Hot Corners in full screen');kind:'switch';checked:root.cfg.hideHotCornersFullscreen;onToggled:value=>root.cfg.hideHotCornersFullscreen=value}
     SettingsRow{label:I18n.tr('Activation delay');kind:'slider';minimum:0;maximum:1500;step:1;number:root.cfg.hotCornerDelay;value:root.cfg.hotCornerDelay+' ms';onCommitted:value=>root.cfg.hotCornerDelay=Math.round(value)}
    }
   }
  }
  footer:Item {
   implicitHeight:52
   ShelfButton{objectName:'hot-corners-done';anchors{right:parent.right;rightMargin:20;verticalCenter:parent.verticalCenter}text:I18n.tr('Done');onClicked:editor.close()}
  }
 }
}
