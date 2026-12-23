import qs.startup as Startup
import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.components
import qs.components.glass
import "RingGeometry.js" as Geometry

PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

 id: win
 visible: ShelfState.ringOpen && !IslandBus.locked
 screen: Quickshell.screens.find(s=>ShelfState.ringPosition.x>=s.x && ShelfState.ringPosition.x<s.x+s.width && ShelfState.ringPosition.y>=s.y && ShelfState.ringPosition.y<s.y+s.height) || Quickshell.screens[0]
 readonly property int count: ShelfState.utilityPreferences.ringCount || 1
 readonly property int diameter: 328 + (count-1)*172
 implicitWidth: Math.min(diameter,screen.width-8,screen.height-8)
 implicitHeight: implicitWidth
 color: 'transparent'
 exclusionMode: ExclusionMode.Ignore
 anchors { left:true; top:true }
 margins.left: Math.round(Math.max(4,Math.min(screen.width-width-4,ShelfState.ringPosition.x-screen.x-width/2)))
 margins.top: Math.round(Math.max(4,Math.min(screen.height-height-4,ShelfState.ringPosition.y-screen.y-height/2)))
 WlrLayershell.namespace: 'quickintosh-action-ring'
 WlrLayershell.layer: WlrLayer.Overlay
 WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
 mask: Region { item:disc; radius:disc.width/2 }
 onVisibleChanged: if(visible) {
  disc.opacity=0
  intro.restart()
  disc.forceActiveFocus()
 }
 ParallelAnimation {
  id:intro
  NumberAnimation { target:disc;property:'opacity';from:0;to:1;duration:115;easing.type:Easing.OutCubic }
  NumberAnimation { target:wheel;property:'reveal';from:0.84;to:1;duration:190;easing.type:Easing.OutBack;easing.overshoot:0.65 }
 }
 Item {
  id:disc
  anchors.fill:parent
  focus:true
  Keys.onEscapePressed:ShelfState.dismissRing()
  Keys.onPressed:event=>{
   if(event.key===Qt.Key_Return || event.key===Qt.Key_Enter)ShelfState.activateRing(ShelfState.ringSelected)
   else if([Qt.Key_Left,Qt.Key_Right,Qt.Key_Down,Qt.Key_Up].includes(event.key)){
    const n=win.count*6
    const delta=event.key===Qt.Key_Right ? 1:event.key===Qt.Key_Left ? -1:event.key===Qt.Key_Up ? -6:6
    ShelfState.ringSelected=ShelfState.ringSelected<0 ? 0:(ShelfState.ringSelected+delta+n)%n
    ShelfState.ringArmed=true
   } else return
   event.accepted=true
  }
  LiquidGlassBackdrop {
   id:backdrop;element:'menus';ready:win.visible && MenuBarMetrics.blurMenus;instantReveal:true
   wallpaperPath:GlassWallpaper.path;screenSize:Qt.size(win.screen.width,win.screen.height)
   monitorName:win.screen.name;windowPosition:Qt.point(win.margins.left,win.margins.top)
   captureWindows:ShellConfig.options.glass.captureWindows
   captureInterval:ShellConfig.options.glass.captureIntervalMs;blurRadius:22
  }
  Item {
   id:wheel
   property real reveal:1
   width:win.diameter;height:width;anchors.centerIn:parent
   scale:reveal*disc.width/width
   PrismSurface {
    anchors.fill:parent;backdrop:backdrop.ready ? backdrop:null
    cornerRadius:width/2;autoDarken:false;materialOpacity:1;centerOpacity:1
   }
   Rectangle {
    anchors.fill:parent;radius:width/2
    color:backdrop.captureSettled ? MenuBarMetrics.material(false, false):MenuBarMetrics.darkPopupFill
    border.color:'#32ffffff'
   }
   Repeater {
    model:win.visible ? win.count*6:0
    delegate:Item {
     id:slot
     required property int index
     readonly property int band: Math.floor(index/6)
     readonly property real angle: (index%6)*60
     readonly property real orbit: 110+86*band
     readonly property bool active: ShelfState.ringSelected===index
     readonly property var action: ShelfState.ringAction(index)
     readonly property color ink: active ? '#1b1b23':'#d9ffffff'
     anchors.centerIn:parent
     rotation:angle
     Shape {
      preferredRendererType:Shape.CurveRenderer
      ShapePath {
       strokeWidth:-1
       fillColor:slot.active ? (pointer.pressed ? '#ffffffff':'#e8f8f8ff'):'#1cffffff'
       Behavior on fillColor {ColorAnimation{duration:80}}
       PathSvg {path:Geometry.sector(63+slot.band*86+(slot.band ? 9:0),154+slot.band*86)}
      }
     }
     Item {
      width:slot.band===0 ? 88:124;height:48
      x:-width/2;y:-slot.orbit-height/2;rotation:-slot.angle
      Accessible.role:Accessible.Button;Accessible.name:slot.action.title
      Accessible.onPressAction:ShelfState.activateRing(slot.index)
      Loader {
       anchors.horizontalCenter:parent.horizontalCenter
       sourceComponent:slot.action.vector ? captureIcon:standardIcon
       Component { id:captureIcon
        CFVI {size:24;icon:Quickshell.shellPath(slot.action.vector || '');color:slot.ink}
       }
       Component { id:standardIcon
        ShelfIcon {size:21;icon:'notch/'+slot.action.icon+'.svg';color:slot.ink;forceTint:true}
       }
      }
      Text {
       anchors.top:parent.top;anchors.topMargin:27;width:parent.width
       text:slot.action.title;color:slot.ink;horizontalAlignment:Text.AlignHCenter
       textFormat:Text.PlainText;font.family:ShelfStyle.textFamily;font.pixelSize:11
       font.weight:Font.DemiBold;elide:Text.ElideRight
      }
     }
    }
   }
   Rectangle {
    id:badge
    anchors.centerIn:parent;radius:height/2;height:28
    width:Math.min(116,Math.max(44,caption.implicitWidth+26))
    color:'#c64557f0';border.color:'#42ffffff'
    visible:ShelfState.ringSelected>=0
    Text {
     id:caption;anchors.centerIn:parent;width:parent.width-14
     text:badge.visible ? ShelfState.ringAction(ShelfState.ringSelected).title:''
     textFormat:Text.PlainText;color:'white';font.family:ShelfStyle.textFamily
     font.pixelSize:12;font.weight:Font.DemiBold;horizontalAlignment:Text.AlignHCenter
     fontSizeMode:Text.HorizontalFit;minimumPixelSize:9;elide:Text.ElideRight
    }
   }
  }
  MouseArea {
   id:pointer;anchors.fill:parent;hoverEnabled:true
   acceptedButtons:Qt.LeftButton | Qt.RightButton
   cursorShape:ShelfState.ringSelected>=0 ? Qt.PointingHandCursor:Qt.ArrowCursor
   function hit(x,y){
    const ratio=win.diameter/width
    return Geometry.hit((x-width/2)*ratio,(y-height/2)*ratio,win.count)
   }
   onPositionChanged:m=>{
    const dx=win.screen.x+win.margins.left+m.x-ShelfState.ringPosition.x
    const dy=win.screen.y+win.margins.top+m.y-ShelfState.ringPosition.y
    if(dx*dx+dy*dy>36)ShelfState.ringArmed=true
    if(ShelfState.ringArmed)ShelfState.ringSelected=hit(m.x,m.y)
   }
   onExited:ShelfState.ringSelected=-1
   onClicked:m=>ShelfState.activateRing(m.button===Qt.LeftButton ? hit(m.x,m.y):-1)
  }
 }
 Timer{interval:60000;running:win.visible;onTriggered:ShelfState.dismissRing()}
}
