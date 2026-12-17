import QtQuick
import Quickshell
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.impl as ControlsImpl
import qs.components
import qs.services
Item{
 id:root
 property bool groupSeparator:false
 property int iconIndex:-1
 property string routeIcon:''
 property string label:''
 property string description:''
 property string value:''
 property int maximumLength:32767
 property string kind:'info'
 property bool checked:false
 property bool separator:true
 property bool available:true
 property var choices:[]
 property int selection:0
 property real number:0
 property real minimum:0
 property real maximum:1
 property real step:0.01
 property bool resetVisible:false
 property bool resetEnabled:false
 signal resetRequested()
 property string buttonText:'Open…'
 property string secondaryButtonText:''
 signal secondaryActivated()
 signal activated()
 signal toggled(bool value)
 signal picked(int index)
 signal edited(string value)
 signal committed(real value)
 Layout.fillWidth:true
 implicitHeight:Math.max(description ? 56:40,labels.implicitHeight+14)
 activeFocusOnTab:available && kind==='navigate'
 Keys.onReturnPressed:if(available && kind==='navigate')activated()
 Keys.onSpacePressed:if(available && kind==='navigate')activated()
 Rectangle{
  anchors.fill:parent;radius:7;color:'transparent'
  border.width:root.activeFocus ? 2:0;border.color:Theme.accent
 }
 opacity:available ? 1:0.5
 Rectangle{anchors{left:parent.left;right:parent.right;bottom:parent.bottom}height:root.groupSeparator ? 1:0;color:Theme.isLight ? '#10000000':'#18ffffff'}
 RowLayout{
  anchors.fill:parent;anchors.leftMargin:10;anchors.rightMargin:10;spacing:14
  SettingsSidebarIcon{
   visible:!!root.routeIcon
   Layout.preferredWidth:22;Layout.preferredHeight:22
   source:visible ? Quickshell.shellDir+'/assets/icons/settings/'+root.routeIcon : ''
  }
  Image{visible:root.iconIndex>=0;Layout.preferredWidth:22;Layout.preferredHeight:22;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(root.iconIndex===0 ? (Theme.isLight ? 'light-stageWidget.png':'stageWidget.png'):root.iconIndex===1 ? 'widgets.png':root.iconIndex===2 ? 'auto-lock.png':'backups.png');sourceSize:Qt.size(128,128);sourceClipRect:root.iconIndex===0 ? Qt.rect(38,35,56,54):Qt.rect(0,0,128,128);fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}

  ColumnLayout{
   id:labels;Layout.fillWidth:true;spacing:4
   Text{Layout.fillWidth:true;text:root.label;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;wrapMode:Text.WordWrap}
   Text{Layout.fillWidth:true;text:root.description;visible:!!text;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:11;wrapMode:Text.WordWrap}
  }
  TahoeButton{
   visible:root.secondaryButtonText.length>0
   enabled:root.available
   text:root.secondaryButtonText
   onClicked:root.secondaryActivated()
  }
  Loader{
   Layout.preferredWidth:root.kind==='switch' ? 38:root.kind==='slider' ? 190:root.kind==='choice' ? (item ? Math.min(300,item.implicitWidth):76):root.kind==='field' ? 190:item ? Math.min(300,item.implicitWidth):0
   Layout.preferredHeight:item ? item.implicitHeight:30
   enabled:root.available
   sourceComponent:root.kind==='switch' ? toggle:root.kind==='choice' ? choice:root.kind==='slider' ? slider:root.kind==='field' ? field:root.kind==='button' ? button:info
  }
  TahoeButton{visible:root.resetVisible;enabled:root.resetEnabled;text:I18n.tr('Reset');Accessible.name:I18n.tr('Reset')+' '+root.label;onClicked:root.resetRequested()}
 }
 MouseArea{anchors.fill:parent;enabled:root.available && root.kind==='navigate';hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:root.activated()}
 Component{id:info;RowLayout{spacing:9;implicitHeight:30
  Text{Layout.maximumWidth:260;text:root.value;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12;elide:Text.ElideMiddle;horizontalAlignment:Text.AlignRight}
  ControlsImpl.IconImage{visible:root.kind==='navigate';source:Quickshell.shellDir+'/assets/icons/settings-png/history-chevron.png';mirror:true;Layout.preferredWidth:12;Layout.preferredHeight:12;fillMode:Image.PreserveAspectFit;mipmap:true;color:Theme.textSecondary}
 }}
 Component{id:button;TahoeButton{text:root.buttonText;onClicked:root.activated()}}
 Component{id:field;TahoeField{maximumLength:root.maximumLength;text:root.value;selectByMouse:true;onEditingFinished:if(text!==root.value)root.edited(text)}}
 Component{id:choice;TahoeCombo{model:root.choices;currentIndex:root.selection;onActivated:index=>root.picked(index)}}
 Component{id:toggle;Switch{
  id:control
  Accessible.name:I18n.tr(root.label)
  hoverEnabled:true
  focusPolicy:Qt.StrongFocus
  implicitWidth:38;implicitHeight:23;padding:0;checked:root.checked
  onToggled:root.toggled(checked)
  indicator:Rectangle{implicitWidth:38;implicitHeight:23;radius:12;border.width:control.visualFocus ? 2:control.hovered ? 1:0;border.color:Theme.textPrimary;opacity:control.down ? .78:1;color:control.checked ? Theme.accent:Theme.isLight ? '#b9bbc2':'#62636a';Rectangle{x:control.checked ? 17:2;y:2;width:19;height:19;radius:10;color:'white';Behavior on x{NumberAnimation{duration:ShellMotion.fade(.35)}}}}
 }}
 Component{id:slider;Item{
  implicitHeight:32
  RowLayout{anchors.fill:parent;spacing:10
   Text{visible:!!root.value;Layout.preferredWidth:visible ? 34:0;text:root.value;color:Theme.textSecondary;font.pixelSize:11;horizontalAlignment:Text.AlignRight;elide:Text.ElideRight}
   TahoeSlider{
    id:control;Layout.fillWidth:true;fillColor:Theme.accent;from:root.minimum;to:root.maximum;stepSize:root.step;value:root.number
    onPressedChanged:if(!pressed)root.committed(value)
    Keys.onReleased:event=>{if([Qt.Key_Left,Qt.Key_Right,Qt.Key_Home,Qt.Key_End].includes(event.key))root.committed(value)}
   }
  }
 }}
}
