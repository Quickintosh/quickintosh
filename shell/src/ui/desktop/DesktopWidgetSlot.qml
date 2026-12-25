import QtQuick
import Quickshell
import qs.services
import qs.components
import qs.ui.widgets
import Quickintosh.Render as Native

// One widget on the desktop: where it stands, how it arrives, and how it is moved and sized.
Item {
    id: slot

    required property Item area
    required property var contextMenu

    function openMenu(x, y) {
        slot.contextMenu.show({ kind: "widget", id: slot.modelData.id }, slot, x, y, WidgetState.menuEntries("desktop", slot.spec))
    }
    function padContext() { slot.openMenu(slot.width/2, slot.height/2) }

    property real arrival: 1
    property point landing
    property Item flightView:null
    opacity: flightView ? 0 : 1
    function finishFlight() {
        if (flightView) flightView.destroy()
        flightView=null
    }
    Component.onDestruction: finishFlight()
    property real originX: 0
    property real originY: 0
    property real initialScale: 1
    transform: Translate {
        x: (1-slot.arrival)*slot.originX
        y: (1-slot.arrival)*slot.originY
    }
    NumberAnimation {
        id: appear
        target: slot; property: "arrival"; from: 0; to: 1
        duration: ShellMotion.duration(460)
        onFinished: slot.finishFlight()
        easing.type: Easing.BezierSpline
        easing.bezierCurve: [0.24,0.05,0.18,1.06,1,1]
    }
    Component.onCompleted: {
        const point=WidgetState.insertOrigins[slot.spec.id]
        if (!point || !QsWindow.window || point.screen!==QsWindow.window.screen.name) return
        delete WidgetState.insertOrigins[slot.spec.id]
        const center=slot.mapToItem(QsWindow.window.contentItem,slot.width/2,slot.height/2)
        if (appear.duration===0) return
        landing=center
        originX=point.x-center.x
        originY=point.y-center.y
        initialScale=point.scale || .93
        if (point.factory && point.overlay)
            flightView=point.factory.createObject(point.overlay,{ownerSlot:slot})
        appear.start()
    }
    visible:WidgetState.showDesktopWidgets || WidgetState.galleryZone==="desktop"

    required property var modelData
    readonly property var spec: WidgetState.entryOf("desktop", slot.modelData.id) || slot.modelData
    readonly property var dims: WidgetState.desktopSize(slot.spec)

    property bool resizing:false
    property real resizeX:0
    property real resizeY:0
    property real resizeWidth:0
    property real resizeHeight:0
    property bool dragging: false
    property bool freePlacement:false
    property real dragDX: 0
    property real dragDY: 0

    x: slot.resizing ? slot.resizeX : WidgetState.widgetX(slot.spec.x + slot.dragDX, slot.width)
    y: slot.resizing ? slot.resizeY : WidgetState.widgetY(slot.spec.y + slot.dragDY, slot.height)
    z:slot.spec.locked===true ? -1:(slot.dragging || slot.resizing ? 500:20)
    enabled:slot.spec.locked!==true
    width:slot.resizing ? slot.resizeWidth:slot.dims.w
    height:slot.resizing ? slot.resizeHeight:slot.dims.h
    scale: slot.dragging ? 1.04 : slot.initialScale+(1-slot.initialScale)*slot.arrival

    Behavior on x {
        enabled: slot.area.settled && !slot.dragging && !slot.resizing
        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
    }
    Behavior on y {
        enabled: slot.area.settled && !slot.dragging && !slot.resizing
        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
    }
    Behavior on scale {
        enabled: !appear.running
        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
    }

    MouseArea{anchors.fill:parent;z:-1;acceptedButtons:Qt.LeftButton}
    WidgetView {
        id:liveWidget
        interactionPaused:slot.dragging && RenderingState.options.cacheWidgetDrag
        desktopWidget:true
        width:slot.width;height:slot.height
        widgetData: slot.spec
    }
    // The desktop is as large as the screen. When only widgets changed, the compositor draws only them again,
    // and what lies over them. The disc of the music sticker is turned by an animator.
    Native.DamageArea {
        item:liveWidget
        enabled:!WidgetState.desktop.some(widget=>widget.type==="musicsticker")
    }
    GalleryAddBadge {
        objectName:"desktop-remove-"+slot.spec.id
        visible:WidgetState.galleryZone==="desktop" && !slot.dragging && slot.arrival===1 && slot.scale<=1.001
        removeOnly:true
        anchors.leftMargin:-WidgetState.badgeOutset
        anchors.topMargin:-WidgetState.badgeOutset
        color:"#303034"
        border.width:1
        border.color:"#50ffffff"
        z:1100
        added:true
        hovered:false
        onActivated:WidgetState.removeWidget("desktop",slot.spec.id)
    }
    WidgetResizeHandles{
        anchors.fill:parent;slot:parent;stage:parent.parent
        visible:slot.enabled && (WidgetState.galleryZone==='desktop' || WidgetState.resizingId===slot.spec.id || active)
    }
    ShaderEffectSource{
        anchors.fill:parent;sourceItem:liveWidget
        live:false;hideSource:slot.dragging && RenderingState.options.cacheWidgetDrag;visible:slot.dragging && RenderingState.options.cacheWidgetDrag
        onVisibleChanged:if(visible)scheduleUpdate()
    }

    function dragged(active, free) {
        if (active) {
            slot.freePlacement=free
            slot.dragging = true
            return
        }
        WidgetState.moveWidget(slot.modelData.id, slot.x, slot.y, slot.freePlacement)
        slot.dragDX = 0
        slot.dragDY = 0
        slot.dragging = false
    }
    function follow(centroid) {
        slot.dragDX = Math.max(-slot.width,Math.min(slot.area.width,slot.spec.x+centroid.scenePosition.x-centroid.scenePressPosition.x))-slot.spec.x
        slot.dragDY = Math.max(-slot.height,Math.min(slot.area.height,slot.spec.y+centroid.scenePosition.y-centroid.scenePressPosition.y))-slot.spec.y
    }

    DragHandler {
        enabled:!slot.resizing
        target: null
        acceptedModifiers:Qt.NoModifier
        acceptedButtons: Qt.LeftButton
        onActiveChanged: slot.dragged(active, false)
        onCentroidChanged: if (active) slot.follow(centroid)
    }

    DragHandler {
        enabled:!slot.resizing
        target: null
        acceptedModifiers:Qt.ControlModifier
        acceptedButtons: Qt.LeftButton
        onActiveChanged: slot.dragged(active, true)
        onCentroidChanged: if (active) slot.follow(centroid)
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.RightButton
        onPressed: function(mouse) { slot.openMenu(mouse.x, mouse.y) }
    }
}
