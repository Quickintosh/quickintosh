import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import qs.services

// The bar stays rectangular. Inverse quarter-circles extend below its edges,
// masking the desktop around the rounded top corners of a maximized window.
Item {
 id:root
 property bool fullscreen:false
 property bool overviewVisible:false
 readonly property var cfg:ShellConfig.options.topbar
 readonly property real cornerRadius:ShellConfig.options.edges.roundMenuBackground && !(fullscreen && ShellConfig.options.edges.hideCornersFullscreen) ? ShellConfig.options.edges.menuCornerRadius:0
 readonly property bool liquid:cfg.liquidGlassEnabled
 readonly property color tint:Theme.plainSurfaces ? Theme.window : Theme.glassTintFor("menubar")
 readonly property color paint:cfg.backgroundEnabled ? cfg.backgroundColor:'#000000'
 readonly property real paintOpacity:cfg.backgroundEnabled ? cfg.backgroundOpacity:0
 // Keep a minimal alpha footprint for the compositor's contour mask even
 // when the color tint is transparent. Never fade the entire material away.
 readonly property color surfacePaint:liquid ? Qt.rgba(tint.r,tint.g,tint.b,Math.max(.004,tint.a)) : Qt.rgba(paint.r,paint.g,paint.b,Math.max(paint.a*paintOpacity,cfg.blurEnabled ? 0.02:0))
 visible:(liquid || cfg.backgroundEnabled || cfg.blurEnabled) && root.y+root.height>0
 opacity:root.overviewVisible ? 0 : 1
 Behavior on opacity { NumberAnimation { duration: ShellMotion.duration(180); easing.type: Easing.OutCubic } }
 // Match only edge-maximized clients to the cutout radius. A named rule restores
 // their normal decoration automatically when the maximize tag is removed.
 readonly property bool matchCorners:ShellConfig.options.edges.roundMenuBackground && (liquid || cfg.backgroundEnabled || cfg.blurEnabled)
 readonly property int matchingRadius:ShellConfig.options.edges.menuCornerRadius
 property bool initialized:false
 property bool pendingRule:false
 function scheduleRule(){if(initialized)cornerRuleDelay.restart()}
 onMatchCornersChanged:scheduleRule()
 onMatchingRadiusChanged:scheduleRule()
 Component.onCompleted:{initialized=true;scheduleRule()}
 Connections{target:Hyprland;function onRawEvent(event){if(event.name==='configreloaded')root.scheduleRule()}}
 Timer{id:cornerRuleDelay;interval:120;onTriggered:{if(cornerRule.running)root.pendingRule=true;else cornerRule.running=true}}
 Process{
  id:cornerRule
  command:['python3',Quickshell.shellDir+'/tools/menu-corners.py',String(root.matchingRadius),root.matchCorners ? 'true':'false']
  onExited:if(root.pendingRule){root.pendingRule=false;cornerRuleDelay.restart()}
 }

 Rectangle{anchors.fill:parent;color:root.surfacePaint}
 component OuterCorner:Shape {
  width:root.cornerRadius;height:root.cornerRadius
  ShapePath{strokeWidth:0;fillColor:root.surfacePaint
   PathSvg{path:'M0,0 L'+root.cornerRadius+',0 A'+root.cornerRadius+','+root.cornerRadius+' 0 0 0 0,'+root.cornerRadius+' Z'}
  }
 }
 OuterCorner{x:0;y:root.height;visible:root.cornerRadius>0}
 OuterCorner{x:root.width-width;y:root.height;visible:root.cornerRadius>0;transform:Scale{xScale:-1;origin.x:root.cornerRadius/2}}
}
