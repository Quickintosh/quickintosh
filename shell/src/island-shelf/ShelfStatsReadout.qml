import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
Item {
 id:root
 objectName:'shelf-stats-readout'
 visible:ShelfState.utilityPreferences.statsMenubar===true
 readonly property var keys:['cpu','memory','gpu','disk','battery','network','temperature']
 readonly property var labels:[I18n.tr('CPU'),I18n.tr('RAM'),I18n.tr('GPU'),I18n.tr('Disk'),I18n.tr('Battery'),I18n.tr('Net'),I18n.tr('Temp')]
 readonly property string leftKey:keys.includes(ShelfState.utilityPreferences.statsLeft) ? ShelfState.utilityPreferences.statsLeft:'cpu'
 readonly property string rightKey:keys.includes(ShelfState.utilityPreferences.statsRight) ? ShelfState.utilityPreferences.statsRight:'memory'
 readonly property var shownKeys:[leftKey,rightKey]
 readonly property bool watching:visible && !!QsWindow.window && QsWindow.window.visible
 readonly property bool needsGpu:shownKeys.includes('gpu')
 property color ink:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen:null,'right')
 implicitWidth:Math.ceil(rows.implicitWidth)+12
 implicitHeight:28
 activeFocusOnTab:true
 function rate(value){const units=['B/s','KB/s','MB/s','GB/s'];let i=0;value=Math.max(0,value);while(value>=1024 && i<3){value/=1024;i++}return (i ? value.toFixed(1):Math.round(value))+' '+units[i]}
 function value(key){
  switch(key){
   case 'cpu':return ResourcesState.cpuHistory.length ? Math.round(ResourcesState.cpuPercent)+'%':'—'
   case 'memory':return ResourcesState.memoryTotalGb>0 ? Math.round(ResourcesState.memoryPercent)+'%':'—'
   case 'gpu':return ShelfState.statisticsGpu.available ? Math.round(ShelfState.statisticsGpu.percent)+'%':'—'
   case 'disk':return ResourcesState.storageTotalGb>0 ? Math.round(ResourcesState.storagePercent)+'%':'—'
   case 'battery':return Power.present ? Power.percent+'%':'—'
   case 'network':return ResourcesState.cpuHistory.length ? rate(ResourcesState.netDownBps):'—'
   case 'temperature':return ResourcesState.cpuTempAvailable ? Math.round(ResourcesState.cpuTempC)+'°C':'—'
  }
  return '—'
 }
 function sync(){ShelfState.watchStatisticsReadout(root,watching,needsGpu)}
 onWatchingChanged:sync()
 onNeedsGpuChanged:sync()
 Component.onCompleted:sync()
 Component.onDestruction:ShelfState.watchStatisticsReadout(root,false,false)
 function activate(){ShelfState.reveal(2)}
 Keys.onReturnPressed:activate()
 Keys.onEnterPressed:activate()
 Keys.onSpacePressed:activate()
 Accessible.role:Accessible.Button
 Accessible.name:shownKeys.map(key=>labels[keys.indexOf(key)]+' '+value(key)).join(', ')
 Accessible.onPressAction:activate()
 Rectangle{anchors.fill:parent;radius:6;color:pointer.containsMouse ? '#22ffffff':'transparent';border.width:root.activeFocus ? 1:0;border.color:root.ink;antialiasing:true}
 ColumnLayout{id:rows;anchors.centerIn:parent;spacing:0
  Repeater{model:root.shownKeys
   RowLayout{id:metricRow;required property string modelData;spacing:6
    Text{objectName:'readout-label-'+modelData;text:root.labels[root.keys.indexOf(metricRow.modelData)];font.family:ShelfStyle.textFamily;font.pixelSize:10;font.weight:Font.Medium;color:root.ink}
    Item{Layout.fillWidth:true}
    TextMetrics{id:reservation;font.family:ShelfStyle.textFamily;font.pixelSize:10;font.weight:Font.DemiBold;text:metricRow.modelData==='network' ? '999.9 GB/s':metricRow.modelData==='temperature' ? '199°C':'100%'}
    Text{objectName:'readout-value-'+modelData;Layout.preferredWidth:Math.ceil(reservation.width);text:root.value(metricRow.modelData);horizontalAlignment:Text.AlignRight;elide:Text.ElideLeft;font.family:ShelfStyle.textFamily;font.pixelSize:10;font.weight:Font.DemiBold;font.features:({tnum:1});color:root.ink}
   }
  }
 }
 MouseArea{id:pointer;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:root.activate()}
}
