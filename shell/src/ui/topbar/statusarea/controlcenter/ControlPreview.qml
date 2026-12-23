import QtQuick
import QtQuick.Window
import qs.components
import qs.components.glass
import qs.services
Item {
 id:root
 property var info:null
 readonly property color foreground:"#ffffff"
 readonly property int unit:ControlCatalog.box
 readonly property int gap:ControlCatalog.boxMargin
 readonly property var glyphs:({mirrorWidget:'mirror',stageManagerWidget:'stageManager',workspacesWidget:'grid',wifiWidget:'wifi',btWidget:'bluetooth',adWidget:'wifi_tethering',focusWidget:'moon',stageWidget:'capture',shareWidget:'capture',displayWidget:'sun',volumeWidget:'volume',darkWidget:'contrast',calcWidget:'calculator',controllersWidget:'game',gameModeWidget:'game',timerWidget:'timer',alarmWidget:'alarm',stopwatchWidget:'stopwatch',keepAwakeWidget:'coffee',nightShiftWidget:'nightshift',hotspotWidget:'hotspot',musicWidget:'music',extra_clipboard:'clipboard',extra_notifications:'bell',extra_microphone:'microphone',extra_ocr:'document',extra_color:'eyedropper',extra_wallpaper:'image',extra_settings:'settings',extra_quicknote:'edit'})
 readonly property string glyph:glyphs[info?.id] || 'settings'
 readonly property bool slider:info?.w===4
 readonly property bool media:info?.w===2 && info?.h===2
 readonly property bool wide:info?.w===2 && info?.h===1
 width:info ? info.w*unit+(info.w-1)*gap:unit
 height:info ? info.h*unit+(info.h-1)*gap:unit
 objectName:'control-preview-'+(info?.id || 'empty')
 GalleryMaterial{objectName:'control-preview-glass';anchors.fill:parent;radius:root.media ? 22:height/2;fallback:Theme.isLight ? '#ffffff':'#28282b';tintAlpha:.06}
 Rectangle{anchors.fill:parent;radius:root.width===root.height && !root.media ? height/2:root.media ? 22:height/2;color:'transparent';antialiasing:true;border.width:1;border.color:Theme.isLight ? '#1c000000':'#18ffffff'}
 GalleryPngIcon{foreground:root.foreground;visible:!root.slider && !root.media && !root.wide;anchors.centerIn:parent;size:27;iconName:root.glyph}
 Row{
  visible:root.wide;anchors.left:parent.left;anchors.leftMargin:12;anchors.verticalCenter:parent.verticalCenter;spacing:8
  Rectangle{width:36;height:36;radius:18;antialiasing:true;color:Theme.isLight ? '#10000000':'#16ffffff';GalleryPngIcon{foreground:root.foreground;anchors.centerIn:parent;size:26;iconName:root.glyph}}
  Column{width:Math.max(0,root.width-68);anchors.verticalCenter:parent.verticalCenter;spacing:2
   Text {
    width: parent.width
    text: root.info?.title || ''
    color: Theme.textPrimary
    font.family: 'SF Pro Text'
    font.pixelSize: 12
    font.weight: Font.DemiBold
    minimumPixelSize: 10
    maximumLineCount: root.info?.subtitle ? 1 : 2
    wrapMode: Text.WordWrap
    fontSizeMode: Text.HorizontalFit
    elide: Text.ElideRight
   }
   Text{width:parent.width;visible:!!text;text:root.info?.subtitle || '';color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:11;elide:Text.ElideRight}
  }
 }
 Item{visible:root.slider;anchors.fill:parent
  GalleryPngIcon{foreground:root.foreground;anchors.left:parent.left;anchors.leftMargin:12;anchors.verticalCenter:parent.verticalCenter;size:23;iconName:root.info?.id==='volumeWidget' ? 'volume-low':'sun'}
  Rectangle{anchors.left:parent.left;anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;anchors.leftMargin:42;anchors.rightMargin:42;height:5;radius:2.5;antialiasing:true;color:Theme.isLight ? '#25000000':'#40ffffff';Rectangle{width:parent.width*.6;height:parent.height;radius:height/2;antialiasing:true;color:'#f5f5f7'}}
  GalleryPngIcon{foreground:root.foreground;anchors.right:parent.right;anchors.rightMargin:12;anchors.verticalCenter:parent.verticalCenter;size:23;iconName:root.info?.id==='volumeWidget' ? 'volume':'sun'}
 }
 Item{visible:root.media;anchors.fill:parent
  Rectangle{x:12;y:12;width:44;height:44;radius:10;antialiasing:true;color:Theme.isLight ? '#10000000':'#16ffffff';GalleryPngIcon{foreground:root.foreground;anchors.centerIn:parent;size:29;iconName:'music'}}
  Text{x:12;y:65;width:parent.width-24;text:root.info?.subtitle || '';color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:11;wrapMode:Text.WordWrap;maximumLineCount:2;elide:Text.ElideRight}
  GalleryPngIcon{foreground:root.foreground;anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:13;size:24;iconName:'play'}
 }
}
