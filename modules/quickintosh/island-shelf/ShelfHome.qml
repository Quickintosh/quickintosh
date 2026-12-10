import QtQuick
import QtQuick.Window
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
 // A single captured card follows the editor drag; no duplicate live widget.
 property var dragSnapshot:null
 property int draggedSlot:-1
 property int dragGeneration:0
 property bool dragHeld:false
 property bool lifted:false
 property bool landing:false
 property int dropSlot:-1
 property int landingSlot:-1
 readonly property int settleDuration:SettingsPreferences.accessibility.reduceMotion ? 0:180
 function startCardDrag(slot,handle,point){
  snapshotRelease.stop();landing=false;landingSlot=-1;dropSlot=-1;dragSnapshot=null;dragGeneration++;const generation=dragGeneration;draggedSlot=slot.index;dragHeld=true;ShelfState.interaction(true);lifted=false
  const origin=slot.mapToItem(dragPicture.parent,0,0);dragPicture.x=origin.x;dragPicture.y=origin.y;dragPicture.width=slot.width;dragPicture.height=slot.height
  slot.grabToImage(result=>{if(root.dragHeld && root.dragGeneration===generation)root.dragSnapshot=result})
 }
 function moveCardDrag(slot,handle,event){
  if(!dragHeld || draggedSlot!==slot.index)return
  const p=handle.mapToItem(dragPicture.parent,event.x,event.y),anchor=handle.mapToItem(slot,handle.width/2,handle.height/2)
  dragPicture.x=Math.max(6,Math.min(dragPicture.parent.width-dragPicture.width-6,p.x-anchor.x));dragPicture.y=Math.max(6,Math.min(dragPicture.parent.height-dragPicture.height-6,p.y-anchor.y));lifted=handle.drag.active
 }
 function finishCardDrag(cancelled=false){
  const target=cards.itemAt(cancelled || dropSlot<0 ? draggedSlot:dropSlot)
  const settle=lifted && !!dragSnapshot && target && visible && ShelfState.editing && !cancelled
  if(dragHeld){dragHeld=false;ShelfState.interaction(false)}
  dragGeneration++
  if(settle){
   landingSlot=target.index;landing=true
   const origin=target.mapToItem(dragPicture.parent,0,0)
   dragPicture.x=origin.x;dragPicture.y=origin.y;dragPicture.width=target.width;dragPicture.height=target.height
   snapshotRelease.restart()
  }else{landing=false;lifted=false;draggedSlot=-1;landingSlot=-1;dragSnapshot=null}
 }
 onVisibleChanged:if(!visible)finishCardDrag()
 Connections{target:ShelfState;function onEditingChanged(){if(!ShelfState.editing)root.finishCardDrag(true)}}
 Timer{id:snapshotRelease;interval:Math.max(1,root.settleDuration);onTriggered:{root.landing=false;root.lifted=false;root.draggedSlot=-1;root.landingSlot=-1;root.dragSnapshot=null}}
 ClippingRectangle{id:dragPicture;objectName:'home-drag-picture';parent:root.Window.window?.contentItem || root;z:200;color:'#151518';radius:20;visible:opacity>0;opacity:root.lifted && !!root.dragSnapshot ? 1:0;scale:root.landing || SettingsPreferences.accessibility.reduceMotion ? 1:1.02;antialiasing:true
  Image{anchors.fill:parent;source:root.dragSnapshot?.url || '';smooth:true;mipmap:true}
  Behavior on x{enabled:root.landing;NumberAnimation{duration:root.settleDuration;easing.type:Easing.OutCubic}}
  Behavior on y{enabled:root.landing;NumberAnimation{duration:root.settleDuration;easing.type:Easing.OutCubic}}
  Behavior on width{enabled:root.landing;NumberAnimation{duration:root.settleDuration;easing.type:Easing.OutCubic}}
  Behavior on height{enabled:root.landing;NumberAnimation{duration:root.settleDuration;easing.type:Easing.OutCubic}}
  Behavior on scale{NumberAnimation{duration:root.settleDuration;easing.type:Easing.OutCubic}}
 }
 property bool presentationActive:visible
 property bool detailView:false
 signal dismissRequested()
 signal openPage(int page)
 signal detailHeightRequested(int height)
 property var slots:[IslandConfig.s('shelfSlot1'),IslandConfig.s('shelfSlot2'),IslandConfig.s('shelfSlot3'),IslandConfig.s('shelfSlot4')]
 PlaybackPresentation{id:mediaPresentation;objectName:'home-media-presentation';presented:root.presentationActive;playing:MprisState.isPlaying;suspended:ShelfState.editing;onDismissed:if(root.slots.every(key=>key==='none' || key==='media'))root.dismissRequested()}
 // Fade the complete card at its normal width first. Only then reclaim its
 // width and gap, avoiding squeezed controls underneath neighbouring cards.
 property real mediaShare:1
 NumberAnimation{id:mediaReflow;target:root;property:'mediaShare';to:0;duration:180;easing.type:Easing.OutCubic}
 Connections{target:mediaPresentation;function onHiddenChanged(){
  mediaReflow.stop()
  if(mediaPresentation.hidden && !ShelfState.editing){if(SettingsPreferences.accessibility.reduceMotion)root.mediaShare=0;else mediaReflow.restart()}
  else root.mediaShare=1
 }}
 readonly property real visibleWeight:slots.reduce((sum,key,i)=>sum+(key==='none' ? 0:IslandConfig.s('shelfWeight'+(i+1))*(key==='media' ? 105*root.mediaShare:key==='weather' ? 95:100)),0)
 readonly property real visibleCount:slots.reduce((sum,key)=>sum+(key==='none' ? 0:key==='media' ? root.mediaShare:1),0)
 RowLayout {
  width:root.contentWidth;height:root.height;spacing:0
  Repeater {
   id:cards;model:root.slots
   delegate:ClippingRectangle {
    id:slot;objectName:'home-slot-'+index;required property string modelData;required property int index
    opacity:(root.lifted && (root.landing ? root.landingSlot:root.draggedSlot)===index && !!root.dragSnapshot ? .22:1)*(modelData==='media' && !ShelfState.editing ? mediaPresentation.progress:1)
    transform:Translate{x:slot.modelData==='media' && !ShelfState.editing ? (1-mediaPresentation.progress)*48:0}
    radius:IslandConfig.s('shelfWidgetCards') ? 20:0;color:'transparent';antialiasing:true
    visible:modelData!=='none' && (modelData!=='media' || ShelfState.editing || root.mediaShare>0)
    readonly property real share:modelData==='media' ? root.mediaShare:1
    readonly property real weight:IslandConfig.s('shelfWeight'+(index+1))*(modelData==='media' ? 105*share:modelData==='weather' ? 95:100)
    readonly property real gap:24*Math.min(share,root.slots.slice(index+1).reduce((sum,key)=>sum+(key==='none' ? 0:key==='media' ? root.mediaShare:1),0))
    Layout.fillHeight:true
    Layout.minimumWidth:0
    Layout.preferredWidth:Math.max(0,(root.width-Math.max(0,root.visibleCount-1)*24)*weight/Math.max(1,root.visibleWeight))
    Layout.rightMargin:gap
    Rectangle{anchors.fill:parent;radius:20;color:IslandConfig.s('shelfWidgetCards') ? '#151518':'transparent';border.color:IslandConfig.s('shelfWidgetCards') ? '#25252b':'transparent'}
    Rectangle{anchors.fill:parent;radius:18;color:'transparent';border.width:1;border.color:slotDrop.containsDrag ? '#9fffffff':'#303034';visible:ShelfState.editing}
    Loader {id:preview;objectName:'home-widget-content';enabled:!ShelfState.editing;
     function closePreviewPopups(){
      const seen=new Set();function visit(item){if(!item || seen.has(item))return;seen.add(item);if(item.closePolicy!==undefined && typeof item.close==='function')item.close();for(const child of item.children || [])visit(child);for(const child of item.data || [])visit(child)}
      visit(preview.item)
      const focused=root.Window.window?.activeFocusItem;for(let node=focused;node;node=node.parent){if(node===preview){root.forceActiveFocus(Qt.OtherFocusReason);break}}
     }
     onLoaded:if(ShelfState.editing)closePreviewPopups()
     Connections{target:ShelfState;function onEditingChanged(){if(ShelfState.editing)preview.closePreviewPopups()}}
     anchors.fill:parent;anchors.margins:ShelfState.editing ? 12:IslandConfig.s('shelfWidgetCards') ? 14:0;anchors.topMargin:ShelfState.editing ? 28:IslandConfig.s('shelfWidgetCards') ? 14:0;sourceComponent:({iconSettings:iconSettingsWidget,navigation:navigationWidget,batteries:batteriesWidget,translate:translateWidget,media:music,calendar:calendar,weather:weather,focus:focusComponent,notes:notes,performance:stats,files:files,clipboard:clipboardWidget,audio:audioWidget,awake:awakeWidget,storage:storageWidget,camera:cameraWidget,jobs:jobsWidget,queue:queueWidget,selection:selectionWidget,ring:ringWidget,transcribe:transcribeWidget,terminal:terminalWidget,breather:breatherWidget,vault:vaultWidget,developer:developerWidget,teleprompter:teleprompterWidget,keys:keysWidget,openrouter:openrouterWidget,aiStats:aiStatsWidget,plane:planeWidget,stocks:stocksWidget,sales:salesWidget,notifications:notificationsWidget})[slot.modelData] || music}
    // Disabled previews also need a hover surface: MouseArea's own enabled
    // property is distinct from its inherited Item input state.
    MouseArea{objectName:'home-preview-shield';visible:ShelfState.editing;anchors.fill:preview;z:15;hoverEnabled:true;acceptedButtons:Qt.AllButtons;preventStealing:true;cursorShape:Qt.ArrowCursor;onWheel:event=>event.accepted=true}
    DropArea{id:slotDrop;enabled:ShelfState.editing;anchors.fill:parent;keys:['application/x-quickintosh-shelf-slot','application/x-quickintosh-widget'];onDropped:drop=>{
     const key=drop.source?.widgetKey || drop.getDataAsString('application/x-quickintosh-widget');if(key){IslandConfig.setStyle('shelfSlot'+(slot.index+1),key);drop.acceptProposedAction();return}
     root.dropSlot=slot.index
     const from=drop.source?.slotIndex!==undefined ? drop.source.slotIndex:Number(drop.getDataAsString('application/x-quickintosh-shelf-slot'));const to=slot.index
     if(Number.isInteger(from) && from>=0 && from<4 && from!==to){const old=IslandConfig.s('shelfSlot'+(to+1)),moving=IslandConfig.s('shelfSlot'+(from+1));Qt.callLater(()=>{IslandConfig.setStyle('shelfSlot'+(to+1),moving);IslandConfig.setStyle('shelfSlot'+(from+1),old)})}drop.acceptProposedAction()
    }}
    ShelfButton{visible:ShelfState.editing;anchors.right:parent.right;anchors.top:parent.top;implicitWidth:24;implicitHeight:24;icon:'notch/minus.svg';anchors.topMargin:4;anchors.rightMargin:4;z:22;onClicked:IslandConfig.setStyle('shelfSlot'+(slot.index+1),'none')}
    Rectangle{visible:ShelfState.editing;anchors.horizontalCenter:parent.horizontalCenter;anchors.top:parent.top;anchors.topMargin:2;width:42;height:14;radius:7;color:'transparent';z:20
     Rectangle{anchors.centerIn:parent;width:24;height:3;radius:1.5;color:reorderMouse.containsMouse || reorderMouse.pressed ? '#b3ffffff':'#38ffffff'}
     MouseArea{id:reorderMouse;objectName:'reorder-'+slot.index;anchors.fill:parent;hoverEnabled:true;preventStealing:true;drag.target:reorderProxy;onPressed:event=>{reorderProxy.x=width/2;reorderProxy.y=height/2;root.startCardDrag(slot,reorderMouse,event)}onPositionChanged:event=>root.moveCardDrag(slot,reorderMouse,event);onReleased:{reorderProxy.Drag.drop();root.finishCardDrag()}onCanceled:if(typeof root!=='undefined'){root.finishCardDrag(true);reorderProxy.Drag.cancel()}cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor}
     Item{id:reorderProxy;property int slotIndex:slot.index;width:1;height:1;Drag.source:reorderProxy;Drag.keys:['application/x-quickintosh-shelf-slot'];Drag.active:reorderMouse.drag.active;Drag.dragType:Drag.Internal;Drag.supportedActions:Qt.MoveAction;Drag.proposedAction:Qt.MoveAction;Drag.mimeData:({'application/x-quickintosh-shelf-slot':String(slot.index)});Drag.onDragFinished:{x=0;y=0}}
    }
    Item{objectName:'home-resize-handle';visible:ShelfState.editing;anchors.right:parent.right;anchors.top:parent.top;anchors.topMargin:36;anchors.bottom:parent.bottom;width:12;z:20
     property real startX:0;property int original:1
     MouseArea{id:resizeMouse;objectName:'resize-'+slot.index;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.SizeHorCursor;onPressed:e=>{parent.startX=mapToGlobal(e.x,e.y).x;parent.original=IslandConfig.s('shelfWeight'+(slot.index+1))}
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
 readonly property bool watching:slots.includes("media") && presentationActive && !mediaPresentation.hidden && visible && !!QsWindow.window && QsWindow.window.visible
 function syncWatch(){if(held!==watching){held=watching;MprisState.watchPosition(held)}}
 onWatchingChanged:syncWatch()
 Component.onCompleted:syncWatch()
 Component.onDestruction:{if(held)MprisState.watchPosition(false);if(dragHeld)ShelfState.interaction(false)}
}
