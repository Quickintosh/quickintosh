import QtQuick
import qs.services
Item {
 id:root
 z:1000
 required property var slot
 required property var stage
 visible:WidgetState.galleryZone==='desktop' || WidgetState.resizingId===slot.spec.id || root.active
 property bool active:false
 property point startPoint
 property real startX:0
 property real startY:0
 property real startWidth:0
 property real startHeight:0
 signal finished()
 function cancel(){root.slot.resizing=false;root.active=false}
 Connections{
  target:WidgetState
  function onResizingIdChanged(){if(root.active && WidgetState.resizingId!==root.slot.spec.id && WidgetState.galleryZone!=='desktop')root.cancel()}
  function onGalleryZoneChanged(){if(root.active && WidgetState.resizingId!==root.slot.spec.id && WidgetState.galleryZone!=='desktop')root.cancel()}
 }
 Repeater {
  model:['n','s','w','e','nw','ne','sw','se']
  delegate:MouseArea {
   id:handle
   required property string modelData
   readonly property bool west:modelData.includes('w')
   readonly property bool east:modelData.includes('e')
   readonly property bool north:modelData.includes('n')
   readonly property bool south:modelData.includes('s')
   readonly property int grip:modelData.length===2 ? 16:8
   objectName:'widget-edge-'+modelData
   x:west ? 0:east ? root.width-width:16
   y:north ? 0:south ? root.height-height:16
   width:west || east ? grip:root.width-32
   height:north || south ? grip:root.height-32
   preventStealing:true
   hoverEnabled:true
   cursorShape:modelData.length===2 ? (west===north ? Qt.SizeFDiagCursor:Qt.SizeBDiagCursor)
              : west || east ? Qt.SizeHorCursor:Qt.SizeVerCursor
   onPressed:mouse=>{
    root.startPoint=mapToItem(root.stage,mouse.x,mouse.y)
    const item=root.slot
    root.startX=item.resizeX=item.x
    root.startY=item.resizeY=item.y
    root.startWidth=item.resizeWidth=item.width
    root.startHeight=item.resizeHeight=item.height
    item.resizing=true
    root.active=true
   }
   onPositionChanged:mouse=>{
    if(!pressed || !root.active)return
    const p=mapToItem(root.stage,mouse.x,mouse.y)
    const dx=Math.round(p.x-root.startPoint.x),dy=Math.round(p.y-root.startPoint.y)
    const right=root.startX+root.startWidth,bottom=root.startY+root.startHeight
    const item=root.slot
    const limits=WidgetState.resizeLimits(item.spec)
    const d=WidgetState.boundedSize(limits,
        root.startWidth+(west ? -dx:east ? dx:0),
        root.startHeight+(north ? -dy:south ? dy:0))
    const w=Math.min(d.w,west ? right-WidgetState.widgetLeft:root.stage.width-root.startX)
    const h=Math.min(d.h,north ? bottom:root.stage.height-root.startY)
    const x=west ? right-w:root.startX, y=north ? bottom-h:root.startY
    const free=item.spec.freePosition || (mouse.modifiers & Qt.ControlModifier && WidgetState.allowCtrlFreePlacement)
    if(!free && WidgetState.collides(WidgetState.desktop,item.spec.id,x,y,w,h))return
    item.resizeX=x
    item.resizeY=y
    item.resizeWidth=w
    item.resizeHeight=h
   }
   onReleased:mouse=>{
    if(!root.active)return
    const item=root.slot,id=item.spec.id
    WidgetState.resizeWidgetTo(id,item.resizeWidth,item.resizeHeight,!!(mouse.modifiers & Qt.ControlModifier),item.resizeX,item.resizeY)
    root.cancel()
    if(WidgetState.resizingId===id)WidgetState.resizingId=""
    root.finished()
   }
   onCanceled:{root.cancel();if(WidgetState.resizingId===root.slot.spec.id)WidgetState.resizingId=""}
  }
 }
 Rectangle{anchors.fill:parent;anchors.margins:-1;radius:22;color:'transparent';border.width:1;border.color:Theme.accent;z:-1}
}
