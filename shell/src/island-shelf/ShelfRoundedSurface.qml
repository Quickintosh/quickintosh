import QtQuick
import QtQuick.Window
// One analytic alpha contour for the background, border and all child content.
// The coverage mask stays at device resolution; no full-panel supersampling.
Item {
 id:root
 property bool smoothTopCorners:false
 property real radius:0
 property real topLeftRadius:radius
 property real topRightRadius:radius
 property real bottomRightRadius:radius
 property real bottomLeftRadius:radius
 property color color:'transparent'
 property bool antialiasing:true
 property bool contentUnderBorder:false
 property bool contentInsideBorder:!contentUnderBorder
 readonly property alias border:metrics.border
 readonly property alias contentItem:content
 default property alias data:content.data
 property alias children:content.children
 Rectangle{id:metrics;visible:false;border.width:0;border.color:'transparent'}
 Item{id:container;anchors.fill:root
  Item{id:content;anchors.fill:parent;anchors.margins:root.contentInsideBorder ? root.border.width:0}
 }
 // An explicit source viewport keeps a resized panel from sampling the
 // previous frame's height or child overhang during the island morph.
 ShaderEffectSource{id:texture;sourceItem:container;hideSource:true;smooth:true;live:true
  sourceRect:Qt.rect(0,0,root.width,root.height)
  textureSize:Qt.size(Math.max(1,Math.ceil(root.width*Math.max(1,root.Window.window?.screen?.devicePixelRatio || 1))),Math.max(1,Math.ceil(root.height*Math.max(1,root.Window.window?.screen?.devicePixelRatio || 1))))
 }
 ShaderEffect {
  anchors.fill:root
  property var contentTexture:texture
  property vector2d surfaceSize:Qt.vector2d(root.width,root.height)
  property vector4d cornerRadii:Qt.vector4d(root.topLeftRadius,root.topRightRadius,root.bottomRightRadius,root.bottomLeftRadius)
  property color backgroundColor:root.color
  property color borderColor:root.border.color
  property real borderWidth:root.border.width
  property real smoothTop:root.smoothTopCorners ? 1:0
  fragmentShader:Qt.resolvedUrl('shaders/smooth-surface.frag.qsb')
 }
}
