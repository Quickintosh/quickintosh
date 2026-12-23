pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services

Item {
    id: region
    required property var pad
    required property var point
    readonly property int code:point[0]
    readonly property bool stick:(code===7 || code===8) && pad.layout!=="wheel"
    readonly property bool trigger:code===-1 || code===-2
    readonly property bool surface:code===20 || code===-3 || code===-4
    readonly property bool dpad:code>=11 && code<=14
    readonly property bool supported:pad.supports(code)
    readonly property bool down:code>=0 && !!pad.held[code]
    readonly property real pressure:trigger ? Math.max(0,pad.value(3-code)) : 0
    readonly property real horizontal:stick ? pad.value((code-7)*2):0
    readonly property real vertical:stick ? pad.value((code-7)*2+1):0
    readonly property real ax:!pad.mini ? horizontal : pad.layout==="joyLeft"?-vertical:vertical
    readonly property real ay:!pad.mini ? vertical : pad.layout==="joyLeft"?horizontal:-horizontal
    readonly property bool motion:stick && Math.max(Math.abs(ax),Math.abs(ay))>.03
    readonly property bool selected:code>=0 && pad.selected===code && (!pad.device?.buttons || pad.device.buttons.includes(code))
    readonly property bool lit:down || motion || pressure>.03 || pad.hot===code
    readonly property real cx:pad.photoX+pad.photoWidth*point[1]
    readonly property real cy:pad.photoY+pad.photoHeight*point[2]
    readonly property real diameter:pad.photoWidth*(point[3] || (stick?.145 : code<4 && !trigger?.083 : code===5?.084 : dpad?.059:.054))
    readonly property bool single:pad.layout==="joyLeft" || pad.layout==="joyRight"
    readonly property bool showLabel:pad.annotated && !pad.raw && supported && annotation.length>0
    readonly property var annotation: {
        if(!pad.annotated) return []
        const custom=point[5]
        if(custom) return custom
        if(["wheel","joystick","arcade","access","adaptive","gamecube"].includes(pad.layout))return []
        const sym=["dualsense","edge","dualshock","dualshock3","symmetric","f310","pro2"].includes(pad.layout)
        if(dpad) {
            const current=[11,12,13,14].find(n=>pad.supports(n))
            if(current!==code) return []
            if(pad.consoleStyle)return [0,sym?.406:.685]
            return [0,sym?.335:.675]
        }
        if(pad.consoleStyle)return ({"-1":[0,.052],"-2":[1,.052],9:[0,.19],10:[1,.19],
            7:[0,sym?.72:.418],8:[1,.862],3:[1,.314],1:[1,.446],2:[1,.58],0:[1,.715]})[code] || []
        return ({"-1":[0,.033],"-2":[1,.033],9:[0,.169],10:[1,.169],
            7:[0,sym?.753:.421],8:[1,sym?.862:.834],3:[1,.302],1:[1,.432],2:[1,.561],0:[1,.690]})[code] || []
    }
    objectName:"controller-region-"+code
    visible:supported && !pad.raw
    x:cx-width/2
    y:cy-height/2
    width:Math.max(Math.min(12,pad.photoWidth*.05),diameter)
    height:point[4] ? pad.photoHeight*point[4] : width*(trigger?.51:1)
    Accessible.role:Accessible.Button
    Accessible.ignored:!pad.interactive || !visible
    Accessible.name:pad.description(code)+(dpad?" "+Controllers.nameFor(code,pad.device):"")
    Accessible.pressed:down
    Accessible.onPressAction:pad.activate(code,false)
    HoverHandler {
        id:over
        enabled:region.pad.interactive
        cursorShape:Qt.PointingHandCursor
        onHoveredChanged:region.pad.hover(region.code,hovered)
    }
    TapHandler {
        enabled:region.pad.interactive
        onTapped:region.pad.activate(region.code,false)
        onLongPressed:region.pad.activate(region.code,true)
    }
    ToolTip.visible:over.hovered && !showLabel
    ToolTip.delay:460
    ToolTip.text:pad.description(code)
    Rectangle {
        anchors.fill:parent
        visible:region.selected && (!region.pad.consoleStyle || !region.showLabel) || region.lit
        radius:region.surface && region.code===20?width*.07:height/2
        color:Qt.alpha(region.pad.accent,region.down?.52:region.lit?.17:.05)
        border.color:region.pad.accent
        border.width:region.down||region.selected?2:1.5
        Rectangle {
            anchors.fill:parent
            anchors.margins:-1
            radius:parent.radius+1
            color:"transparent"
            border.color:region.pad.contrast?"white":"#99ffffff"
        }
        Rectangle {
            visible:region.motion
            width:Math.max(5,region.width*.28)
            height:width;radius:width/2
            x:(region.width-width)*(.5+.5*region.ax)
            y:(region.height-height)*(.5+.5*region.ay)
            color:"white"
            border.color:region.pad.accent
            border.width:2
        }
        Rectangle {
            visible:region.pressure>0
            height:parent.height;radius:height/2
            width:parent.width*region.pressure
            color:region.pad.accent
        }
    }
    Repeater {
        model:region.surface ? region.pad.touches.filter(t=>(t.pad || 0)===(region.code===-4 ? 1:0)) : []
        Rectangle {
            required property var modelData
            width:8+Math.max(0,Math.min(1,modelData.pressure || 0))*7
            height:width;radius:width/2
            color:"white";border.width:2;border.color:region.pad.accent
            x:Math.max(0,Math.min(1,modelData.x))*(region.width-width)
            y:Math.max(0,Math.min(1,modelData.y))*(region.height-height)
        }
    }
    readonly property var callout:calloutView.item?.button || null
    Loader {
        id:calloutView
        active:region.showLabel
        x:-region.x
        y:-region.y
        width:region.pad.width
        height:region.pad.height
        sourceComponent:PadCallout { region:region }
    }
}
