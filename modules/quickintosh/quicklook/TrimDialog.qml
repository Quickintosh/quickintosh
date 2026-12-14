import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

Popup {
 id:root
 objectName:'quicklook-trim-dialog'
 property string fileName:''
 property string mediaKind:'video'
 property real durationMs:0
 readonly property real startMs:range.first.value
 readonly property real endMs:range.second.value
 readonly property color ink:Theme.isLight ? '#202127':'#f6f7fb'
 readonly property color secondary:Theme.isLight ? '#626570':'#b9bbc5'
 signal previewRequested(real position)
 signal trimAccepted(real start,real end)
 width:Math.min(520,parent ? parent.width-32:520)
 height:implicitHeight
 x:parent ? (parent.width-width)/2:0
 y:parent ? Math.max(12,(parent.height-height)/2):0
 padding:24
 modal:true
 focus:true
 closePolicy:Popup.CloseOnEscape
 onOpened:{range.first.value=0;range.second.value=Math.max(0,durationMs);range.forceActiveFocus()}
 function timestamp(ms){
  const tenths=Math.max(0,Math.round(ms/100)),seconds=Math.floor(tenths/10)
  return (seconds>=3600 ? Math.floor(seconds/3600)+':':'')+String(Math.floor(seconds/60)%60).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0')+'.'+tenths%10
 }
 function save(){if(saveButton.enabled){root.trimAccepted(startMs,endMs);root.close()}}
 background:Rectangle{radius:20;color:Theme.isLight ? '#fafafa':'#24252e';border.width:1;border.color:Theme.isLight ? '#16000000':'#22ffffff'}
 contentItem:ColumnLayout {
  spacing:18
  ColumnLayout {
   Layout.fillWidth:true;spacing:5
   Text{Layout.fillWidth:true;text:I18n.tr(root.mediaKind==='audio' ? 'Trim Audio':'Trim Video');font.family:'SF Pro Display';font.pixelSize:20;font.weight:Font.DemiBold;color:root.ink}
   Text{objectName:'trim-file-name';Layout.fillWidth:true;Layout.minimumWidth:0;text:root.fileName;textFormat:Text.PlainText;elide:Text.ElideMiddle;font.family:'SF Pro Text';font.pixelSize:12;color:root.secondary
    HoverHandler{id:fileHover}
    ToolTip.visible:fileHover.hovered && truncated;ToolTip.text:root.fileName
   }
  }
  ColumnLayout {
   Layout.fillWidth:true;spacing:8
   RangeSlider {
    id:range;objectName:'trim-range';Layout.fillWidth:true;implicitHeight:38
    leftPadding:7;rightPadding:7;from:0;to:Math.max(1,root.durationMs);stepSize:100;enabled:root.durationMs>0
    first.onMoved:root.previewRequested(first.value)
    second.onMoved:root.previewRequested(second.value)
    first.handle:Rectangle{objectName:'trim-start-handle';x:range.leftPadding+range.first.visualPosition*(range.availableWidth-width);y:(range.height-height)/2;width:14;height:28;radius:5;color:range.first.pressed ? '#d6e8ff':'#ffffff';border.width:range.activeFocus ? 2:1;border.color:range.activeFocus ? '#409cff':'#40000000'}
    second.handle:Rectangle{objectName:'trim-end-handle';x:range.leftPadding+range.second.visualPosition*(range.availableWidth-width);y:(range.height-height)/2;width:14;height:28;radius:5;color:range.second.pressed ? '#d6e8ff':'#ffffff';border.width:range.activeFocus ? 2:1;border.color:range.activeFocus ? '#409cff':'#40000000'}
    background:Rectangle{
     x:range.leftPadding;y:(range.height-height)/2;width:range.availableWidth;height:6;radius:3;color:Theme.isLight ? '#20000000':'#30ffffff'
     Rectangle{x:range.first.visualPosition*parent.width;width:Math.max(0,(range.second.visualPosition-range.first.visualPosition)*parent.width);height:parent.height;radius:3;color:'#409cff'}
    }
    Accessible.name:I18n.tr('Trim selection')
   }
   RowLayout {
    Layout.fillWidth:true;spacing:16;uniformCellSizes:true
    TimeReadout{caption:I18n.tr('Trim start');value:root.timestamp(root.startMs);Layout.fillWidth:true}
    TimeReadout{caption:I18n.tr('Trim end');value:root.timestamp(root.endMs);Layout.fillWidth:true}
    TimeReadout{caption:I18n.tr('Duration');value:root.timestamp(root.endMs-root.startMs);Layout.fillWidth:true}
   }
  }
  Text{Layout.fillWidth:true;text:I18n.tr('The selection will be saved as a new file.');wrapMode:Text.WordWrap;font.family:'SF Pro Text';font.pixelSize:12;color:root.secondary}
  RowLayout {
   Layout.fillWidth:true;spacing:10
   Item{Layout.fillWidth:true}
   DialogButton{objectName:'trim-cancel';text:I18n.tr('Cancel');onClicked:root.close()}
   DialogButton{id:saveButton;objectName:'trim-save-copy';text:I18n.tr('Save Copy');primary:true;enabled:root.durationMs>0 && root.endMs>root.startMs;onClicked:root.save()}
  }
 }
 component TimeReadout:ColumnLayout {
  property string caption:''
  property string value:''
  spacing:4
  Text{text:caption;color:root.secondary;font.family:'SF Pro Text';font.pixelSize:11}
  Text{text:value;color:root.ink;font.family:'SF Mono';font.pixelSize:13}
 }
 component DialogButton:Button {
  id:button;hoverEnabled:true
  property bool primary:false
  implicitWidth:Math.max(90,contentItem.implicitWidth+32)
  implicitHeight:36
  leftPadding:16;rightPadding:16
  opacity:enabled ? 1:.45
  contentItem:Text{text:button.text;color:button.primary ? '#ffffff':root.ink;font.family:'SF Pro Text';font.pixelSize:13;font.weight:Font.DemiBold;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}
  background:Rectangle{radius:9;color:button.primary ? (button.down ? '#0060cc':button.hovered ? '#268bff':'#087af0'):(button.down ? (Theme.isLight ? '#28000000':'#35ffffff'):button.hovered ? (Theme.isLight ? '#19000000':'#25ffffff'):Theme.isLight ? '#0d000000':'#12ffffff');border.width:button.activeFocus ? 2:1;border.color:button.activeFocus ? '#80bfff':button.primary ? '#248cff':Theme.isLight ? '#16000000':'#18ffffff'}
 }
}
