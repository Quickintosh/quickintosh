import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Widgets
import qs.services
import qs.rosa.services
import Quickshell.Io
import qs.components.glass
import "PlayerPlacement.js" as PlayerPlacement
FloatingWindow {
 id:root;title:'Quickintosh Floating Player';visible:ShelfState.playerOpen && !IslandBus.locked;color:'transparent'
 PlaybackPresentation{id:presentation;objectName:'floating-media-presentation';presented:root.visible;playing:MprisState.isPlaying;onDismissed:ShelfState.playerOpen=false}
 readonly property string mode:IslandConfig.s('floatingPlayerSize')
 property string content:'player'
 readonly property bool mini:mode==='mini'
 readonly property real preferredWidth:mini ? 320:360
 readonly property real preferredHeight:mini ? 244:content==='queue' ? 620:content==='lyrics' ? 600:mode==='expanded' ? 660:554
 readonly property var nativeClient:GlassTracker.clientsSnapshot.find(c=>c.pid===Quickshell.processId && c.title===root.title && c.mapped!==false) || null
 readonly property var targetMonitor:GlassTracker.monitorSnapshots.find(m=>m.name===ShelfState.playerAnchor?.screen) || GlassTracker.monitorSnapshots.find(m=>m.id===nativeClient?.monitor) || GlassTracker.monitorSnapshots[0] || null
 readonly property var placement:PlayerPlacement.plan(ShelfState.playerAnchor,targetMonitor,preferredWidth,preferredHeight)
 implicitWidth:placement?.fits ? placement.width/placement.scale:preferredWidth
 implicitHeight:placement?.fits ? placement.height/placement.scale:preferredHeight
 ShelfArtworkTint{id:playerTint;objectName:'floating-art-tint';source:MprisState.expandedArtUrl}
 minimumSize:Qt.size(Math.min(300,implicitWidth),Math.min(230,implicitHeight))
 property bool inventoryHeld:false
 property bool placementPending:false
 property string requestedPlacement:''
 property string placementScript:''
 function queuePlacement(){
  if(!visible || placementPending)return
  placementPending=true;Qt.callLater(()=>{root.placementPending=false;root.applyPlacement()})
 }
 function applyPlacement(){
  if(!visible || !nativeClient || !placement || positioner.running)return
  if(!placement.fits){ShelfState.noticeError=true;ShelfState.notice=qsTr('There is no room below the island. Reduce its height to open the player.');ShelfState.playerOpen=false;return}
  const p=placement,selector=JSON.stringify('address:'+nativeClient.address),signature=JSON.stringify([nativeClient.address,p.x,p.y,p.width,p.height])
  if(signature===requestedPlacement)return
  requestedPlacement=signature
  placementScript='hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));hl.dispatch(hl.dsp.window.resize({x='+p.width+',y='+p.height+',window='+selector+'}));hl.dispatch(hl.dsp.window.move({x='+p.x+',y='+p.y+',window='+selector+'}))'
  positioner.running=true
 }
 onPlacementChanged:queuePlacement()
 onNativeClientChanged:queuePlacement()
 onVisibleChanged:{
  if(inventoryHeld!==visible){inventoryHeld=visible;GlassTracker.inventoryUsers=Math.max(0,GlassTracker.inventoryUsers+(visible ? 1:-1))}
  if(!visible){ShelfState.playerOpen=false;ShelfState.playerAnchor=null;requestedPlacement=''}
  else{if(!ShelfState.playerAnchor)ShelfState.preparePlayer('');GlassTracker.refreshMonitorSnapshot();GlassTracker.captureSnapshot();queuePlacement()}
 }
 Component.onDestruction:if(inventoryHeld)GlassTracker.inventoryUsers=Math.max(0,GlassTracker.inventoryUsers-1)
 Process{id:positioner;command:['hyprctl','eval',root.placementScript];onExited:code=>{if(code===0)GlassTracker.captureSnapshot();root.queuePlacement()}}
 ShelfRoundedSurface{anchors.fill:parent;opacity:presentation.progress;transform:Translate{x:(1-presentation.progress)*48}
  radius:28;antialiasing:true;color:'#ee0b0b0d'
  ShelfPanelMaterial{anchors.fill:parent;cornerRadius:28}
  Rectangle{anchors.fill:parent;gradient:Gradient{GradientStop{position:0;color:'#ff09090b'}GradientStop{position:.4;color:'#f009090b'}GradientStop{position:1;color:playerTint.surfaceColor;Behavior on color{ColorAnimation{duration:320}}}}}
  Flickable{id:playerScroll;objectName:'floating-player-scroll';anchors.fill:parent;anchors.margins:18;clip:true;contentWidth:width;contentHeight:Math.max(height,root.preferredHeight-36);boundsBehavior:Flickable.StopAtBounds
   ScrollBar.vertical:ShelfScrollBar{}
   ColumnLayout{width:Math.max(0,playerScroll.width-(playerScroll.contentHeight>playerScroll.height ? 16:0));height:playerScroll.contentHeight;spacing:12
   RowLayout{Layout.fillWidth:true;spacing:6
    Item{Layout.fillWidth:true;implicitHeight:24;MouseArea{anchors.fill:parent;onPressed:root.startSystemMove()}}
    ShelfButton{id:sizeButton;flat:true;icon:'notch/more-horizontal.svg';accessibleLabel:qsTr('Player size');onClicked:sizeMenu.toggleAt(sizeButton,0,sizeButton.height)}
    ShelfMenu{id:sizeMenu
     ShelfMenuItem{text:qsTr('Mini');onTriggered:IslandConfig.setStyle('floatingPlayerSize','mini')}
     ShelfMenuItem{text:qsTr('Player');onTriggered:IslandConfig.setStyle('floatingPlayerSize','player')}
     ShelfMenuItem{text:qsTr('Expanded');onTriggered:IslandConfig.setStyle('floatingPlayerSize','expanded')}
    }
    ShelfButton{objectName:'floating-player-close';flat:true;icon:'notch/x.svg';accessibleLabel:qsTr('Close player');onClicked:ShelfState.playerOpen=false}
   }
   ShelfMedia{id:player;visible:root.content==='player';Layout.fillWidth:true;Layout.fillHeight:true;portrait:!root.mini;showPopout:false;inlineActions:true
    onOpenQueue:root.content='queue'
    onOpenLyrics:root.content='lyrics'
    onOpenOutput:root.content='outputs'
   }
   QueueShelf{inlineActions:true;onRequestLyrics:root.content='lyrics';onRequestOutput:root.content='outputs';visible:root.content==='queue';Layout.fillWidth:true;Layout.fillHeight:true;onCloseQueue:root.content='player'}
   ColumnLayout{visible:root.content==='lyrics';Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
    ShelfButton{flat:true;icon:'notch/music.svg';text:qsTr('Now Playing');onClicked:root.content='player'}
    LyricsShelf{Layout.fillWidth:true;Layout.fillHeight:true}
   }
   ColumnLayout{visible:root.content==='outputs';Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
    ShelfButton{flat:true;icon:'notch/music.svg';text:qsTr('Now Playing');onClicked:root.content='player'}
    AudioShelf{Layout.fillWidth:true;Layout.fillHeight:true}
   }
   RowLayout{visible:root.content==='player';Layout.fillWidth:true;spacing:12
    ShelfButton{objectName:'floating-lyrics-button';flat:true;icon:'notch/lyrics.png';accessibleLabel:qsTr('Lyrics');onClicked:root.content='lyrics'}
    Item{Layout.fillWidth:true}
    Text{Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter;text:MprisState.identity;elide:Text.ElideRight;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
    Item{Layout.fillWidth:true}
    ShelfButton{flat:true;icon:'notch/more-horizontal.svg';accessibleLabel:qsTr('Playback options');onClicked:options.toggleAt(this,0,height)}
    ShelfMenu{id:options
     ShelfMenuItem{text:qsTr('Shuffle');checkable:true;checked:MprisState.shuffle;enabled:MprisState.shuffleSupported;onTriggered:MprisState.toggleShuffle()}
     ShelfMenuItem{text:qsTr('Repeat');checkable:true;checked:MprisState.loopActive;enabled:MprisState.loopSupported;onTriggered:MprisState.cycleLoop()}
     ShelfMenuItem{text:qsTr('Playing Next');onTriggered:root.content='queue'}
     ShelfMenuItem{text:qsTr('Lyrics');onTriggered:root.content='lyrics'}
    }
   }
  }
 }
 }
 Shortcut{sequence:'Escape';onActivated:{if(root.content!=='player')root.content='player';else ShelfState.playerOpen=false}}
}
