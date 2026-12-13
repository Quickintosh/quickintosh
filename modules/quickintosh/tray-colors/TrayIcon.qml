import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Widgets
import qs.services
Item {
 id:root
 property url source
 property color foreground:TopBarStyle.colorFor(QsWindow.window?.screen,'right')
 readonly property bool monochrome:probe.monochrome
 readonly property bool recolored:monochrome && (foreground.r*.2126+foreground.g*.7152+foreground.b*.0722>.5 ? probe.luminance<.78 : probe.luminance>.22)
 IconImage {
  id:picture
  anchors.fill:parent
  source:root.source
  // StatusNotifier's provider already rasterizes/rescales at sourceSize.
  // Request the final device size: oversampling a small app pixmap and then
  // minifying it again blurs holes and makes neutral symbols look heavier.
  backer.sourceSize:Qt.size(Math.max(1,Math.ceil(actualSize*Screen.devicePixelRatio)),
                           Math.max(1,Math.ceil(actualSize*Screen.devicePixelRatio)))
  backer.smooth:true
  mipmap:true
  layer.enabled:root.recolored
  layer.smooth:true
  layer.textureSize:Qt.size(Math.max(1,Math.ceil(width*Screen.devicePixelRatio)),
                            Math.max(1,Math.ceil(height*Screen.devicePixelRatio)))
  layer.effect:ShaderEffect {
   property var source
   property color tint:root.foreground
   fragmentShader:Quickshell.shellDir+'/components/tray-tint.frag.qsb'
  }
 }
 // Analyze each new icon once, at icon-sized resolution. Recoloring the bar
 // itself never rereads pixels, and colored application artwork is preserved.
 Canvas {
  id:probe;width:32;height:32;opacity:0
  property bool monochrome:false
  property real luminance:0
  property string loaded:''
  function reload(){
   const next=String(root.source)
   if(loaded===next)return
   if(loaded)unloadImage(loaded)
   loaded=next;monochrome=false
   if(loaded){loadImage(loaded,Qt.size(32,32));if(isImageLoaded(loaded))requestPaint()}
  }
  Component.onCompleted:reload()
  Connections{target:root;function onSourceChanged(){probe.reload()}}
  onImageLoaded:requestPaint()
  onPaint:{
   if(!loaded || !isImageLoaded(loaded))return
   const ctx=getContext('2d');ctx.clearRect(0,0,width,height);ctx.drawImage(loaded,0,0,width,height)
   const pixels=ctx.getImageData(0,0,width,height).data
   let visible=0,colored=0,neutralWeight=0,light=0
   let minX=32,minY=32,maxX=-1,maxY=-1
   for(let i=0;i<pixels.length;i+=4){
    if(pixels[i+3]<40)continue
    visible++
    const hi=Math.max(pixels[i],pixels[i+1],pixels[i+2]),lo=Math.min(pixels[i],pixels[i+1],pixels[i+2])
    if(hi-lo>24 && (hi-lo)/Math.max(1,hi)>.16){
     colored++;const x=(i/4)%32,y=Math.floor(i/128)
     minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y)
    }else{const weight=pixels[i+3]/255;neutralWeight+=weight;light+=(pixels[i]*.2126+pixels[i+1]*.7152+pixels[i+2]*.0722)/255*weight}
   }
   // A compact colored corner badge does not change the neutral symbol.
   const badge=colored<=visible*.25 && maxX-minX<17 && maxY-minY<17 && (minX>=16 || maxX<16) && (minY>=16 || maxY<16)
   luminance=neutralWeight>0?light/neutralWeight:0
   monochrome=visible>0 && (colored<=Math.max(1,visible*.008) || badge)
  }
 }
}
