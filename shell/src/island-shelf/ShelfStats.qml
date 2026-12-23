import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.ui.topbar.notch.dashboard
Item {
 id:root
 objectName:'shelf-stats'
 property bool held:false
 readonly property bool watching:visible && !!QsWindow.window && QsWindow.window.visible
 readonly property bool showAll:ShelfState.utilityPreferences.statsAll===true
 readonly property var keys:['cpu','memory','gpu','disk','battery','network','temperature']
 readonly property var titles:[I18n.tr('CPU'),I18n.tr('RAM'),I18n.tr('GPU'),I18n.tr('Disk'),I18n.tr('Battery'),I18n.tr('Network'),I18n.tr('Temperature')]
 readonly property string leftKey:keys.includes(ShelfState.utilityPreferences.statsLeft) ? ShelfState.utilityPreferences.statsLeft:'cpu'
 readonly property string rightKey:keys.includes(ShelfState.utilityPreferences.statsRight) ? ShelfState.utilityPreferences.statsRight:'memory'
 readonly property var shownKeys:showAll ? keys:[leftKey,rightKey]
 property var gpu:({available:false,percent:null,devices:0})
 property var gpuHistory:[]
 property var networkHistory:[]
 property var temperatureHistory:[]
 function history(list,value){return Number.isFinite(value) ? list.concat([value]).slice(-40):list}
 function normalized(values){const peak=Math.max(1,...values);return values.map(value=>100*value/peak)}
 function rate(value){const units=['B/s','KB/s','MB/s','GB/s'];let i=0;value=Math.max(0,value);while(value>=1024 && i<3){value/=1024;i++}return (i ? value.toFixed(1):Math.round(value))+' '+units[i]}
 function choose(side,key){const other=side===0 ? rightKey:leftKey;const values={};values[side===0 ? 'statsLeft':'statsRight']=key;if(other===key)values[side===0 ? 'statsRight':'statsLeft']=side===0 ? leftKey:rightKey;ShelfState.send({action:'utilityPreferences',values:values})}
 function metric(key){
  switch(key){
   case 'cpu':return {title:titles[0],available:true,value:ResourcesState.cpuPercent,text:Math.round(ResourcesState.cpuPercent)+'%',values:ResourcesState.cpuHistory,color:'#8395ff',icon:'cpu',detail:ResourcesState.cpuTempAvailable ? Math.round(ResourcesState.cpuTempC)+'°C':''}
   case 'memory':return {title:titles[1],available:ResourcesState.memoryTotalGb>0,value:ResourcesState.memoryPercent,text:Math.round(ResourcesState.memoryPercent)+'%',values:ResourcesState.memoryHistory,color:'#53e3be',icon:'server',detail:ResourcesState.memoryUsedGb.toFixed(1)+' / '+ResourcesState.memoryTotalGb.toFixed(1)+' GB'}
   case 'gpu':return {title:titles[2],available:gpu.available,value:gpu.percent || 0,text:Math.round(gpu.percent || 0)+'%',values:gpuHistory,color:'#79b9ff',icon:'cpu',detail:gpu.devices>1 ? I18n.tr('Busiest of %1 GPUs').arg(gpu.devices):''}
   case 'disk':return {title:titles[3],available:ResourcesState.storageTotalGb>0,value:ResourcesState.storagePercent,text:Math.round(ResourcesState.storagePercent)+'%',values:ResourcesState.storageHistory,color:'#ffb86b',icon:'hard-drive',detail:ResourcesState.storageUsedGb.toFixed(1)+' / '+ResourcesState.storageTotalGb.toFixed(1)+' GB'}
   case 'battery':return {title:titles[4],available:Power.present,value:Power.percent,text:Power.percent+'%',values:ResourcesState.batteryHistory,color:'#64d98b',icon:'battery',detail:Power.charging ? I18n.tr('Charging'):Power.plugged ? I18n.tr('Connected to power'):I18n.tr('On battery')}
   case 'network':return {title:titles[5],available:true,value:Math.min(100,100*(ResourcesState.netDownBps+ResourcesState.netUpBps)/Math.max(1,...networkHistory)),text:rate(ResourcesState.netDownBps),values:normalized(networkHistory),color:'#79d3f2',icon:'wifi',detail:I18n.tr('Upload %1').arg(rate(ResourcesState.netUpBps))}
   case 'temperature':return {title:titles[6],available:ResourcesState.cpuTempAvailable,value:Math.min(100,ResourcesState.cpuTempC),text:Math.round(ResourcesState.cpuTempC)+'°C',values:temperatureHistory,color:'#ff879b',icon:'sun',detail:I18n.tr('CPU temperature')}
  }
  return {available:false,title:'',value:0,text:'',values:[],icon:'cpu',color:'#aaaab3',detail:''}
 }
 function sampleExtra(){if(shownKeys.includes('gpu') && !gpuWorker.running)gpuWorker.running=true;networkHistory=history(networkHistory,ResourcesState.netDownBps+ResourcesState.netUpBps);temperatureHistory=ResourcesState.cpuTempAvailable ? history(temperatureHistory,ResourcesState.cpuTempC):[]}
 function syncWatch(){if(held!==watching){held=watching;ResourcesState.watch(held)}if(watching)sampleExtra()}
 onWatchingChanged:syncWatch()
 onShownKeysChanged:if(watching && shownKeys.includes('gpu') && gpuWorker && !gpuWorker.running)gpuWorker.running=true
 Component.onCompleted:syncWatch()
 Component.onDestruction:if(held)ResourcesState.watch(false)
 Process{id:gpuWorker;command:[ShelfState.pythonExecutable,Quickshell.shellPath('island-shelf/gpu_stats.py')]
  stdout:StdioCollector{onStreamFinished:{try{root.gpu=JSON.parse(text);if(root.gpu.available)root.gpuHistory=root.history(root.gpuHistory,root.gpu.percent)}catch(_){root.gpu={available:false,percent:null,devices:0}}}}
 }
 Timer{interval:2000;running:root.watching;repeat:true;onTriggered:root.sampleExtra()}
 Flickable{id:viewport;anchors.fill:parent;contentWidth:width;contentHeight:cards.implicitHeight;clip:true;boundsBehavior:Flickable.StopAtBounds
  ScrollBar.vertical:ShelfScrollBar{}
  GridLayout{id:cards;width:Math.max(0,viewport.width-(root.showAll || root.width<280 ? 16:0));columns:root.width<280 ? 1:2;columnSpacing:24;rowSpacing:24
   Repeater{model:root.shownKeys
    delegate:ColumnLayout{
     id:card
     required property string modelData
     required property int index
     objectName:'stat-card-'+modelData
     readonly property var metric:root.metric(modelData)
     readonly property color accent:metric.color
     readonly property bool mirrored:index%2===1 && cards.columns===2
     Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredWidth:1
     Layout.preferredHeight:root.showAll || cards.columns===1 ? 144:Math.max(122,viewport.height)
     spacing:6
     Text{
      Layout.fillWidth:true;Layout.leftMargin:card.mirrored ? 0:4;Layout.rightMargin:card.mirrored ? 4:0
      text:card.metric.title;horizontalAlignment:card.mirrored ? Text.AlignRight:Text.AlignLeft
      font.family:ShelfStyle.textFamily;font.pixelSize:12;font.weight:Font.DemiBold;color:card.metric.color;elide:Text.ElideRight
     }
     RowLayout{Layout.fillWidth:true;layoutDirection:card.mirrored ? Qt.RightToLeft:Qt.LeftToRight;spacing:10
      Item{objectName:'stat-ring-'+card.modelData;Layout.preferredWidth:54;Layout.preferredHeight:54
       Shape{anchors.fill:parent;preferredRendererType:Shape.CurveRenderer
        ShapePath{strokeWidth:5;strokeColor:Qt.rgba(card.accent.r,card.accent.g,card.accent.b,.18);fillColor:'transparent';PathAngleArc{centerX:27;centerY:27;radiusX:24;radiusY:24;startAngle:-90;sweepAngle:360}}
        ShapePath{strokeWidth:5;strokeColor:card.metric.available ? card.metric.color:'transparent';capStyle:ShapePath.RoundCap;fillColor:'transparent';PathAngleArc{centerX:27;centerY:27;radiusX:24;radiusY:24;startAngle:-90;sweepAngle:Math.max(0,Math.min(100,card.metric.value))*3.6;Behavior on sweepAngle{NumberAnimation{duration:280;easing.type:Easing.OutCubic}}}}
       }
       ShelfIcon{anchors.centerIn:parent;size:20;icon:card.metric.icon;color:card.metric.color;level:card.modelData==='battery' ? Power.fraction:1;charging:card.modelData==='battery' && Power.charging}
      }
      ColumnLayout{Layout.fillWidth:true;Layout.minimumWidth:0;spacing:2
       Text{objectName:'stat-value-'+card.modelData;Layout.fillWidth:true;text:card.metric.available ? card.metric.text:'—';horizontalAlignment:card.mirrored ? Text.AlignRight:Text.AlignLeft;font.family:ShelfStyle.displayFamily;font.pixelSize:card.width>=174 ? 29:22;minimumPixelSize:13;fontSizeMode:Text.HorizontalFit;font.weight:Font.DemiBold;color:ShelfStyle.primary;elide:Text.ElideRight}
       Text{visible:!!text;Layout.fillWidth:true;text:card.metric.available ? card.metric.detail:I18n.tr('Unavailable');horizontalAlignment:card.mirrored ? Text.AlignRight:Text.AlignLeft;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary;elide:Text.ElideRight}
      }
     }
     Item{Layout.fillHeight:true}
     Sparkline{Layout.fillWidth:true;Layout.preferredHeight:Math.max(22,Math.min(48,card.height-100));values:card.metric.available ? card.metric.values:[];lineColor:card.metric.color;backgroundColor:'transparent'}
    }
   }
  }
 }
 ShelfButton{id:optionsButton;objectName:'stat-options';anchors.horizontalCenter:parent.horizontalCenter;anchors.top:parent.top;implicitWidth:26;implicitHeight:26;icon:'more';color:'transparent';border.width:0;accessibleLabel:I18n.tr('Statistics options');onClicked:options.toggleAt(optionsButton,0,height+4)}
 component MetricChoice:ShelfMenuItem{
  required property string metricKey
  required property int side
  text:root.titles[root.keys.indexOf(metricKey)]
  checkable:true
  checked:(side===0 ? root.leftKey:root.rightKey)===metricKey
  onTriggered:root.choose(side,metricKey)
 }
 ShelfMenu{id:options
  ShelfMenu{id:leftMenu;title:I18n.tr('Left metric')
   MetricChoice{metricKey:'cpu';side:0}
   MetricChoice{metricKey:'memory';side:0}
   MetricChoice{metricKey:'gpu';side:0}
   MetricChoice{metricKey:'disk';side:0}
   MetricChoice{metricKey:'battery';side:0}
   MetricChoice{metricKey:'network';side:0}
   MetricChoice{metricKey:'temperature';side:0}
  }
  ShelfMenu{id:rightMenu;title:I18n.tr('Right metric')
   MetricChoice{metricKey:'cpu';side:1}
   MetricChoice{metricKey:'memory';side:1}
   MetricChoice{metricKey:'gpu';side:1}
   MetricChoice{metricKey:'disk';side:1}
   MetricChoice{metricKey:'battery';side:1}
   MetricChoice{metricKey:'network';side:1}
   MetricChoice{metricKey:'temperature';side:1}
  }
  ShelfMenuSeparator{}
  ShelfMenuItem{objectName:'stat-show-all';text:I18n.tr('Show all statistics');checkable:true;checked:root.showAll;onTriggered:ShelfState.send({action:'utilityPreferences',values:{statsAll:!root.showAll}})}
  ShelfMenuItem{objectName:'stat-menubar';text:I18n.tr('Show in menu bar');checkable:true;checked:ShelfState.utilityPreferences.statsMenubar===true;onTriggered:ShelfState.send({action:'utilityPreferences',values:{statsMenubar:ShelfState.utilityPreferences.statsMenubar!==true}})}
  ShelfMenuItem{objectName:'stat-alerts';text:I18n.tr('Sustained usage alerts');checkable:true;checked:ShelfState.utilityPreferences.statsAlerts===true;onTriggered:ShelfState.send({action:'utilityPreferences',values:{statsAlerts:ShelfState.utilityPreferences.statsAlerts!==true}})}
 }
}
