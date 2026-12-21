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
    if(west)item.resizeX=Math.max(WidgetState.widgetLeft,Math.min(right-100,root.startX+dx))
    if(north)item.resizeY=Math.max(0,Math.min(bottom-72,root.startY+dy))
    item.resizeWidth=east ? Math.max(100,Math.min(root.stage.width-root.startX,root.startWidth+dx)):right-item.resizeX
    item.resizeHeight=south ? Math.max(72,Math.min(root.stage.height-root.startY,root.startHeight+dy)):bottom-item.resizeY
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
