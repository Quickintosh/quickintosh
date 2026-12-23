import QtQuick
import Quickshell
import QtQuick.Layouts
import qs.services
import qs.components
Item {
 id:preview
 property string wallpaper:''
 readonly property string wallpaperFile:wallpaper.startsWith('file://') ? decodeURIComponent(wallpaper.slice(7)):wallpaper
 readonly property bool video:WallpaperSettings.isVideo(wallpaperFile)
 readonly property string poster:video ? (WallpaperLibrary.thumbnails[wallpaperFile] || ''):wallpaper
 onWallpaperFileChanged:if(WallpaperSettings.isVideo(wallpaperFile))WallpaperLibrary.request(wallpaperFile)
 Component.onCompleted:if(video)WallpaperLibrary.request(wallpaperFile)
 property bool largeClock:true
 property bool notifications:true
 property bool mediaPlayer:true
 property int clockStyle:0
 property real clockWeight:1
 Layout.fillWidth:true
 implicitHeight:width*790/1608+24
 CFClippingRect {
  id:frame;anchors.centerIn:parent;width:parent.width-24;height:width*790/1608;radius:width*34/1608
  Image{anchors.fill:parent;source:preview.poster;fillMode:Image.PreserveAspectCrop;sourceSize.width:1608;smooth:true;asynchronous:true}
  Rectangle{anchors.fill:parent;color:'#18000000'}
  Item{
   width:1608;height:790;scale:frame.width/1608;transformOrigin:Item.TopLeft
   Text{x:0;y:50;width:1608;horizontalAlignment:Text.AlignHCenter;text:I18n.tr('Monday, September 21');font.family:'SF Pro Text';font.pixelSize:40;color:'#f2ffffff'}
   Text{x:0;y:110;width:1608;horizontalAlignment:Text.AlignHCenter;text:I18n.tr('9:41');font.family:LockClockStyle.styleAt(preview.clockStyle).family;font.italic:LockClockStyle.styleAt(preview.clockStyle).italic;font.letterSpacing:LockClockStyle.styleAt(preview.clockStyle).spacing;font.weight:LockClockStyle.weightFor(preview.clockWeight,LockClockStyle.styleAt(preview.clockStyle).family);font.pixelSize:preview.largeClock ? 200:120;color:'#f2ffffff'}
   Rectangle{
    visible:preview.notifications;x:446;y:469;width:716;height:110;radius:42
    gradient:Gradient{GradientStop{position:0;color:'#80627376'}GradientStop{position:1;color:'#90303e42'}}
    border.width:2;border.color:'#607b8b8e'
    Rectangle{x:26;y:16;width:84;height:78;radius:24;color:'#306f858b';Image{anchors.centerIn:parent;width:40;height:44;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(65,230,235,270);fillMode:Image.PreserveAspectFit;smooth:true}}
    Text{x:140;anchors.verticalCenter:parent.verticalCenter;text:I18n.tr('Notification');font.family:'SF Pro Text';font.pixelSize:28;font.weight:Font.DemiBold;color:'#f4f4f4'}
    Image{x:651;y:35;width:24;height:34;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(485,250,125,220);smooth:true}
   }
   Rectangle{
    visible:preview.mediaPlayer;x:446;y:595;width:716;height:144;radius:42
    gradient:Gradient{GradientStop{position:0;color:'#a05b7277'}GradientStop{position:1;color:'#a0223034'}}
    border.width:2;border.color:'#70859599'
    CFClippingRect{x:26;y:22;width:100;height:100;radius:20;Image{anchors.fill:parent;source:preview.poster;fillMode:Image.PreserveAspectCrop;smooth:true}}
    Text{x:152;y:25;text:I18n.tr('Mini player');font.family:'SF Pro Text';font.pixelSize:28;font.weight:Font.DemiBold;color:'#f4f4f4'}
    Text{x:152;y:64;text:I18n.tr('Artist — Song');font.family:'SF Pro Text';font.pixelSize:22;color:'#b8c5c8'}
    Image{x:490;y:53;width:34;height:26;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(770,280,250,165);fillMode:Image.PreserveAspectFit;smooth:true}
    Rectangle{x:550;y:29;width:70;height:70;radius:35;color:'#406f858b';Image{anchors.centerIn:parent;width:25;height:30;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(1180,260,175,200);fillMode:Image.PreserveAspectFit;smooth:true}}
    Image{x:648;y:53;width:34;height:26;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(1505,280,250,175);fillMode:Image.PreserveAspectFit;smooth:true}
    Rectangle{x:152;y:114;width:316;height:7;radius:4;color:'#304c585d';Rectangle{width:190;height:7;radius:4;color:'#eef3f4'}}
    Rectangle{x:490;y:114;width:194;height:7;radius:4;color:'#304c585d'}
   }
  }
 }
}
