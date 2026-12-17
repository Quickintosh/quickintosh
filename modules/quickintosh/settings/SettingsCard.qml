import QtQuick
import QtQuick.Layouts
import qs.services
ColumnLayout{
 id:root
 property string title:''
 property string footer:''
 property bool illustrated:false
 property bool compactPreview:false
 default property alias rows:column.data
 function separators(){return column.children.filter(i=>i.visible && i.height>=40 && i.toString().indexOf('QQuickRepeater')<0)}

 Layout.fillWidth:true;spacing:7
 Text{Layout.fillWidth:true;Layout.leftMargin:4;text:root.title;visible:!!text;font.family:'SF Pro Text';font.pixelSize:root.illustrated ? 13:12;font.weight:Font.DemiBold;color:root.illustrated ? Theme.textPrimary:Theme.textSecondary}
 Rectangle{
  Layout.fillWidth:true;implicitHeight:column.implicitHeight+(root.compactPreview ? 0:12);radius:12
  color:Theme.isLight ? '#f3f3f6':'#252529';border.width:SettingsPreferences.accessibility.increaseContrast ? 2:1;border.color:SettingsPreferences.accessibility.increaseContrast ? Theme.textSecondary:Theme.isLight ? '#15000000':'#20ffffff'
  Repeater{
   model:root.separators().slice(0,-1).filter(item=>!item.suppressSeparatorAfter)
   delegate:Rectangle{
    required property var modelData
    x:root.illustrated ? 54:16;y:column.y+modelData.y+modelData.height+Math.floor(column.spacing/2);width:parent.width-x-16;height:1
    color:Theme.isLight ? '#10000000':'#18ffffff'
   }
  }
  ColumnLayout{id:column;anchors{left:parent.left;right:parent.right;top:parent.top;topMargin:root.compactPreview ? 0:6;leftMargin:root.compactPreview ? 0:16;rightMargin:root.compactPreview ? 0:16}spacing:root.illustrated ? 6:8}
 }
}
