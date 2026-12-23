import qs.startup as Startup
import QtQuick
import QtQuick.Window
import Quickshell
import QtQuick.Controls
import QtQuick.Layouts
import qs.services
import qs.settingsapp as Settings
import qs.components
RowLayout {
 id:root
 function open(){chooser.openFor(root.value)}
 property bool compact:false
 property string routeIcon:""
 Settings.SettingsSidebarIcon{visible:!!root.routeIcon;Layout.preferredWidth:22;Layout.preferredHeight:22;source:visible ? Quickshell.shellDir+"/assets/icons/settings/"+root.routeIcon : ""}
 property string label:I18n.tr('Color')
 property color value:'#0088ff'
 signal picked(color value)
 Layout.fillWidth:true;implicitHeight:48;spacing:12
 Text{visible:!root.compact;Layout.fillWidth:true;text:root.label;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13}
 TahoeButton{
  text:String(root.value).toUpperCase();implicitWidth:145
  onClicked:root.open()
  Rectangle{width:16;height:16;radius:8;color:root.value;anchors.left:parent.left;anchors.leftMargin:10;anchors.verticalCenter:parent.verticalCenter;border.width:1;border.color:'#40ffffff'}
 }
 FloatingWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

  id:chooser;objectName:'color-picker-window';property color chosen:root.value
  onChosenChanged:if(hex)hex.text=String(chosen)
  parentWindow:root.QsWindow.window
  title:I18n.tr(root.label);visible:false
  // The compositor clips this native window. Transparent corners expose the glass behind it.
  color:Theme.isLight ? '#ffffff':'#2b2b2d'
  implicitWidth:360;implicitHeight:column.implicitHeight+44
  minimumSize:Qt.size(implicitWidth,implicitHeight);maximumSize:minimumSize
  function openFor(value){
   if(visible){contentItem.Window.window?.requestActivate();return}
   chosen=value;hex.text=String(chosen);visible=true
   Qt.callLater(()=>windowFocus.forceActiveFocus())
  }
  function close(){visible=false}
  onClosed:close()
  Binding{target:chooser.contentItem.Window.window;property:'modality';value:Qt.WindowModal;when:!!target}
  Rectangle{
   objectName:'color-picker-background'
   anchors.fill:parent
   color:chooser.color
   radius:12
   border.width:SettingsPreferences.accessibility.increaseContrast ? 2:1
   border.color:SettingsPreferences.accessibility.increaseContrast ? Theme.textSecondary:Theme.isLight ? '#12000000':'#10ffffff'
  }
  FocusScope{
   id:windowFocus;anchors.fill:parent;focus:true
   Keys.onEscapePressed:event=>{chooser.close();event.accepted=true}
   ColumnLayout{id:column;anchors{left:parent.left;right:parent.right;top:parent.top;margins:22}spacing:16
    Item{objectName:'color-picker-drag-header';Layout.fillWidth:true;implicitHeight:Math.max(26,heading.implicitHeight)
     Text{id:heading;anchors.fill:parent;text:I18n.tr(root.label);color:Theme.textPrimary;font.pixelSize:18;font.bold:true;verticalAlignment:Text.AlignVCenter}
     MouseArea{anchors.fill:parent;cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor;onPressed:chooser.startSystemMove()}
    }
    Rectangle{objectName:'color-picker-preview';Layout.fillWidth:true;Layout.preferredHeight:56;radius:12;color:chooser.chosen;border.width:1;border.color:'#30ffffff'}
    GridLayout{columns:8;rowSpacing:10;columnSpacing:10
     Repeater{model:['#ff453a','#ff9f0a','#ffd60a','#30d158','#64d2ff','#0a84ff','#5e5ce6','#bf5af2','#ff375f','#a2845e','#ffffff','#b8b8bf','#676770','#303038','#121216','#000000']
      delegate:Rectangle{required property string modelData;Layout.preferredWidth:30;Layout.preferredHeight:30;radius:15;color:modelData;border.width:chooser.chosen.toString()===modelData ? 3:1;border.color:Theme.textSecondary;MouseArea{anchors.fill:parent;onClicked:chooser.chosen=parent.modelData}}
     }
    }
    Repeater{model:['Hue','Saturation','Brightness']
     delegate:RowLayout{required property string modelData;required property int index;Layout.fillWidth:true;spacing:12
      Text{Layout.preferredWidth:76;text:I18n.tr(parent.modelData);color:Theme.textSecondary;font.pixelSize:12}
      TahoeSlider{objectName:'color-picker-slider-'+parent.index;Layout.fillWidth:true;from:0;to:1;value:parent.index===0 ? Math.max(0,chooser.chosen.hsvHue):parent.index===1 ? chooser.chosen.hsvSaturation:chooser.chosen.hsvValue
       onMoved:chooser.chosen=Qt.hsva(parent.index===0 ? value:Math.max(0,chooser.chosen.hsvHue),parent.index===1 ? value:chooser.chosen.hsvSaturation,parent.index===2 ? value:chooser.chosen.hsvValue,1)
      }
     }
    }
    TahoeField{id:hex;objectName:'color-picker-hex';Layout.fillWidth:true;text:String(chooser.chosen);selectByMouse:true;validator:RegularExpressionValidator{regularExpression:/#[0-9a-fA-F]{6}/} onTextEdited:if(acceptableInput)chooser.chosen=text;onEditingFinished:if(acceptableInput)chooser.chosen=text}
    RowLayout{Layout.alignment:Qt.AlignRight
     TahoeButton{objectName:'color-picker-cancel';text:I18n.tr('Cancel');onClicked:chooser.close()}
     TahoeButton{objectName:'color-picker-done';text:I18n.tr('Done');highlighted:true;enabled:hex.acceptableInput;onClicked:{root.picked(hex.text);chooser.close()}}
    }
   }
  }
 }
}
