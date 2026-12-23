import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
import qs.rosa.services
Item {
 id:root
 property var hub:null
 signal openPage(int page)
 readonly property var activities:{
  const rows=[]
  if(MprisState.hasPlayer)rows.push({title:MprisState.trackTitle || I18n.tr('Media'),subtitle:MprisState.trackArtist,icon:'notch/music.svg',page:3})
  if(hub && hub.kind==='voice')rows.push({title:I18n.tr('Call in progress'),subtitle:hub.label || '',icon:'notch/phone.svg',page:-1})
  if(hub && hub.downloadPhase)rows.push({title:I18n.tr('Downloads'),subtitle:hub.downloadName || '',icon:'notch/download.svg',page:6})
  if(ShelfState.items.length)rows.push({title:I18n.tr('File tray'),subtitle:I18n.plural('%1 file','%1 files',ShelfState.items.length).arg(ShelfState.items.length),icon:'notch/inbox.svg',page:6})
  if(PomodoroState.running)rows.push({title:I18n.tr('Focus session'),subtitle:Math.ceil(PomodoroState.remainingMs/60000)+' min',icon:'notch/clock.svg',page:0})
  for(const activity of ShelfState.activities){const view=ActivityIconPolicy.resolve(activity,'expanded');rows.push({id:activity.id,title:activity.title,subtitle:activity.subtitle,icon:view.icon,color:view.color,page:-1,widget:['stocks','sales','aiStats','breather'].includes(activity.kind) ? activity.kind:'',progress:activity.progress})}
  if(ShelfState.awakeActive)rows.push({title:I18n.tr('Stay Awake'),subtitle:ShelfState.awakeUntil>0 ? Math.ceil((ShelfState.awakeUntil-ShelfState.now)/60000)+' min':I18n.tr('Until stopped'),icon:'notch/coffee.svg',page:12})
  return rows
 }
 function activate(row){if(row.widget)ShelfState.openDetail(row.widget);else if(row.page>=0)root.openPage(row.page)}
 ColumnLayout{anchors.fill:parent;spacing:12
  Text{text:I18n.tr('Live Activities');color:'white';font.family:ShelfStyle.displayFamily;font.pixelSize:18;font.weight:Font.DemiBold}
  ListView{id:list;objectName:'shelf-activities-list';Layout.fillWidth:true;Layout.fillHeight:true;spacing:8;clip:true;model:root.activities
   ScrollBar.vertical:ShelfScrollBar{}
   delegate:Rectangle{required property var modelData;required property int index;objectName:'activity-row-'+index;width:Math.max(0,list.width-16);height:modelData.progress!==undefined && modelData.progress!==null ? 70:60;radius:20;color:ShelfStyle.surface
    RowLayout{anchors.fill:parent;anchors.margins:14
     ShelfButton{objectName:'activity-icon-'+index;accessibleLabel:modelData.title;icon:modelData.icon;foreground:modelData.color || ShelfStyle.primary;onClicked:root.activate(modelData)}
     ColumnLayout{Layout.fillWidth:true;spacing:3
      Text{Layout.fillWidth:true;elide:Text.ElideRight;textFormat:Text.PlainText;text:modelData.title;color:'white';font.family:ShelfStyle.textFamily;font.pixelSize:13;font.weight:Font.DemiBold}
      Text{Layout.fillWidth:true;elide:Text.ElideRight;textFormat:Text.PlainText;text:modelData.subtitle || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
      Rectangle{visible:modelData.progress!==undefined && modelData.progress!==null;Layout.fillWidth:true;implicitHeight:3;radius:1.5;color:'#38383d';Rectangle{width:parent.width*(modelData.progress || 0);height:parent.height;radius:parent.radius;color:'white'}}
     }
     ShelfButton{objectName:'activity-open-'+index;text:I18n.tr('Open');visible:modelData.page>=0 || !!modelData.widget;onClicked:root.activate(modelData)}
    }
   }
   Text{visible:list.count===0;anchors.centerIn:parent;text:I18n.tr('No active activities');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:14}
  }
 }
}
