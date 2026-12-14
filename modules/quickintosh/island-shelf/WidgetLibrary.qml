import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets
import qs.components
import qs.services
import qs.rosa.services
Item {
 id:root
 signal openPage(int page)
 signal openWidget(string key)
 property int selectedSlot:0
 property string search:''
 property bool favoritesOnly:false
 readonly property var favoriteKeys:ShelfState.utilityPreferences.commandFavorites || []
 readonly property int columns:ShelfState.utilityPreferences.commandColumns || 7
 function favorite(key){const next=favoriteKeys.slice();const index=next.indexOf(key);if(index<0)next.push(key);else next.splice(index,1);ShelfState.send({action:'utilityPreferences',values:{commandFavorites:next}})}
 readonly property var launchers:[
  {key:'magnify',title:qsTr('Magnify'),icon:'eye',command:['quickintosh','ipc','call','capture','magnify']},
  {key:'textCapture',title:qsTr('Text Capture'),icon:'file-text',command:['quickintosh','ipc','call','capture','textCapture']},
  {key:'calculator',title:qsTr('Calculator'),icon:'calculator',widget:'calculator'},
  {key:'emoji',title:qsTr('Emoji Picker'),icon:'emoji-face',command:['quickintosh','ipc','call','emoji','openFromIsland']},
  {key:'spotlight',title:qsTr('Spotlight'),icon:'search',command:['quickintosh','ipc','call','rice','spotlight']},
  {key:'applications',title:qsTr('Applications'),icon:'applications-a',command:['quickintosh','ipc','call','rice','launchpad']},
  {key:'settings',title:qsTr('Settings'),icon:'settings',command:['quickintosh','ipc','call','rice','settings']}]
 // Hearts pin Command Center entries ahead of recency, preserving each group's
 // existing ordering. Home slots and the file tray keep their own ordering.
 readonly property var orderedWidgets:{const rows=ShelfState.orderWidgets(widgets.concat(launchers));const pinned=new Set(favoriteKeys);return rows.filter(w=>pinned.has(w.key)).concat(rows.filter(w=>!pinned.has(w.key)))}
 readonly property var visibleWidgets:orderedWidgets.filter(w=>(!favoritesOnly || ShelfState.editing || favoriteKeys.includes(w.key)) && (!search || w.title.toLocaleLowerCase().includes(search.toLocaleLowerCase())))
 readonly property var widgets:[
  {key:"keys",title:qsTr("License Keys"),icon:"key",page:13},
  {key:"openrouter",title:qsTr("OpenRouter Usage"),icon:'api-cloud-usage',page:13},
  {key:"aiStats",title:qsTr("Local AI Stats"),icon:'sparkles',page:13},
  {key:"plane",title:qsTr("Plane Tasks"),icon:"check-circle",page:13},
  {key:"stocks",title:qsTr("Watchlist"),icon:"chart",page:13},
  {key:"sales",title:qsTr("Sales"),icon:"basket",page:13},
  {key:"batteries",title:qsTr("Batteries"),icon:"battery-command",widget:"batteries"},
  {key:"translate",title:qsTr("Quick Translate"),icon:'translate-language',widget:"translate"},
  {key:'jobs',title:qsTr('Tasks & Agents'),icon:'command',page:13},
  {key:'queue',title:qsTr('Playing Next'),icon:'list',page:13},
  {key:'selection',title:qsTr('Selection Actions'),icon:'copy',page:13},
  {key:'ring',title:qsTr('Action Ring'),icon:'target',page:13},
  {key:'transcribe',title:qsTr('Voice Transcription'),icon:'mic',page:13},
  {key:'terminal',title:qsTr('Quick Terminal'),icon:'terminal',page:13},
  {key:'breather',title:qsTr('Break Reminders'),icon:'breather-wind',page:13},
  {key:'vault',title:qsTr('Obsidian Vault'),icon:'notes-vault',page:13},
  {key:'developer',title:qsTr('Developer Tools'),icon:'developer-code',page:13},
  {key:'teleprompter',title:qsTr('Teleprompter'),icon:'teleprompter-display',page:13},
  {key:'media',title:qsTr('Now Playing'),icon:'music',page:3},
  {key:'calendar',title:qsTr('Calendar'),icon:'calender',page:13},
  {key:'weather',title:qsTr('Weather'),icon:'cloud',page:1},
  {key:'focus',title:qsTr('Focus'),icon:'clock',page:13},
  {key:'notes',title:qsTr('Notes'),icon:'edit-3',page:13},
  {key:'performance',title:qsTr('System Stats'),icon:'cpu',page:2},
  {key:'files',title:qsTr('Files'),icon:'inbox',page:6},
  {key:'clipboard',title:qsTr('Clipboard'),icon:'clipboard',page:7},
  {key:'lyrics',title:qsTr('Lyrics'),icon:'lyrics',page:9},
  {key:'audio',title:qsTr('Audio Control'),icon:'volume-2',page:10},
  {key:'notifications',title:qsTr('Notifications'),icon:'bell',page:4},
  {key:'camera',title:qsTr('Camera'),icon:'camera',page:5},
  {key:'awake',title:qsTr('Stay Awake'),icon:'coffee',page:12},
  {key:'storage',title:qsTr('Storage'),icon:'hard-drive',page:14},
  {key:'activities',title:qsTr('Live Activities'),icon:'zap',page:11}]
 readonly property var homeKeys:['media','calendar','weather','focus','notes','performance','files','clipboard','audio','awake','breather','storage','camera','notifications',"keys","openrouter","aiStats","plane","stocks","sales"]
 function widget(key){return widgets.find(w=>w.key===key) || {title:qsTr('Add widget'),icon:'plus'}}
 function choose(item){ShelfState.useWidget(item.key);if(item.command){ShelfState.closeRequested();Quickshell.execDetached(item.command);return}if(ShelfState.editing)IslandConfig.setStyle('shelfSlot'+(selectedSlot+1),item.key);else if(item.widget || item.page===13)openWidget(item.widget || item.key);else if(Number.isInteger(item.page))openPage(item.page)}
 function swap(direction){const other=selectedSlot+direction;if(other<0 || other>3)return;const a=IslandConfig.s('shelfSlot'+(selectedSlot+1));IslandConfig.setStyle('shelfSlot'+(selectedSlot+1),IslandConfig.s('shelfSlot'+(other+1)));IslandConfig.setStyle('shelfSlot'+(other+1),a);selectedSlot=other}
 readonly property bool showMedia:!ShelfState.editing && width>=480
 readonly property bool live:visible && enabled && !!QsWindow.window?.visible
 SystemClock{id:clock;precision:SystemClock.Minutes;enabled:root.live && !ShelfState.editing}
 ColumnLayout{anchors.fill:parent;spacing:10
  RowLayout{Layout.fillWidth:true;spacing:10
   Text{visible:!root.showMedia || root.width>=740;Layout.fillWidth:!root.showMedia;text:qsTr('Command Center');color:'white';font.family:ShelfStyle.displayFamily;font.pixelSize:19;font.weight:Font.DemiBold;elide:Text.ElideRight}
   Rectangle {
    id:nowPlaying
    objectName:'command-now-playing'
    visible:root.showMedia
    Layout.fillWidth:true;implicitHeight:52;radius:17;color:'#19ffffff'
    readonly property bool watch:visible && root.live && MprisState.hasPlayer && MprisState.length>0
    property bool watching:false
    function updateWatch(){
     if(watching===watch)return
     watching=watch
     MprisState.watchPosition(watching)
    }
    onWatchChanged:updateWatch()
    Component.onCompleted:updateWatch()
    Component.onDestruction:if(watching)MprisState.watchPosition(false)
    RowLayout {
     anchors.fill:parent;anchors.leftMargin:8;anchors.rightMargin:9;spacing:4
     Item {
      Layout.fillWidth:true;Layout.fillHeight:true
      activeFocusOnTab:true
      Accessible.role:Accessible.Button
      Accessible.name:qsTr('Now Playing')
      Accessible.onPressAction:root.choose(root.widget('media'))
      Keys.onReturnPressed:root.choose(root.widget('media'))
      Keys.onSpacePressed:root.choose(root.widget('media'))
      Rectangle{anchors.fill:parent;color:'transparent';radius:12;border.width:parent.activeFocus ? 1:0;border.color:'#8fffffff'}
      ClippingRectangle {
       id:cover
       width:38;height:38;radius:10;color:'#20ffffff';anchors.verticalCenter:parent.verticalCenter
       Image{id:art;anchors.fill:parent;source:root.live && root.showMedia ? MprisState.expandedArtUrl:'';asynchronous:true;sourceSize:Qt.size(96,96);fillMode:Image.PreserveAspectCrop}
       ShelfIcon{anchors.centerIn:parent;visible:art.status!==Image.Ready;size:20;icon:'music'}
      }
      Column {
       anchors.left:cover.right;anchors.leftMargin:10;anchors.right:parent.right;anchors.rightMargin:6;anchors.verticalCenter:parent.verticalCenter
       spacing:2
       Text{objectName:'command-track';width:parent.width;text:MprisState.trackTitle || MprisState.identity || qsTr('Nothing playing');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:14;font.weight:Font.DemiBold;elide:Text.ElideRight;textFormat:Text.PlainText}
       Text{width:parent.width;visible:!!text;text:MprisState.trackArtist || (MprisState.trackTitle ? MprisState.identity:'');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12;elide:Text.ElideRight;textFormat:Text.PlainText}
       Rectangle{visible:nowPlaying.watch;width:parent.width;height:3;radius:1.5;color:'#33ffffff'
        Rectangle{height:parent.height;radius:parent.radius;width:parent.width*Math.max(0,Math.min(1,MprisState.position/Math.max(1,MprisState.length)));color:'#e6ffffff'}
       }
      }
      MouseArea{anchors.fill:parent;cursorShape:Qt.PointingHandCursor;onClicked:root.choose(root.widget('media'))}
     }
     ShelfButton{objectName:'command-previous';icon:'backward';flat:true;accessibleLabel:qsTr('Previous track');enabled:MprisState.canGoPrevious;onClicked:MprisState.previous()}
     ShelfButton{objectName:'command-play';icon:MprisState.isPlaying ? 'pause':'play';iconSize:19;accessibleLabel:MprisState.isPlaying ? qsTr('Pause'):qsTr('Play');enabled:MprisState.canTogglePlaying;onClicked:MprisState.togglePlaying()}
     ShelfButton{objectName:'command-next';icon:'forward';flat:true;accessibleLabel:qsTr('Next track');enabled:MprisState.canGoNext;onClicked:MprisState.next()}
    }
   }
   Rectangle {
    objectName:'command-clock'
    visible:!ShelfState.editing
    implicitWidth:root.width>=650 ? 152:94;implicitHeight:52;radius:17
    color:dateMouse.containsMouse ? ShelfStyle.surfaceHover:'#19ffffff'
    activeFocusOnTab:true;border.width:activeFocus ? 1:0;border.color:'#8fffffff'
    Accessible.role:Accessible.Button;Accessible.name:qsTr('Calendar')
    Accessible.onPressAction:root.choose(root.widget('calendar'))
    Keys.onReturnPressed:root.choose(root.widget('calendar'))
    Keys.onSpacePressed:root.choose(root.widget('calendar'))
    Column {
     anchors.centerIn:parent;spacing:1
     Text{anchors.horizontalCenter:parent.horizontalCenter;text:Qt.formatDateTime(clock.date,'HH:mm');font.family:ShelfStyle.displayFamily;font.features:({tnum:1});font.pixelSize:18;font.weight:Font.DemiBold;color:ShelfStyle.primary}
     Text{anchors.horizontalCenter:parent.horizontalCenter;text:Qt.formatDateTime(clock.date,root.width>=650 ? 'ddd, d MMM':'d MMM');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
    }
    MouseArea{id:dateMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:root.choose(root.widget('calendar'))}
   }
   ShelfButton{visible:!ShelfState.editing;flat:true;icon:'notch/edit-3.svg';accessibleLabel:qsTr('Edit Home');onClicked:ShelfState.beginEditing()}
   ShelfButton{visible:ShelfState.editing;text:qsTr('Done');selected:true;onClicked:{ShelfState.editing=false;root.openPage(0)}}
  }
  RowLayout{visible:!ShelfState.editing;Layout.fillWidth:true;spacing:8
   TextField{Layout.fillWidth:true;placeholderText:qsTr('Find a control or widget');placeholderTextColor:'#9999a3';text:root.search;onTextEdited:root.search=text;color:'white';font.family:ShelfStyle.textFamily;font.pixelSize:13;leftPadding:12;background:Rectangle{radius:12;color:'#14ffffff';border.color:'#20ffffff'}}
   ShelfButton{flat:true;text:qsTr('Favorites');selected:root.favoritesOnly;onClicked:root.favoritesOnly=!root.favoritesOnly}
   ShelfChoice{Layout.preferredWidth:124;model:[qsTr('Compact'),qsTr('Comfortable'),qsTr('Spacious')];currentIndex:root.columns===7 ? 0:root.columns===5 ? 1:2;onActivated:ShelfState.send({action:'utilityPreferences',values:{commandColumns:[7,5,4][currentIndex]}})}
  }
  GridView{id:grid;objectName:'command-grid';Layout.fillWidth:true;Layout.fillHeight:true;clip:true;boundsBehavior:Flickable.StopAtBounds;reuseItems:true;cellWidth:Math.floor(Math.max(0,width-16)/Math.max(1,Math.min(root.columns,Math.floor(width/126))));cellHeight:100
   readonly property real fadeZone:Math.max(1,Math.min(32,height*.2))
   readonly property real fadeLeading:Math.max(0,Math.min(1,(contentY-originY)/fadeZone))
   readonly property real fadeTrailing:Math.max(0,Math.min(1,(contentHeight-height-(contentY-originY))/fadeZone))
   layer.enabled:visible && contentHeight>height+.5
   layer.smooth:true
   layer.effect:ShaderEffect{
    property var source
    property vector2d surfaceSize:Qt.vector2d(grid.width,grid.height)
    property real fadeLeft:grid.fadeLeading
    property real fadeRight:grid.fadeTrailing
    property real vertical:1
    fragmentShader:Qt.resolvedUrl('shaders/scroll-edge.frag.qsb')
   }
   model:root.visibleWidgets
   ScrollBar.vertical:ShelfScrollBar{}
   delegate:Item{required property var modelData;objectName:'command-tile-'+modelData.key;width:grid.cellWidth;height:grid.cellHeight;activeFocusOnTab:true
    Keys.onSpacePressed:root.choose(modelData)
    Keys.onReturnPressed:root.choose(modelData)
    Keys.onEnterPressed:root.choose(modelData)
    Rectangle{id:tileBadge;objectName:'command-icon-badge';anchors.horizontalCenter:parent.horizontalCenter;y:3;width:54;height:54;radius:17;color:tileMouse.pressed ? '#42ffffff':tileMouse.containsMouse ? '#24ffffff':'#0dffffff';border.width:parent.activeFocus ? 2:1;border.color:parent.activeFocus ? '#8fffffff':'#1cffffff'
     ShelfIcon{anchors.centerIn:parent;size:29;Layout.preferredWidth:29;Layout.preferredHeight:29;icon:'notch/'+modelData.icon+'.svg';color:'white'}
    }
    Text{anchors.left:parent.left;anchors.right:parent.right;y:68;text:modelData.title;horizontalAlignment:Text.AlignHCenter;font.family:ShelfStyle.textFamily;font.pixelSize:12;color:'#d7d7dc';elide:Text.ElideRight}
    MouseArea{id:tileMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;acceptedButtons:Qt.LeftButton | Qt.RightButton;onClicked:mouse=>{if(mouse.button===Qt.RightButton)root.favorite(modelData.key);else root.choose(modelData)}}
    ShelfIcon{objectName:'command-favorite-badge';visible:root.favoriteKeys.includes(modelData.key);anchors.right:tileBadge.right;anchors.bottom:tileBadge.bottom;anchors.rightMargin:-2;anchors.bottomMargin:-2;icon:'heart';color:'#ffd166';size:11}
    Accessible.role:Accessible.Button;Accessible.name:modelData.title;Accessible.onPressAction:root.choose(modelData)
   }
  }
 }
}
