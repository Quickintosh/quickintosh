import Quickshell
import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components
import qs.settingsapp
import qs.ui.settings.widgets
ContentPage {
 id:root
    readonly property var _widgets: [
        { id:"mirrorWidget",name:I18n.tr("Screen Mirroring"),icon:"settings-png/shareWidget.png",locked:false },
        { id: "stageManagerWidget", name: "Stage Manager", icon: "settings-png/stageManagerWidget.png", locked: false },
        { id: "workspacesWidget", name: I18n.tr("Workspaces"), icon: "settings-png/workspacesWidget.png", locked: false },
        { id: "wifiWidget",      name: I18n.tr("Wi-Fi"),              icon: "wifi/nm-signal-100-symbolic.svg", locked: false },
        { id: "btWidget",        name: I18n.tr("Bluetooth"),          icon: "bluetooth/bluetooth.svg", locked: false },
        { id: "adWidget",        name: I18n.tr("AirDrop / KDE Connect"), icon: "devices/smartphone.svg", locked: false },
        { id: "musicWidget",     name: I18n.tr("Lecteur multimédia"), icon: "music/play.svg", locked: false },
        { id: "focusWidget",     name: I18n.tr("Focus"),               icon: "dnd.svg", locked: false },
        { id: "stageWidget",     name: I18n.tr("Capture d'écran"),    icon: "screenshot/region.svg", locked: false },
        { id: "shareWidget",     name: I18n.tr("Capture Monitor"),    icon: "screenshare.svg", locked: false },
        { id: "displayWidget",   name: I18n.tr("Luminosité"),          icon: "sun-small.svg", locked: false },
        { id: "volumeWidget",    name: I18n.tr("Volume"),               icon: "volume/audio-volume-3.svg", locked: false },
        { id: "darkWidget",      name: I18n.tr("Thème"),               icon: "settings/appearance.svg", locked: false },
        { id: "calcWidget",      name: I18n.tr("Calculatrice"),        icon: "", locked: false },
        { id: "gameModeWidget",  name: I18n.tr("Mode jeu"),             icon: "", locked: false },
        { id: "timerWidget",     name: I18n.tr("Minuteur"),             icon: "notch/clock.svg", locked: false },
        { id: "alarmWidget",     name: I18n.tr("Alarme"),                icon: "notch/bell.svg", locked: false },
        { id: "stopwatchWidget", name: I18n.tr("Chronomètre"),          icon: "notch/watch.svg", locked: false }
    ]


 readonly property var groups:[
  {title:I18n.tr("Connectivity"),ids:["wifiWidget","btWidget","adWidget","mirrorWidget","shareWidget"]},
  {title:I18n.tr("Sound & Display"),ids:["musicWidget","volumeWidget","displayWidget","darkWidget","focusWidget"]},
  {title:I18n.tr("Tools"),ids:["stageManagerWidget","workspacesWidget","stageWidget","calcWidget","gameModeWidget","timerWidget","alarmWidget","stopwatchWidget"]}
 ]
 Repeater{
  model:root.groups
  delegate:SettingsCard{
   id:group;required property var modelData;title:modelData.title
   illustrated:true
   Layout.topMargin:4
   Repeater{
    model:group.modelData.ids.map(id=>root._widgets.find(widget=>widget.id===id)).filter(Boolean)
    delegate:Item{
     id:entry
     required property var modelData
     Layout.fillWidth:true
     implicitHeight:toggleRow.implicitHeight
     HoverHandler{id:hover;enabled:toggleRow.available}
     Rectangle{
      anchors.fill:parent;anchors.leftMargin:-8;anchors.rightMargin:-8
      radius:8;color:Theme.isLight ? '#0a000000':'#0fffffff'
      opacity:hover.hovered ? 1:0
      Behavior on opacity{NumberAnimation{duration:ShellMotion.fade(.5)}}
     }
     Image{
      id:tile
      anchors.left:parent.left;anchors.verticalCenter:parent.verticalCenter
      width:26;height:26
      visible:entry.modelData.id!=='darkWidget'
      source:!visible ? '' : Quickshell.shellDir+'/assets/icons/settings-png/'+(entry.modelData.id==='wifiWidget' ? 'wifi':'controls/'+({
       mirrorWidget:'shareWidget', shareWidget:'stageWidget'
      }[entry.modelData.id] || entry.modelData.id))+'.png'
      fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true
      opacity:toggleRow.available ? 1:.5
     }
     GalleryPngIcon {
      visible:entry.modelData.id==='darkWidget'
      anchors.centerIn:tile;size:22;iconName:'contrast'
      opacity:tile.opacity
     }
     SettingsRow{
      id:toggleRow
      anchors{left:tile.right;leftMargin:12;right:parent.right;verticalCenter:parent.verticalCenter}
      label:entry.modelData.name;kind:'switch'
      checked:ShellConfig.ccWidgetVisible(entry.modelData.id)
      available:!entry.modelData.locked
      onToggled:value=>ShellConfig.setCcWidgetVisible(entry.modelData.id,value)
     }
    }
   }
  }
 }
}
