import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
Item {
 id:root;objectName:'shelf-breather'
 readonly property var prefs:ShelfState.utilityPreferences
 readonly property var report:ShelfState.breakState
 property bool configuring:false
 property bool compact:false
 readonly property bool paused:report.pausedUntil*1000>Date.now()
 readonly property var kinds:[{key:'eyes',title:I18n.tr('Eyes'),icon:'eye',color:'#64d2ff',minutes:20,goal:6},{key:'stretch',title:I18n.tr('Stretch'),icon:'coffee',color:'#bf5af2',minutes:60,goal:3},{key:'water',title:I18n.tr('Water'),icon:'droplet',color:'#0a84ff',minutes:90,goal:6}]
 readonly property string nextKey:report.pending || kinds.slice().sort((a,b)=>(report.remaining?.[a.key] || 0)-(report.remaining?.[b.key] || 0))[0].key
 readonly property var nextKind:kinds.find(k=>k.key===nextKey)
 readonly property int completed:kinds.reduce((n,k)=>n+(report.counts?.[k.key] || 0),0)
 readonly property int dailyGoal:kinds.reduce((n,k)=>n+(report.goals?.[k.key] || k.goal),0)
 function setPreference(key,value){const values={};values[key]=value;ShelfState.send({action:'utilityPreferences',values:values})}
 Component.onCompleted:ShelfState.updateBreaks()
 Loader {anchors.fill:parent;sourceComponent:root.compact ? compactView:fullView}
 Component {id:fullView
 ColumnLayout {
  anchors.fill:parent;spacing:16
  RowLayout {Layout.fillWidth:true;spacing:10
   ShelfIcon {size:20;icon:'coffee';color:'#64d2ff'}
   Text {Layout.fillWidth:true;text:I18n.tr('Breather');color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:18;font.weight:Font.DemiBold}
   Rectangle {implicitWidth:streak.implicitWidth+24;implicitHeight:30;radius:15;color:'#26ff9f0a'
    Text {id:streak;anchors.centerIn:parent;text:I18n.tr('%1-day streak').arg(root.report.streak || 0);color:'#ff9f0a';font.family:ShelfStyle.textFamily;font.pixelSize:13;font.weight:Font.DemiBold}
   }
   Item {Layout.fillWidth:true}
   ShelfButton {objectName:'break-toggle';icon:root.paused ? 'play':'pause';accessibleLabel:root.paused ? I18n.tr('Resume'):I18n.tr('Pause for an hour');enabled:root.prefs.breaksEnabled===true;flat:true;onClicked:ShelfState.updateBreaks(root.paused ? 'resume':'pause')}
   ShelfButton {objectName:'break-settings';icon:root.configuring ? 'close':'sliders';accessibleLabel:I18n.tr('Break settings');flat:true;onClicked:root.configuring=!root.configuring}
  }
  ColumnLayout {Layout.fillWidth:true;Layout.fillHeight:true;visible:!root.configuring;spacing:10
   RowLayout {Layout.fillWidth:true;Layout.fillHeight:true;spacing:20
    BreatherRings {Layout.preferredWidth:root.report.pending ? 96:128;Layout.preferredHeight:root.report.pending ? 96:128;kinds:root.kinds;counts:root.report.counts || ({});goals:root.report.goals || ({});completed:root.completed}
    ColumnLayout {Layout.fillWidth:true;spacing:7
     Text {text:root.report.pending ? I18n.tr('A moment for yourself'):I18n.tr('Next break');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:13;font.weight:Font.Medium}
     Text {Layout.fillWidth:true;text:root.prefs.breaksEnabled!==true ? I18n.tr('Reminders are off'):root.paused ? I18n.tr('Paused for an hour'):root.report.blocked ? I18n.tr('Waiting for quiet time'):root.report.pending ? root.nextKind.title:I18n.tr('%1 in %2 min').arg(root.nextKind.title).arg(Math.ceil((root.report.remaining?.[root.nextKey] || 0)/60));wrapMode:Text.Wrap;color:root.nextKind.color;font.family:ShelfStyle.displayFamily;font.pixelSize:20;font.weight:Font.DemiBold}
     Text {Layout.fillWidth:true;text:root.nextKey==='eyes' ? I18n.tr('20–20–20 reset'):root.nextKey==='stretch' ? I18n.tr('Stand up and move gently.'):I18n.tr('Take a sip of water.');wrapMode:Text.Wrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12}
    }
    ColumnLayout {Layout.preferredWidth:140;spacing:10
     ShelfButton {objectName:'break-start';Layout.fillWidth:true;implicitHeight:38;text:root.prefs.breaksEnabled!==true ? I18n.tr('Turn on'):I18n.tr('Break now');enabled:root.prefs.breaksEnabled!==true || !root.report.blocked && !root.report.pending;onClicked:root.prefs.breaksEnabled!==true ? root.setPreference('breaksEnabled',true):ShelfState.updateBreaks('start',root.nextKey)}
     Text {Layout.fillWidth:true;text:I18n.tr('%1 of %2 today').arg(root.completed).arg(root.dailyGoal);horizontalAlignment:Text.AlignHCenter;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12}
    }
   }
   Rectangle {Layout.fillWidth:true;implicitHeight:46;radius:16;color:'#16ffffff'
    RowLayout {anchors.fill:parent;anchors.margins:12;spacing:16
     Row {spacing:6
      Repeater {model:root.report.week || []
       delegate:Column {required property var modelData;spacing:3
        Rectangle {anchors.horizontalCenter:parent.horizontalCenter;width:4;height:12;radius:2;color:modelData.day===root.report.day ? '#64d2ff':'#45ffffff'
         Rectangle {anchors.bottom:parent.bottom;width:parent.width;height:Math.max(0,parent.height*modelData.progress);radius:2;color:'#64d2ff'}
        }
        Text {text:I18n.date(new Date(modelData.day+'T12:00:00'),'ddd').slice(0,1);color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:8}
       }
      }
     }
     Item {Layout.fillWidth:true}
     Repeater {model:root.kinds
      delegate:Text {required property var modelData;text:(root.report.counts?.[modelData.key] || 0)+'/'+(root.report.goals?.[modelData.key] || modelData.goal)+' '+modelData.title;color:modelData.color;font.family:ShelfStyle.textFamily;font.pixelSize:12;font.weight:Font.Medium}
     }
    }
   }
   RowLayout {Layout.fillWidth:true;visible:!!root.report.pending
    Text {Layout.fillWidth:true;text:root.report.pending==='eyes' && root.report.eyeSeconds>0 ? I18n.tr('Look away · %1 s').arg(root.report.eyeSeconds):I18n.tr('Ready for a small break?');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:13}
    ShelfButton {text:I18n.tr('In five minutes');onClicked:ShelfState.updateBreaks('later')}
    ShelfButton {objectName:'break-done';text:I18n.tr('Done');enabled:root.report.pending!=='eyes' || root.report.eyeSeconds===0;onClicked:ShelfState.updateBreaks('done',root.report.pending)}
   }
   Text {Layout.fillWidth:true;visible:Object.keys(root.report.lastWeek || {}).length>0;text:I18n.tr('Last week: %1 eye rests · %2 stretches · %3 water breaks').arg(root.report.lastWeek?.eyes || 0).arg(root.report.lastWeek?.stretch || 0).arg(root.report.lastWeek?.water || 0);color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
  }
  ColumnLayout {Layout.fillWidth:true;Layout.fillHeight:true;visible:root.configuring;spacing:12
   RowLayout {Layout.fillWidth:true
    Text {Layout.fillWidth:true;text:I18n.tr('Gentle reminders');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:14}
    ShelfButton {text:root.prefs.breaksEnabled===true ? I18n.tr('On'):I18n.tr('Off');selected:root.prefs.breaksEnabled===true;onClicked:root.setPreference('breaksEnabled',root.prefs.breaksEnabled!==true)}
   }
   Repeater {model:root.kinds
    delegate:RowLayout {id:setting;required property var modelData;Layout.fillWidth:true;spacing:12
     ShelfIcon {size:20;icon:setting.modelData.icon;color:setting.modelData.color}
     Text {Layout.fillWidth:true;text:setting.modelData.title;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:13}
     ShelfChoice {Layout.preferredWidth:148;readonly property var minutes:[240,180,120,90,60,45,30,20,15,10,5];model:minutes.map(n=>I18n.tr('Every %1 min').arg(n));currentIndex:Math.max(0,minutes.indexOf(root.prefs[setting.modelData.key+'Minutes'] || setting.modelData.minutes));onActivated:root.setPreference(setting.modelData.key+'Minutes',minutes[currentIndex])}
     ShelfChoice {Layout.preferredWidth:148;readonly property var goals:Array.from({length:20},(_,i)=>20-i);model:goals.map(n=>I18n.tr('Goal: %1 / day').arg(n));currentIndex:Math.max(0,goals.indexOf(root.report.goals?.[setting.modelData.key] || setting.modelData.goal));onActivated:root.setPreference(setting.modelData.key+'Goal',goals[currentIndex])}
    }
   }
   Text {Layout.fillWidth:true;text:I18n.tr('Reminders wait during calls and screen lock, then resume two minutes after capture ends. Time away counts for eyes and stretching, never water.');wrapMode:Text.Wrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12}
   Item {Layout.fillHeight:true}
  }
 } }
 Component {id:compactView
  ColumnLayout {
   id:compactLayout;objectName:'break-compact';anchors.fill:parent;spacing:8
   readonly property real ringSize:Math.max(44,Math.min(root.width<200 ? 58:78,root.height-68))
   RowLayout {Layout.fillWidth:true;Layout.preferredHeight:24;spacing:6
    Text {Layout.fillWidth:true;Layout.minimumWidth:0;text:root.width<200 ? I18n.tr('Breaks'):I18n.tr('Breather');elide:Text.ElideRight;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:14;font.weight:Font.DemiBold}
    ShelfButton {objectName:'break-compact-pause';implicitWidth:24;implicitHeight:24;iconSize:14;flat:true;icon:root.paused ? 'play':'pause';enabled:root.prefs.breaksEnabled===true;accessibleLabel:root.paused ? I18n.tr('Resume reminders'):I18n.tr('Pause reminders for an hour');onClicked:ShelfState.updateBreaks(root.paused ? 'resume':'pause')}
    ShelfButton {objectName:'break-compact-details';implicitWidth:24;implicitHeight:24;iconSize:14;flat:true;icon:'external';accessibleLabel:I18n.tr('Open break details');onClicked:ShelfState.openDetail('breather')}
   }
   RowLayout {Layout.fillWidth:true;Layout.fillHeight:true;spacing:10
    BreatherRings {Layout.preferredWidth:compactLayout.ringSize;Layout.preferredHeight:compactLayout.ringSize;kinds:root.kinds;counts:root.report.counts || ({});goals:root.report.goals || ({});completed:root.completed}
    ColumnLayout {Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
     Text {Layout.fillWidth:true;text:root.prefs.breaksEnabled!==true ? I18n.tr('Off'):root.paused ? I18n.tr('Paused'):root.report.blocked ? I18n.tr('Waiting'):root.nextKind.title;wrapMode:Text.Wrap;color:root.nextKind.color;font.family:ShelfStyle.textFamily;font.pixelSize:13;font.weight:Font.DemiBold}
     Text {Layout.fillWidth:true;text:root.prefs.breaksEnabled!==true ? I18n.tr('Daily breaks'):root.report.pending==='eyes' && root.report.eyeSeconds>0 ? I18n.tr('%1 s').arg(root.report.eyeSeconds):root.report.pending ? I18n.tr('Ready'):root.paused || root.report.blocked ? I18n.tr('Reminders paused'):I18n.tr('%1 min').arg(Math.ceil((root.report.remaining?.[root.nextKey] || 0)/60));wrapMode:Text.Wrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
     Text {Layout.fillWidth:true;visible:root.width>=220;text:I18n.tr('%1-day streak').arg(root.report.streak || 0);elide:Text.ElideRight;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
    }
   }
   RowLayout {Layout.fillWidth:true;Layout.preferredHeight:28;spacing:8
    ShelfButton {objectName:'break-compact-action';Layout.preferredWidth:root.width<200 ? 74:104;implicitHeight:28
     text:root.prefs.breaksEnabled!==true ? I18n.tr('Turn on'):root.paused ? I18n.tr('Resume'):root.report.blocked ? I18n.tr('Open'):root.report.pending==='eyes' && root.report.eyeSeconds>0 ? I18n.tr('%1 s').arg(root.report.eyeSeconds):root.report.pending ? I18n.tr('Done'):root.width<200 ? I18n.tr('Break'):I18n.tr('Break now')
     accessibleLabel:root.report.pending ? I18n.tr('Complete %1 break').arg(root.nextKind.title):text
     enabled:root.report.pending!=='eyes' || root.report.eyeSeconds===0
     onClicked:{if(root.prefs.breaksEnabled!==true)root.setPreference('breaksEnabled',true);else if(root.paused)ShelfState.updateBreaks('resume');else if(root.report.blocked)ShelfState.openDetail('breather');else ShelfState.updateBreaks(root.report.pending ? 'done':'start',root.nextKey)}
    }
    Text {Layout.fillWidth:true;Layout.minimumWidth:0;text:root.width<220 ? root.completed+'/'+root.dailyGoal:I18n.tr('%1 of %2 today').arg(root.completed).arg(root.dailyGoal);elide:Text.ElideRight;horizontalAlignment:Text.AlignRight;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11;Accessible.name:I18n.tr('%1 of %2 breaks today').arg(root.completed).arg(root.dailyGoal)}
   }
  }
 }
}
