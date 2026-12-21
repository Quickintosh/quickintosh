pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window
import qs.services

// Coordinates never leave this Quickintosh surface. Clipped or occluded
// delegates are skipped and a click on the background has no side effects.
Item {
    id: pointer
    required property SpatialFocus navigator
    property bool active: false
    property bool showPointer: false
    property real px: 0
    property real py: 0
    readonly property bool padIgnore: true
    readonly property bool pointing: active && showPointer && Controllers.method==="controller"
    parent: navigator.scope?.Window.window?.contentItem || null
    width: navigator.scope?.width || 0
    height: navigator.scope?.height || 0
    property point location: Qt.point(0,0)
    visible: pointing
    z: 5000
    onActiveChanged: if(!active) hide()
    function hide() {
        showPointer=false
        idle.stop()
    }
    function move(dx,dy) {
        if(!active || (!dx && !dy) || width<1 || height<1) return
        if(!pointing) {
            const origin=navigator.current
            const start=origin && origin.visible ? origin.mapToItem(navigator.scope,origin.width/2,origin.height/2) : Qt.point(width/2,height/2)
            px=start.x
            py=start.y
        }
        Controllers.method="controller"
        px=Math.max(2,Math.min(width-2,px+dx))
        py=Math.max(2,Math.min(height-2,py+dy))
        location=navigator.scope.mapToItem(parent,px,py)
        showPointer=true
        idle.restart()
    }
    function handle(code) {
        if(!pointing) return false
        if(code!==0 && code!==2) {hide();return false}
        const item=navigator.hit(px,py)
        if(item && navigator.select(item)) navigator.navigate(code)
        idle.restart()
        return true
    }
    Connections {
        target: Controllers
        enabled: pointer.active
        function onCursor(dx,dy) { pointer.move(dx,dy) }
    }
    Timer { id:idle; interval:3000;onTriggered:pointer.hide() }
    Rectangle {
        x:pointer.location.x-width/2
        y:pointer.location.y-height/2
        width:22;height:width;radius:width/2
        color:Qt.alpha(Theme.accent,.88)
        border.width:2;border.color:"white"
        Rectangle { anchors.fill:parent;anchors.margins:-1;radius:width/2;color:"transparent";border.color:"#aa10121c" }
    }
}
