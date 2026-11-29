import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components
Item {
 id:preview
 property string wallpaper:''
 property bool largeClock:true
 property bool notifications:true
 property bool mediaPlayer:true
 property int clockStyle:0
 property real clockWeight:1
 Layout.fillWidth:true
 implicitHeight:232
 CFClippingRect {
  anchors.centerIn:parent;width:Math.min(parent.width-24,336);height:210;radius:12
  Image{anchors.fill:parent;source:preview.wallpaper;fillMode:Image.PreserveAspectCrop;sourceSize.width:672;asynchronous:true;smooth:true}
  Rectangle{anchors.fill:parent;color:'#18000000'}
  Column{
   anchors.top:parent.top;anchors.topMargin:14;anchors.horizontalCenter:parent.horizontalCenter;spacing:2
   Text{anchors.horizontalCenter:parent.horizontalCenter;text:Qt.formatDate(new Date(),'dddd, d MMMM');font.family:'SF Pro Text';font.pixelSize:11;font.weight:Font.Medium;color:'#e6ffffff'}
   Text{anchors.horizontalCenter:parent.horizontalCenter;text:'9:41';font.family:LockClockStyle.styleAt(preview.clockStyle).family;font.italic:LockClockStyle.styleAt(preview.clockStyle).italic;font.letterSpacing:LockClockStyle.styleAt(preview.clockStyle).spacing;font.weight:LockClockStyle.weightFor(preview.clockWeight);font.pixelSize:preview.largeClock ? 52:30;color:'#f2ffffff'}
  }
  Column{
   anchors.bottom:parent.bottom;anchors.bottomMargin:14;anchors.horizontalCenter:parent.horizontalCenter;spacing:6
   Rectangle{visible:preview.notifications;width:170;height:26;radius:8;color:'#38ffffff'
    Text{anchors.centerIn:parent;text:I18n.tr('Notification');font.family:'SF Pro Text';font.pixelSize:9;font.weight:Font.Medium;color:'#f2ffffff'}
   }
   Rectangle{visible:preview.mediaPlayer;width:170;height:26;radius:8;color:'#38ffffff'
    Image{anchors.left:parent.left;anchors.leftMargin:5;anchors.verticalCenter:parent.verticalCenter;width:20;height:20;source:preview.wallpaper;fillMode:Image.PreserveAspectCrop;smooth:true}
    Text{anchors.centerIn:parent;text:I18n.tr('Mini player');font.family:'SF Pro Text';font.pixelSize:9;font.weight:Font.Medium;color:'#f2ffffff'}
   }
  }
 }
}
