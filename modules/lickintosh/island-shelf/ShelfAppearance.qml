import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.components
import qs.services
import qs.rosa.services
ColumnLayout {
 id:root
 property bool settingsPage:false
 property bool showAdvancedSections:true
 property color ink:settingsPage ? Theme.textPrimary:'white'
 property color muted:settingsPage ? Theme.textSecondary:'#9999a3'
 spacing:16
 Text{text:qsTr('Choose your island');color:root.ink;font.family:ShelfStyle.displayFamily;font.pixelSize:20;font.weight:Font.DemiBold}
 Text{Layout.fillWidth:true;text:qsTr('Choose a floating pill or a notch attached to the top edge. Changes apply immediately.');color:root.muted;font.family:ShelfStyle.textFamily;font.pixelSize:12;wrapMode:Text.WordWrap}
 RowLayout{Layout.fillWidth:true;spacing:12
  Repeater{model:[{key:'island',title:qsTr('Dynamic Island'),subtitle:qsTr('Floating pill')},{key:'notch',title:qsTr('Notch'),subtitle:qsTr('Attached to the top')}]
   delegate:Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:142;radius:18;color:root.settingsPage ? (Theme.isLight ? '#ffffff':'#2b2b2d'):'#17171b';border.width:IslandConfig.s('surfaceMode')===modelData.key ? 2:1;border.color:IslandConfig.s('surfaceMode')===modelData.key ? Theme.accent:'#333339'
    ColumnLayout{anchors.fill:parent;anchors.margins:14;spacing:8
     Rectangle{Layout.fillWidth:true;Layout.preferredHeight:66;radius:10;color:'#26262d';clip:true
      Rectangle{anchors.horizontalCenter:parent.horizontalCenter;y:modelData.key==='notch' ? -12:12;width:modelData.key==='notch' ? 112:106;height:32;radius:modelData.key==='notch' ? 12:16;color:'black'



      }
     }
     Text{text:modelData.title;color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:14;font.weight:Font.DemiBold}
     Text{text:modelData.subtitle;color:root.muted;font.family:ShelfStyle.textFamily;font.pixelSize:11}
    }
    TapHandler{onTapped:IslandConfig.setStyle('surfaceMode',modelData.key)}
    Behavior on border.color{ColorAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:140}}
   }
  }
 }
 RowLayout{Layout.fillWidth:true
  Text{Layout.fillWidth:true;text:qsTr('Other displays');color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:13}
  ShelfChoice{manageHold:!root.settingsPage;Layout.preferredWidth:170;model:[qsTr('Dynamic Island'),qsTr('Notch')];currentIndex:IslandConfig.s('externalSurfaceMode')==='notch' ? 1:0;onActivated:i=>IslandConfig.setStyle('externalSurfaceMode',i ? 'notch':'island')}
 }
 RowLayout{Layout.fillWidth:true
 Text{Layout.fillWidth:true;text:qsTr('Interaction');color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:13}
 ShelfChoice{manageHold:!root.settingsPage;Layout.preferredWidth:200;model:[qsTr('Droppy · hover and click'),qsTr('Classic · click activity'),qsTr('Custom')];currentIndex:['droppy','classic','custom'].indexOf(IslandConfig.s('interactionPreset'));onActivated:i=>IslandConfig.setStyle('interactionPreset',['droppy','classic','custom'][i])}
 }
 Text{text:qsTr('Shelf material');color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:14;font.weight:Font.DemiBold}
 RowLayout{Layout.fillWidth:true;spacing:8
  Repeater{model:[{key:'black',title:qsTr('Black'),icon:'notch/moon.svg'},{key:'glass',title:qsTr('Liquid Glass'),icon:'notch/droplet.svg'},{key:'dynamic',title:qsTr('Fade'),icon:'notch/layers.svg'}]
   delegate:ShelfButton{required property var modelData;Layout.fillWidth:true;text:modelData.title;icon:modelData.icon;selected:IslandConfig.s('shelfMaterial')===modelData.key;onClicked:IslandConfig.setStyle('shelfMaterial',modelData.key)}
  }
 }
 RowLayout{Layout.fillWidth:true
  Text{Layout.fillWidth:true;text:qsTr('Width');color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:13}
  ShelfSlider{manageHold:!root.settingsPage;Layout.preferredWidth:180;from:600;to:1400;stepSize:20;value:IslandConfig.s('shelfWidth');onMoved:IslandConfig.setStyle('shelfWidth',value)}
  Text{Layout.preferredWidth:42;text:IslandConfig.s('shelfWidth')+' px';color:root.muted;font.family:ShelfStyle.textFamily;font.pixelSize:11}
 }
 RowLayout{Layout.fillWidth:true
  Text{Layout.fillWidth:true;text:qsTr('Height');color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:13}
  ShelfSlider{manageHold:!root.settingsPage;Layout.preferredWidth:180;from:200;to:520;stepSize:10;value:IslandConfig.s('shelfHeight');onMoved:IslandConfig.setStyle('shelfHeight',value)}
  Text{Layout.preferredWidth:42;text:IslandConfig.s('shelfHeight')+' px';color:root.muted;font.family:ShelfStyle.textFamily;font.pixelSize:11}
 }
 RowLayout{Layout.fillWidth:true
  Text{Layout.fillWidth:true;text:qsTr('Shake dragged files to open basket');color:root.ink;font.family:ShelfStyle.textFamily;font.pixelSize:13}
  Switch{id:shakeToggle;checked:IslandConfig.s('trayShakeEnabled')!==false;onToggled:IslandConfig.setStyle('trayShakeEnabled',checked);padding:0;implicitWidth:38;implicitHeight:23;Accessible.name:qsTr('Shake dragged files to open basket')
   indicator:Rectangle{width:38;height:23;radius:12;color:shakeToggle.checked ? Theme.accent:'#62636a';Rectangle{x:shakeToggle.checked ? 17:2;y:2;width:19;height:19;radius:10;color:'white'}}
   contentItem:Item{}
  }
 }

 IconSettings{visible:root.showAdvancedSections;Layout.fillWidth:true;settingsPage:root.settingsPage}
 NavigationSettings{visible:root.showAdvancedSections;Layout.fillWidth:true;settingsPage:root.settingsPage}
}
