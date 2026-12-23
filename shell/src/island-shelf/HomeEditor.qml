import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import qs.services
import qs.rosa.services
Item {
 id:root
 objectName:'shelf-home-editor'
 property alias contextMenu:menu
 signal openPage(int page)
 property var savedSlots:[]
 property var savedWeights:[]
 readonly property var catalog:ShelfState.orderWidgets([{key:"keys",label:I18n.tr("License Keys"),icon:"key"},{key:"openrouter",label:I18n.tr("OpenRouter Usage"),icon:'api-cloud-usage'},{key:"aiStats",label:I18n.tr("Local AI Stats"),icon:'sparkles'},{key:"plane",label:I18n.tr("Plane Tasks"),icon:"check-circle"},{key:"stocks",label:I18n.tr("Watchlist"),icon:"chart"},{key:"sales",label:I18n.tr("Sales"),icon:"basket"},{key:'weather',label:I18n.tr('Weather'),icon:'cloud'},{key:'media',label:I18n.tr('Now Playing'),icon:'music'},{key:'focus',label:I18n.tr('Pomodoro'),icon:'clock'},{key:'calendar',label:I18n.tr('Calendar'),icon:'calendar'},{key:'notes',label:I18n.tr('Notes'),icon:'edit-3'},{key:'vault',label:I18n.tr('Obsidian'),icon:'notes-vault'},{key:'performance',label:I18n.tr('System Stats'),icon:'cpu'},{key:'files',label:I18n.tr('Files'),icon:'inbox'},{key:'clipboard',label:I18n.tr('Clipboard'),icon:'clipboard'},{key:'audio',label:I18n.tr('Audio'),icon:'volume-2'},{key:'awake',label:I18n.tr('Stay Awake'),icon:'coffee'},{key:'breather',label:I18n.tr('Break Reminders'),icon:'breather-wind'},{key:'storage',label:I18n.tr('Storage'),icon:'hard-drive'},{key:'camera',label:I18n.tr('Camera'),icon:'camera'},{key:'notifications',label:I18n.tr('Notifications'),icon:'bell'}])
 function snapshot(){savedSlots=[1,2,3,4].map(i=>IslandConfig.s('shelfSlot'+i));savedWeights=[1,2,3,4].map(i=>IslandConfig.s('shelfWeight'+i))}
 function choose(key){ShelfState.useWidget(key);const slots=[1,2,3,4].map(i=>IslandConfig.s('shelfSlot'+i));const existing=slots.indexOf(key);if(existing>=0)IslandConfig.setStyle('shelfSlot'+(existing+1),'none');else {const empty=slots.indexOf('none');IslandConfig.setStyle('shelfSlot'+(empty>=0 ? empty+1:4),key)}}
 Component.onCompleted:if(ShelfState.editing)snapshot()
 Connections{target:ShelfState;function onEditingChanged(){if(ShelfState.editing)root.snapshot()}}
 ColumnLayout{anchors.fill:parent;spacing:ShelfState.editing ? 14:2
  Item{id:homeToolbar;objectName:'home-toolbar';visible:!ShelfState.editing;Layout.fillWidth:true;Layout.preferredHeight:26}
  ShelfHome{Layout.fillWidth:true;Layout.fillHeight:true;onOpenPage:page=>root.openPage(page)}
  RowLayout{visible:ShelfState.editing;Layout.fillWidth:true;spacing:8
   Flickable{id:catalogViewport;objectName:'home-catalog-scroll';Layout.fillWidth:true;Layout.preferredHeight:72;contentWidth:catalogRow.implicitWidth;contentHeight:height;clip:true;boundsBehavior:Flickable.StopAtBounds
    layer.enabled:visible && contentWidth>width
    layer.smooth:true
    layer.effect:ShaderEffect{
     property var source
     property vector2d surfaceSize:Qt.vector2d(catalogViewport.width,catalogViewport.height)
     property real vertical:0
     property real fadeLeft:Math.max(0,Math.min(1,(catalogViewport.contentX-catalogViewport.originX)/Math.max(1,Math.min(32,catalogViewport.width*.2))))
     property real fadeRight:Math.max(0,Math.min(1,(catalogViewport.contentWidth-catalogViewport.width-(catalogViewport.contentX-catalogViewport.originX))/Math.max(1,Math.min(32,catalogViewport.width*.2))))
     fragmentShader:Qt.resolvedUrl('shaders/scroll-edge.frag.qsb')
    }
    ScrollBar.horizontal:ShelfScrollBar{}
    WheelHandler{target:null;acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad;onWheel:event=>{
     const pixel=Math.abs(event.pixelDelta.x)>Math.abs(event.pixelDelta.y) ? event.pixelDelta.x:event.pixelDelta.y
     const angle=Math.abs(event.angleDelta.x)>Math.abs(event.angleDelta.y) ? event.angleDelta.x:event.angleDelta.y
     const delta=pixel || angle*.6
     if(catalogViewport.contentWidth>catalogViewport.width && delta){catalogViewport.contentX=Math.max(0,Math.min(catalogViewport.contentWidth-catalogViewport.width,catalogViewport.contentX-delta));event.accepted=true}else event.accepted=false
    }}
    RowLayout{id:catalogRow;spacing:6
     Repeater{model:root.catalog
      delegate:ColumnLayout{required property var modelData;spacing:5
       ShelfButton{objectName:'home-choice-'+modelData.key;accessibleLabel:modelData.label;Layout.alignment:Qt.AlignHCenter;implicitWidth:46;implicitHeight:46;icon:'notch/'+modelData.icon+'.svg';iconSize:25;selected:[1,2,3,4].some(i=>IslandConfig.s('shelfSlot'+i)===modelData.key);onClicked:root.choose(modelData.key)
        DragHandler{id:catalogDrag;target:dragProxy;onActiveChanged:if(active)ShelfState.interaction(true);else{dragProxy.Drag.drop();ShelfState.interaction(false)}}
        Item{id:dragProxy;property string widgetKey:modelData.key;Drag.source:dragProxy;Drag.keys:['application/x-quickintosh-widget'];Drag.active:catalogDrag.active;Drag.dragType:Drag.Internal;Drag.supportedActions:Qt.CopyAction;Drag.mimeData:({'application/x-quickintosh-widget':modelData.key});Drag.onDragFinished:{x=0;y=0}}
       }
       Text{Layout.preferredWidth:62;text:modelData.label;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:10;elide:Text.ElideRight;horizontalAlignment:Text.AlignHCenter}
      }
     }
    }
   }
   ShelfButton{objectName:'home-cancel';Layout.alignment:Qt.AlignTop;Layout.topMargin:4;implicitWidth:38;implicitHeight:38;icon:'notch/x.svg';accessibleLabel:I18n.tr('Cancel customization');onClicked:{root.savedSlots.forEach((key,i)=>IslandConfig.setStyle('shelfSlot'+(i+1),key));root.savedWeights.forEach((value,i)=>IslandConfig.setStyle('shelfWeight'+(i+1),value));ShelfState.editing=false}}
   ShelfButton{objectName:'home-done';Layout.alignment:Qt.AlignTop;Layout.topMargin:4;implicitWidth:38;implicitHeight:38;icon:'notch/check.svg';selected:true;selectedColor:'#0a84ff';accessibleLabel:I18n.tr('Finish customization');onClicked:ShelfState.editing=false}
  }
 }
 ShelfButton{id:optionsButton;parent:homeToolbar;objectName:'home-options';color:'transparent';border.width:0;visible:!ShelfState.editing;anchors.right:parent.right;anchors.top:parent.top;implicitWidth:26;implicitHeight:26;opacity:.65;icon:'notch/more-horizontal.svg';accessibleLabel:I18n.tr('Home options');onClicked:menu.toggleAt(optionsButton,optionsButton.width-menu.width,optionsButton.height+4)}
 ShelfMenu{id:menu;prewarm:true
  ShelfMenuItem{symbol:'notch/layout.svg';text:I18n.tr('Customize Home');onTriggered:ShelfState.editing=true}
  ShelfMenu{id:sourcesMenu;title:I18n.tr('Source')
   Instantiator{model:MprisState.players
    delegate:ShelfMenuItem{required property var modelData;symbol:'notch/music.svg';checkable:true;checked:MprisState.activePlayer===modelData;text:modelData.identity || I18n.tr('Media player');onTriggered:MprisState.selectPlayer(modelData)}
    onObjectAdded:(index,object)=>sourcesMenu.insertItem(index,object)
    onObjectRemoved:(index,object)=>sourcesMenu.removeItem(object)
   }
   ShelfMenuSeparator{}
   ShelfMenuItem{symbol:'notch/sliders.svg';text:I18n.tr('App volumes');onTriggered:ShelfState.reveal(10)}
  }
  ShelfMenuSeparator{}
  ShelfMenuItem{symbol:'notch/grid.svg';text:I18n.tr('Open Command Center');onTriggered:ShelfState.reveal(8)}
  ShelfMenuItem{symbol:'notch/settings.svg';text:I18n.tr('Open Settings');onTriggered:SettingsLauncher.open('')}
 }
}
