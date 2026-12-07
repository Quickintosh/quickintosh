import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import Quickshell.Widgets
import qs.services
import qs.components
import qs.rosa.services
import qs.ui.topbar.notch.dashboard
Flickable {
 id:root;objectName:"shelf-home";clip:true;contentWidth:width;contentHeight:height;boundsBehavior:Flickable.StopAtBounds
 property bool detailView:false
 signal openPage(int page)
 signal detailHeightRequested(int height)
 property var slots:[IslandConfig.s('shelfSlot1'),IslandConfig.s('shelfSlot2'),IslandConfig.s('shelfSlot3'),IslandConfig.s('shelfSlot4')]
 RowLayout {
  width:root.contentWidth;height:root.height;spacing:24
  Repeater {
   model:root.slots
   delegate:ClippingRectangle {
    id:slot;objectName:'home-slot-'+index;required property string modelData;required property int index
    radius:IslandConfig.s('shelfWidgetCards') ? 20:0;color:'transparent';antialiasing:true
    visible:modelData!=='none'
    Layout.fillWidth:true;Layout.fillHeight:true
    Layout.horizontalStretchFactor:IslandConfig.s('shelfWeight'+(index+1))*(modelData==='media' ? 105:modelData==='weather' ? 95:100)
    Layout.minimumWidth:Math.min(140,Math.max(0,(root.width-Math.max(0,root.slots.filter(key=>key!=="none").length-1)*24)/Math.max(1,root.slots.filter(key=>key!=="none").length)))
    Rectangle{anchors.fill:parent;radius:20;color:IslandConfig.s('shelfWidgetCards') ? '#151518':'transparent';border.color:IslandConfig.s('shelfWidgetCards') ? '#25252b':'transparent'}
    Rectangle{anchors.fill:parent;radius:18;color:'transparent';border.width:1;border.color:slotDrop.containsDrag ? '#9fffffff':'#303034';visible:ShelfState.editing}
    Loader {objectName:'home-widget-content';anchors.fill:parent;anchors.margins:ShelfState.editing ? 12:IslandConfig.s('shelfWidgetCards') ? 14:0;anchors.topMargin:ShelfState.editing ? 28:IslandConfig.s('shelfWidgetCards') ? 14:0;sourceComponent:({iconSettings:iconSettingsWidget,navigation:navigationWidget,batteries:batteriesWidget,translate:translateWidget,media:music,calendar:calendar,weather:weather,focus:focusComponent,notes:notes,performance:stats,files:files,clipboard:clipboardWidget,audio:audioWidget,awake:awakeWidget,storage:storageWidget,camera:cameraWidget,jobs:jobsWidget,queue:queueWidget,selection:selectionWidget,ring:ringWidget,transcribe:transcribeWidget,terminal:terminalWidget,breather:breatherWidget,vault:vaultWidget,developer:developerWidget,teleprompter:teleprompterWidget,keys:keysWidget,openrouter:openrouterWidget,aiStats:aiStatsWidget,plane:planeWidget,stocks:stocksWidget,sales:salesWidget,notifications:notificationsWidget})[slot.modelData] || music}
    DropArea{id:slotDrop;anchors.fill:parent;keys:['application/x-quickintosh-shelf-slot','application/x-quickintosh-widget'];onDropped:drop=>{
     const key=drop.source?.widgetKey || drop.getDataAsString('application/x-quickintosh-widget');if(key){IslandConfig.setStyle('shelfSlot'+(slot.index+1),key);drop.acceptProposedAction();return}
     const from=drop.source?.slotIndex!==undefined ? drop.source.slotIndex:Number(drop.getDataAsString('application/x-quickintosh-shelf-slot'));const to=slot.index
     if(Number.isInteger(from) && from>=0 && from<4 && from!==to){const old=IslandConfig.s('shelfSlot'+(to+1));IslandConfig.setStyle('shelfSlot'+(to+1),IslandConfig.s('shelfSlot'+(from+1)));IslandConfig.setStyle('shelfSlot'+(from+1),old)}drop.acceptProposedAction()
    }}
    ShelfButton{visible:ShelfState.editing;anchors.right:parent.right;anchors.top:parent.top;implicitWidth:24;implicitHeight:24;icon:'notch/minus.svg';anchors.topMargin:4;anchors.rightMargin:4;z:22;onClicked:IslandConfig.setStyle('shelfSlot'+(slot.index+1),'none')}
    Rectangle{visible:ShelfState.editing;anchors.horizontalCenter:parent.horizontalCenter;anchors.top:parent.top;anchors.topMargin:2;width:42;height:14;radius:7;color:'transparent';z:20
     Rectangle{anchors.centerIn:parent;width:24;height:3;radius:1.5;color:reorderMouse.containsMouse || reorderMouse.pressed ? '#b3ffffff':'#38ffffff'}
     MouseArea{id:reorderMouse;objectName:'reorder-'+slot.index;anchors.fill:parent;hoverEnabled:true;preventStealing:true;drag.target:reorderProxy;onPressed:{reorderProxy.x=width/2;reorderProxy.y=height/2;ShelfState.interaction(true)}onReleased:{reorderProxy.Drag.drop();ShelfState.interaction(false)}onCanceled:{reorderProxy.Drag.cancel();ShelfState.interaction(false)}cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor}
     Item{id:reorderProxy;property int slotIndex:slot.index;width:1;height:1;Drag.source:reorderProxy;Drag.keys:['application/x-quickintosh-shelf-slot'];Drag.active:reorderMouse.drag.active;Drag.dragType:Drag.Internal;Drag.supportedActions:Qt.MoveAction;Drag.proposedAction:Qt.MoveAction;Drag.mimeData:({'application/x-quickintosh-shelf-slot':String(slot.index)});Drag.onDragFinished:{x=0;y=0}}
    }
    Rectangle{visible:ShelfState.editing;anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.rightMargin:3;anchors.bottomMargin:10;width:3;height:22;radius:1.5;color:resizeMouse.containsMouse || resizeMouse.pressed ? '#b3ffffff':'#38ffffff';z:20
     property real startX:0;property int original:1
     MouseArea{id:resizeMouse;anchors.fill:parent;anchors.margins:-8;hoverEnabled:true;cursorShape:Qt.SizeHorCursor;onPressed:e=>{parent.startX=mapToGlobal(e.x,e.y).x;parent.original=IslandConfig.s('shelfWeight'+(slot.index+1))}
onPositionChanged:e=>{if(pressed){const change=Math.round((mapToGlobal(e.x,e.y).x-parent.startX)/100);IslandConfig.setStyle('shelfWeight'+(slot.index+1),Math.max(1,Math.min(3,parent.original+change)))}}}
    }
    Rectangle {visible:slot.index>0 && !IslandConfig.s('shelfWidgetCards');anchors.left:parent.left;anchors.leftMargin:-12;width:1;height:parent.height;color:'#242426'}
   }
  }
 }
 Component{id:keysWidget;DashboardToolShelf{tool:"keys"}}
 Component{id:openrouterWidget;DashboardToolShelf{tool:"openrouter"}}
 Component{id:aiStatsWidget;DashboardToolShelf{tool:"aiStats"}}
 Component{id:planeWidget;DashboardToolShelf{tool:"plane"}}
 Component{id:stocksWidget;DashboardToolShelf{tool:"stocks"}}
 Component{id:salesWidget;DashboardToolShelf{tool:"sales"}}
 Component{id:iconSettingsWidget;Flickable{objectName:'icon-settings-scroll';clip:true;contentHeight:form.implicitHeight;boundsBehavior:Flickable.StopAtBounds;ScrollBar.vertical:ShelfScrollBar{}
 IconSettings{id:form;width:Math.max(0,parent.width-16)}}}
 Component{id:navigationWidget;NavigationSettings{}}
 Component{id:batteriesWidget;BatteriesShelf{}}
 Component{id:translateWidget;TranslateShelf{}}
 Component{id:jobsWidget;JobHistory{}}
 Component{id:queueWidget;QueueShelf{onCloseQueue:root.openPage(3)}}
 Component{id:selectionWidget;SelectionSettings{}}
 Component{id:ringWidget;RingSettings{}}
 Component{id:transcribeWidget;TranscribeShelf{}}
 Component{id:terminalWidget;TerminalShelf{}}
 Component{id:breatherWidget;BreatherShelf{compact:!root.detailView}}
 Component{id:vaultWidget;VaultShelf{}}
 Component{id:developerWidget;DeveloperTools{}}
 Component{id:teleprompterWidget;Teleprompter{}}
 Component{id:music;ShelfMedia{onOpenLyrics:root.openPage(9);onOpenSources:root.openPage(10)}}
 Component{id:calendar;ShelfCalendar{detailView:root.detailView;onRequestDetailHeight:height=>root.detailHeightRequested(height)}}
 Component{id:focusComponent;ShelfFocus{}}
 Component{id:notes;ShelfNotes{}}
 Component{id:stats;ShelfStats{}}
 Component{id:files;HomeUtility{kind:'files';onActivated:root.openPage(6)}}
 Component{id:clipboardWidget;HomeUtility{kind:'clipboard';onActivated:root.openPage(7)}}
 Component{id:audioWidget;AudioShelf{}}
 Component{id:awakeWidget;StayAwakeShelf{}}
 Component{id:storageWidget;HomeUtility{kind:'storage';onActivated:root.openPage(14)}}
 Component{id:cameraWidget;ShelfCamera{}}
 Component{id:notificationsWidget;ColumnLayout{ShelfIcon{size:28;icon:'notch/bell.svg'}Text{text:qsTr('Notifications');color:'white';font.family:ShelfStyle.textFamily;font.pixelSize:15}ShelfButton{text:qsTr('Open notifications');onClicked:root.openPage(4)}}}
 Component{id:weather;ShelfWeather{onActivated:root.openPage(1)}}
 ColumnLayout{anchors.centerIn:parent;visible:root.slots.every(key=>key==='none');spacing:10
  Text{Layout.alignment:Qt.AlignHCenter;text:qsTr('Make this space yours');font.family:ShelfStyle.displayFamily;font.pixelSize:18;font.weight:Font.DemiBold;color:'white'}
  ShelfButton{Layout.alignment:Qt.AlignHCenter;text:qsTr('Add widgets');icon:'notch/plus.svg';onClicked:root.openPage(8)}
 }
 property bool held:false
 readonly property bool watching:slots.includes("media") && visible && !!QsWindow.window && QsWindow.window.visible
 function syncWatch(){if(held!==watching){held=watching;MprisState.watchPosition(held)}}
 onWatchingChanged:syncWatch()
 Component.onCompleted:syncWatch()
 Component.onDestruction:if(held)MprisState.watchPosition(false)
}
